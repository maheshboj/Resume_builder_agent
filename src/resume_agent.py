"""Deep Agent tools and runtime for resume tailoring."""
import json
from time import perf_counter
from typing import Any, Callable

from deepagents import create_deep_agent
from deepagents.middleware import FilesystemMiddleware
from langchain.tools import tool
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel

from src.config import get_llm
from src.nodes import (
    browser_fetch_node,
    export_documents_node,
    fit_analysis_node,
    parse_job_node,
    tailor_resume_node,
)
from src.replay_capture import ReplayCapture
from src.schemas import AgentState


SYSTEM_PROMPT = """You are an expert resume-tailoring assistant. Use the supplied tools
to analyze a job posting and tailor the candidate's resume.

For a new tailoring request, use the job text already present when available. Call
the job-fetch tool only when the job text is missing or unusable. Use the job
extraction, fit-analysis, and tailoring tools as needed; each tool resolves its
missing prerequisites and reuses existing analysis. Do not invent facts,
experience, or skills. The tailoring tool includes any human reviewer feedback
supplied in the request.

Never export a resume unless the export tool is available. If it is unavailable,
present the proposed resume for human review and wait. When the export tool is
available, the human has approved the current resume: call it exactly once without
changing the resume, then report the generated file paths."""


class ResumeWorkflow:
    """Run node operations through tools while retaining state for review."""

    def __init__(
        self,
        job_source: str,
        raw_job_text: str,
        master_resume_md: str,
        capture: ReplayCapture,
        gmail_query: str | None = None,
        job_query: str | None = None,
        job_url: str | None = None,
    ) -> None:
        self.state = AgentState(
            job_source=job_source,
            raw_job_text=raw_job_text,
            master_resume_md=master_resume_md,
            gmail_query=gmail_query,
            job_query=job_query,
            job_url=job_url,
        )
        self.capture = capture
        self.human_approved = False

    @staticmethod
    def _json_value(value: Any) -> Any:
        if isinstance(value, BaseModel):
            return value.model_dump(mode="json")
        if isinstance(value, dict):
            return {
                str(key): ResumeWorkflow._json_value(item)
                for key, item in value.items()
            }
        if isinstance(value, (list, tuple)):
            return [ResumeWorkflow._json_value(item) for item in value]
        return value

    def _run_operation(
        self,
        operation_name: str,
        operation: Callable[[AgentState], dict[str, Any]],
    ) -> str:
        started_at = perf_counter()
        output = operation(self.state)
        for key, value in output.items():
            setattr(self.state, key, value)
        self.capture.record_operation(
            operation_name,
            output,
            round((perf_counter() - started_at) * 1000),
        )
        return self._json_string(output)

    @classmethod
    def _json_string(cls, value: Any) -> str:
        # Serialize Pydantic models and nested values into a JSON-safe string.
        return json.dumps(cls._json_value(value), ensure_ascii=False)

    def _ensure_parsed_job(self) -> None:
        if self.state.parsed_job is not None:
            return
        if not self.state.raw_job_text or not self.state.raw_job_text.strip():
            self._run_operation("browser_fetch", browser_fetch_node)
        if not self.state.raw_job_text or not self.state.raw_job_text.strip():
            raise ValueError("Job fetching did not return any job text.")
        self._run_operation("parse_job", parse_job_node)

    def _ensure_fit_report(self) -> None:
        self._ensure_parsed_job()
        if not self.state.master_resume_md:
            raise ValueError("A master resume is required before analyzing resume fit.")
        if self.state.fit_report is None:
            self._run_operation("fit_analysis", fit_analysis_node)

    def get_tools(self, include_export: bool = False) -> list[Any]:
        @tool
        def fetch_job_description() -> str:
            """Fetch job text from the configured Gmail query or browser search."""
            return self._run_operation("browser_fetch", browser_fetch_node)

        @tool
        def extract_job_requirements() -> str:
            """Extract structured role, company, skills, and responsibilities from the job text."""
            self._ensure_parsed_job()
            return self._json_string({"parsed_job": self.state.parsed_job})

        @tool
        def analyze_resume_fit() -> str:
            """Compare the parsed job requirements with evidence in the master resume."""
            if self.state.fit_report is not None:
                return self._json_string({"fit_report": self.state.fit_report})
            self._ensure_parsed_job()
            if not self.state.master_resume_md:
                raise ValueError("A master resume is required before analyzing resume fit.")
            return self._run_operation("fit_analysis", fit_analysis_node)

        @tool
        def tailor_resume() -> str:
            """Create or revise the tailored resume using the fit report and reviewer feedback."""
            self._ensure_fit_report()
            return self._run_operation("tailor_resume", tailor_resume_node)

        if include_export:
            if not self.human_approved:
                raise ValueError("Resume export is available only after human approval.")

            @tool
            def export_approved_resume() -> str:
                """Export the human-approved tailored resume to Markdown and DOCX files."""
                if not self.human_approved:
                    raise ValueError("The resume must be approved before it can be exported.")
                if self.state.tailored_resume is None:
                    raise ValueError("Create a tailored resume before exporting it.")
                return self._run_operation("export_documents", export_documents_node)

            return [export_approved_resume]

        return [
            fetch_job_description,
            extract_job_requirements,
            analyze_resume_fit,
            tailor_resume,
        ]

    def create_agent(
        self,
        include_export: bool = False,
        model: BaseChatModel | None = None,
    ) -> Any:
        """Create a Deep Agent with the operations available for this review phase."""
        return create_deep_agent(
            model=model or get_llm(),
            tools=self.get_tools(include_export=include_export),
            system_prompt=SYSTEM_PROMPT,
            middleware=[FilesystemMiddleware(tools=["read_file"])],
            subagents=[],
        )

    def initial_request(self, job_label: str) -> str:
        return (
            f"Tailor the supplied master resume for this job: {job_label}. "
            "The job text and master resume are available to your tools. "
            "Generate a complete proposal for human review. Do not export it."
        )

    def revision_request(self, feedback: str) -> str:
        parsed_job = json.dumps(
            self._json_value(self.state.parsed_job),
            ensure_ascii=False,
        )
        fit_report = json.dumps(
            self._json_value(self.state.fit_report),
            ensure_ascii=False,
        )
        current_resume = (
            self.state.tailored_resume.full_markdown
            if self.state.tailored_resume
            else ""
        )
        return (
            "Revise the current tailored resume using the reviewer's feedback below. "
            "Call the tailor_resume tool and do not export.\n\n"
            f"Reviewer feedback:\n{feedback}\n\n"
            f"Target job details:\n{parsed_job}\n\n"
            f"Fit report:\n{fit_report}\n\n"
            f"Current tailored resume:\n{current_resume}\n\n"
            f"Master resume:\n{self.state.master_resume_md}"
        )

    def approval_request(self) -> str:
        if self.state.tailored_resume is None:
            raise ValueError("There is no tailored resume available to approve.")
        return (
            "The human reviewer approved the current tailored resume. "
            "Call the export_approved_resume tool exactly once without changing it."
        )
