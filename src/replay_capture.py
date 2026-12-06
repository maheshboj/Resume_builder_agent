"""Capture resume-agent tool inputs and outputs for a local replay file."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CAPTURE_PATH = PROJECT_ROOT / "data" / "replays" / "captured_run.json"


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _resume_summary(markdown: str) -> str:
    match = re.search(
        r"(?ims)^#{1,6}\s*(?:professional\s+)?(?:summary|profile)\s*$\n"
        r"(.*?)(?=^#{1,6}\s|\Z)",
        markdown,
    )
    return match.group(1).strip() if match else ""


def _bullet_text(updates: list[dict[str, Any]], field: str) -> str:
    return "\n".join(f"- {item.get(field, '')}" for item in updates if item.get(field))


class ReplayCapture:
    """Keep the latest full run locally for the replay viewer."""

    def __init__(
        self,
        job_label: str,
        job_source: str,
        raw_job_text: str,
        master_resume_md: str,
        path: Path = CAPTURE_PATH,
    ) -> None:
        created_at = datetime.now(timezone.utc).isoformat()
        self.path = path
        self._step_counts: dict[str, int] = {}
        self._tailoring_attempt = 0
        self._review_duration_ms = 0
        self.data: dict[str, Any] = {
            "title": f"Live replay: {job_label}",
            "run_summary": (
                f"Captured from the production Deep Agent workflow on {created_at}. "
                "This local replay contains full job and resume data; review it before sharing."
            ),
            "capture_kind": "live",
            "created_at": created_at,
            "run_status": "running",
            "job_context": {
                "title": job_label,
                "company": "Not extracted yet",
                "location": "Not specified",
            },
            "run_input": {
                "job_source": job_source,
                "job_label": job_label,
                "raw_job_text": raw_job_text,
                "master_resume_markdown": master_resume_md,
            },
            "final_resume_markdown": "The graph has not generated a tailored resume yet.",
            "steps": [],
        }
        self.save()

    def _append_step(
        self,
        step_id: str,
        title: str,
        explanation: str,
        input_summary: str,
        output_summary: str,
        technical_details: str,
        duration_ms: int,
        content_origin: str,
        input_details: Any = None,
        output_details: Any = None,
        before: str | None = None,
        after: str | None = None,
        status: str = "complete",
    ) -> dict[str, Any]:
        count = self._step_counts.get(step_id, 0) + 1
        self._step_counts[step_id] = count
        step = {
            "id": step_id if count == 1 else f"{step_id}_{count}",
            "title": title if count == 1 else f"{title} (revision {count})",
            "plain_english_explanation": explanation,
            "input_summary": input_summary,
            "output_summary": output_summary,
            "technical_details": technical_details,
            "duration_ms": max(0, int(duration_ms)),
            "status": status,
            "content_origin": content_origin,
        }
        if input_details is not None:
            step["input_details"] = _to_jsonable(input_details)
        if output_details is not None:
            step["output_details"] = _to_jsonable(output_details)
        if before is not None:
            step["before"] = before
        if after is not None:
            step["after"] = after
        if step_id in {"bullets_rewritten", "final_resume"}:
            step["duration_note"] = (
                "Produced by the same tailor_resume node; its duration is shown on the summary step."
            )
        self.data["steps"].append(step)
        return step

    def record_operation(self, node_name: str, node_output: Any, duration_ms: int) -> None:
        output = _to_jsonable(node_output)
        if not isinstance(output, dict):
            output = {"value": output}

        if node_name == "browser_fetch":
            raw_job_text = output.get(
                "raw_job_text", self.data["run_input"]["raw_job_text"]
            )
            self._append_step(
                "job_received",
                "Job details received",
                "The production workflow received the selected job details.",
                f"Source: {self.data['run_input']['job_source']}.",
                f"Job text was available ({len(raw_job_text)} characters).",
                "Captured from the job-fetch tool. Full source text is available in the expanded input/output details.",
                duration_ms,
                "job_input",
                input_details={
                    "job_source": self.data["run_input"]["job_source"],
                    "job_label": self.data["run_input"]["job_label"],
                },
                output_details={
                    "raw_job_text": raw_job_text,
                    "master_resume_markdown": self.data["run_input"]["master_resume_markdown"],
                },
            )
        elif node_name == "parse_job":
            parsed_job = output.get("parsed_job") or {}
            self.data["job_context"] = {
                "title": parsed_job.get("title", "Not extracted"),
                "company": parsed_job.get("company", "Not extracted"),
                "location": parsed_job.get("location") or "Not specified",
            }
            skills = parsed_job.get("required_skills", [])
            skill_summary = ", ".join(skills[:8]) if skills else "No required skills listed."
            self._append_step(
                "requirements_extracted",
                "Job requirements extracted",
                "The model organized the posting into job details and requested skills. These are job facts, not candidate qualifications.",
                "The selected job posting text.",
                f"Role: {self.data['job_context']['title']}. Company: {self.data['job_context']['company']}. Required skills: {skill_summary}",
                "Captured the parsed_job output from the extraction tool. No prompt text is stored.",
                duration_ms,
                "extracted",
                input_details={"raw_job_text": self.data["run_input"]["raw_job_text"]},
                output_details=parsed_job,
            )
        elif node_name == "fit_analysis":
            fit_report = output.get("fit_report") or {}
            matches = ", ".join(fit_report.get("matching_skills", [])[:8]) or "None listed"
            gaps = ", ".join(fit_report.get("missing_skills", [])[:8]) or "None listed"
            score = fit_report.get("match_score", "Not provided")
            self._append_step(
                "skills_matched",
                "Skills and experience matched",
                "The job requirements were compared with evidence in the source resume. Missing evidence is kept separate from supported skills.",
                "The extracted job requirements and the supplied master resume.",
                f"Match score: {score}/100. Supported matches: {matches}. Gaps: {gaps}.",
                "Captured the fit_report output from fit_analysis. This is model-generated analysis and should be reviewed.",
                duration_ms,
                "evidence",
                input_details={
                    "parsed_job": self._last_output("requirements_extracted"),
                    "master_resume_markdown": self.data["run_input"]["master_resume_markdown"],
                },
                output_details=fit_report,
            )
        elif node_name == "tailor_resume":
            tailored = output.get("tailored_resume") or {}
            self._tailoring_attempt += 1
            attempt_suffix = (
                f" (revision {self._tailoring_attempt})"
                if self._tailoring_attempt > 1
                else ""
            )
            summary_before = _resume_summary(
                self.data["run_input"]["master_resume_markdown"]
            )
            summary_after = tailored.get("tailored_summary", "")
            bullet_updates = tailored.get("bullet_updates", [])
            if not isinstance(bullet_updates, list):
                bullet_updates = []
            fit_report = self._last_output("skills_matched")
            parsed_job = self._last_output("requirements_extracted")
            self._append_step(
                "summary_tailored",
                f"Resume summary tailored{attempt_suffix}",
                "The summary was rewritten to emphasize supported experience relevant to the selected job.",
                "The source resume and job-fit analysis.",
                summary_after or "No tailored summary was returned.",
                "Produced by the resume-tailoring tool. The original summary is shown when a dedicated summary section was found.",
                duration_ms,
                "generated",
                input_details={
                    "fit_report": fit_report,
                    "parsed_job": parsed_job,
                    "master_resume_markdown": self.data["run_input"]["master_resume_markdown"],
                },
                output_details={"headline": tailored.get("headline"), "tailored_summary": summary_after},
                before=summary_before or "No dedicated summary section was found in the source resume.",
                after=summary_after,
            )
            self._append_step(
                "bullets_rewritten",
                f"Resume bullets rewritten{attempt_suffix}",
                "Resume bullets were rewritten using the source experience and job requirements; the comparison shows the changes.",
                "The source bullet points and fit analysis.",
                f"{len(bullet_updates)} bullet point(s) rewritten.",
                "Produced by the same resume-tailoring tool as the summary. Duration is recorded on the summary step to avoid double-counting.",
                0,
                "generated",
                input_details={
                    "fit_report": fit_report,
                    "master_resume_markdown": self.data["run_input"]["master_resume_markdown"],
                },
                output_details=bullet_updates,
                before=_bullet_text(bullet_updates, "original_text") or "No bullet changes were returned.",
                after=_bullet_text(bullet_updates, "tailored_text") or "No bullet changes were returned.",
            )
            final_markdown = tailored.get("full_markdown", "")
            if final_markdown:
                self.data["final_resume_markdown"] = final_markdown
            self._append_step(
                "final_resume",
                f"Final tailored resume generated{attempt_suffix}",
                "The generated resume combines the updated summary, skills, and experience wording.",
                "The tailored resume sections.",
                "The complete tailored resume is available in the preview below.",
                "Captured the full_markdown output from the tailoring tool. Human approval is still required before export.",
                0,
                "generated",
                output_details=tailored,
            )
        elif node_name == "human_review":
            self._review_duration_ms = duration_ms
        elif node_name == "export_documents":
            markdown_path = output.get("output_markdown_path")
            docx_path = output.get("output_docx_path")
            self._append_step(
                "documents_exported",
                "Resume files exported",
                "The human-approved resume was saved in the requested document formats.",
                "A resume approved in the human-review step.",
                f"Markdown: {markdown_path or 'Not created'}. DOCX: {docx_path or 'Not created'}.",
                "Captured the output paths from export_documents. The replay stores paths, not document file contents.",
                duration_ms,
                "generated",
                input_details={
                    "full_markdown": self.data["final_resume_markdown"],
                    "human_approval_required": True,
                },
                output_details=output,
            )
            self.data["run_status"] = "exported"
        else:
            self._append_step(
                node_name,
                node_name.replace("_", " ").title(),
                f"The {node_name.replace('_', ' ')} operation completed.",
                "The current graph state.",
                f"Captured output from {node_name}.",
                f"Captured operation: {node_name}.",
                duration_ms,
                "technical",
                output_details=output,
            )

        self.save()

    def _last_output(self, step_id: str) -> Any:
        for step in reversed(self.data["steps"]):
            if step["id"].startswith(step_id):
                return step.get("output_details", {})
        return {}

    def await_human_review(self) -> None:
        if any(
            step["id"].startswith("quality_checks")
            and step["status"] == "awaiting_approval"
            for step in self.data["steps"]
        ):
            return
        self._append_step(
            "quality_checks",
            "Quality and human review",
            "The workflow is paused for a person to review the proposed resume. This project has no separate automated validation node.",
            "The extracted job details, fit analysis, and generated resume.",
            "Awaiting human approval or feedback. The workflow will not export until approved.",
            "The Deep Agent run has paused for human review. No approval or export is performed by the capture itself.",
            0,
            "validation",
            input_details={
                "fit_report": self._last_output("skills_matched"),
                "tailored_resume": self._last_output("final_resume"),
            },
            output_details={"human_approved": False},
            status="awaiting_approval",
        )
        self.data["run_status"] = "awaiting_approval"
        self.save()

    def complete_human_review(self, approved: bool, feedback: str = "") -> None:
        for step in reversed(self.data["steps"]):
            if (
                step["id"].startswith("quality_checks")
                and step["status"] == "awaiting_approval"
            ):
                step["status"] = "complete"
                step["duration_ms"] = self._review_duration_ms
                step["output_summary"] = (
                    "The resume was approved; the workflow continued to export."
                    if approved
                    else "Feedback was provided; the workflow generated a revision for another review."
                )
                step["output_details"] = {
                    "human_approved": approved,
                    "human_feedback": feedback or None,
                }
                break
        if approved:
            self.data["run_status"] = "exported"
        else:
            self.data["run_status"] = "awaiting_approval"
        self.save()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_name(f".{self.path.name}.tmp")
        temporary_path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(temporary_path, self.path)
