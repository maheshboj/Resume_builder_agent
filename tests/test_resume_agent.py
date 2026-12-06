import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.replay_capture import ReplayCapture
from src.resume_agent import ResumeWorkflow
from src.schemas import JobFitReport, JobPostingDetails


class ResumeAgentTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        capture = ReplayCapture(
            job_label="Test job",
            job_source="Test input",
            raw_job_text="Sample job posting",
            master_resume_md="# Sample Resume",
            path=Path(self.temp_dir.name) / "capture.json",
        )
        self.workflow = ResumeWorkflow(
            job_source="manual",
            raw_job_text="Sample job posting",
            master_resume_md="# Sample Resume",
            capture=capture,
        )

    def test_export_tool_is_only_available_after_approval(self):
        tool_names = {tool.name for tool in self.workflow.get_tools()}
        self.assertNotIn("export_approved_resume", tool_names)
        with self.assertRaisesRegex(ValueError, "only after human approval"):
            self.workflow.get_tools(include_export=True)

        self.workflow.human_approved = True
        tool_names = {
            tool.name for tool in self.workflow.get_tools(include_export=True)
        }
        self.assertEqual(tool_names, {"export_approved_resume"})

    def test_operation_serializes_structured_outputs_for_agent_tool_results(self):
        job = JobPostingDetails(
            title="AI Engineer",
            company="Example Co",
        )
        result = self.workflow._run_operation(
            "parse_job",
            lambda state: {"parsed_job": job},
        )

        self.assertEqual(json.loads(result)["parsed_job"]["company"], "Example Co")
        self.assertEqual(
            self.workflow.state.parsed_job,
            job,
        )

    def test_fit_tool_resolves_job_extraction_prerequisite(self):
        parsed_job = JobPostingDetails(
            title="AI Engineer",
            company="Example Co",
        )
        report = JobFitReport(
            match_score=80,
            matching_skills=["Python"],
            missing_skills=["Docker"],
            strongest_selling_points=["Python experience"],
            recommendations=["Highlight Python projects"],
        )
        tools = {tool.name: tool for tool in self.workflow.get_tools()}

        with (
            patch(
                "src.resume_agent.parse_job_node",
                return_value={"parsed_job": parsed_job},
            ) as parse_job,
            patch(
                "src.resume_agent.fit_analysis_node",
                return_value={"fit_report": report},
            ) as fit_analysis,
        ):
            result = json.loads(tools["analyze_resume_fit"].invoke({}))

        self.assertEqual(result["fit_report"]["match_score"], 80)
        parse_job.assert_called_once_with(self.workflow.state)
        fit_analysis.assert_called_once_with(self.workflow.state)
        self.assertIsNotNone(self.workflow.state.parsed_job)
        self.assertIsNotNone(self.workflow.state.fit_report)


if __name__ == "__main__":
    unittest.main()
