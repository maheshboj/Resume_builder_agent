import json
import tempfile
import unittest
from pathlib import Path

from src.replay_capture import ReplayCapture
from src.replay_data import load_replay


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_REPLAY = PROJECT_ROOT / "data" / "replays" / "synthetic_resume_tailoring.json"
EXPECTED_STAGES = {
    "job_received",
    "requirements_extracted",
    "skills_matched",
    "summary_tailored",
    "bullets_rewritten",
    "quality_checks",
    "final_resume",
}


class ReplayDataTests(unittest.TestCase):
    def test_synthetic_replay_contains_all_stages_and_is_sanitized(self):
        replay = load_replay(SAMPLE_REPLAY)
        steps_by_id = {step["id"]: step for step in replay["steps"]}
        serialized = json.dumps(replay).lower()

        self.assertEqual(set(steps_by_id), EXPECTED_STAGES)
        self.assertTrue(all(step["status"] == "complete" for step in replay["steps"]))
        self.assertIn("fictional", replay["run_summary"].lower())
        self.assertNotIn("@", serialized)
        self.assertNotIn("sk-", serialized)
        self.assertIn("before", steps_by_id["summary_tailored"])
        self.assertIn("after", steps_by_id["summary_tailored"])
        self.assertIn("before", steps_by_id["bullets_rewritten"])
        self.assertIn("after", steps_by_id["bullets_rewritten"])

    def test_rejects_replay_missing_required_fields(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            invalid_path = Path(temp_dir) / "invalid.json"
            invalid_path.write_text(json.dumps({"steps": []}), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "missing required fields"):
                load_replay(invalid_path)

    def test_live_capture_records_tool_outputs_and_waits_for_review(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            capture_path = Path(temp_dir) / "captured_run.json"
            capture = ReplayCapture(
                job_label="Fictional job",
                job_source="Test input",
                raw_job_text="Sample job posting",
                master_resume_md="# Sample Resume",
                path=capture_path,
            )
            capture.record_operation(
                "browser_fetch",
                {"raw_job_text": "Sample job posting"},
                1,
            )
            capture.record_operation(
                "parse_job",
                {
                    "parsed_job": {
                        "title": "Sample Engineer",
                        "company": "Fictional Co",
                        "required_skills": ["Python"],
                    }
                },
                1,
            )
            capture.record_operation(
                "fit_analysis",
                {
                    "fit_report": {
                        "match_score": 80,
                        "matching_skills": ["Python"],
                        "missing_skills": ["Docker"],
                    }
                },
                1,
            )
            capture.record_operation(
                "tailor_resume",
                {
                    "tailored_resume": {
                        "headline": "Sample Engineer",
                        "tailored_summary": "Python experience.",
                        "bullet_updates": [],
                        "full_markdown": "# Sample Resume",
                    }
                },
                1,
            )
            capture.await_human_review()

            replay = load_replay(capture_path)
            steps_by_id = {step["id"]: step for step in replay["steps"]}

        self.assertEqual(replay["run_status"], "awaiting_approval")
        self.assertEqual(replay["final_resume_markdown"], "# Sample Resume")
        self.assertEqual(steps_by_id["requirements_extracted"]["output_details"]["company"], "Fictional Co")
        self.assertEqual(steps_by_id["quality_checks"]["status"], "awaiting_approval")
        self.assertEqual(steps_by_id["job_received"]["content_origin"], "job_input")
        self.assertEqual(
            steps_by_id["summary_tailored"]["input_details"]["master_resume_markdown"],
            "# Sample Resume",
        )
        self.assertIn("duration_note", steps_by_id["bullets_rewritten"])


if __name__ == "__main__":
    unittest.main()
