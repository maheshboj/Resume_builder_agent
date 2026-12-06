"""Load and validate saved resume-tailoring replay data."""
import json
from pathlib import Path
from typing import Any


REQUIRED_REPLAY_FIELDS = {
    "title",
    "run_summary",
    "job_context",
    "final_resume_markdown",
    "steps",
}
REQUIRED_STEP_FIELDS = {
    "id",
    "title",
    "plain_english_explanation",
    "input_summary",
    "output_summary",
    "technical_details",
    "duration_ms",
    "status",
}


def load_replay(path: Path) -> dict[str, Any]:
    """Read a completed replay JSON file and validate its displayable fields."""
    with path.open(encoding="utf-8") as replay_file:
        replay = json.load(replay_file)

    if not isinstance(replay, dict):
        raise ValueError("Replay data must be a JSON object.")

    missing_replay_fields = REQUIRED_REPLAY_FIELDS - replay.keys()
    if missing_replay_fields:
        missing = ", ".join(sorted(missing_replay_fields))
        raise ValueError(f"Replay data is missing required fields: {missing}.")

    for field in ("title", "run_summary", "final_resume_markdown"):
        if not isinstance(replay[field], str) or not replay[field].strip():
            raise ValueError(f"Replay field '{field}' must be a non-empty string.")

    if not isinstance(replay["job_context"], dict):
        raise ValueError("Replay field 'job_context' must be an object.")

    steps = replay["steps"]
    if not isinstance(steps, list) or not steps:
        raise ValueError("Replay field 'steps' must be a non-empty list.")

    seen_ids = set()
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise ValueError(f"Replay step {index} must be an object.")

        missing_step_fields = REQUIRED_STEP_FIELDS - step.keys()
        if missing_step_fields:
            missing = ", ".join(sorted(missing_step_fields))
            raise ValueError(f"Replay step {index} is missing required fields: {missing}.")

        for field in REQUIRED_STEP_FIELDS - {"duration_ms"}:
            if not isinstance(step[field], str) or not step[field].strip():
                raise ValueError(
                    f"Replay step {index} field '{field}' must be a non-empty string."
                )

        if isinstance(step["duration_ms"], bool) or not isinstance(step["duration_ms"], int):
            raise ValueError(f"Replay step {index} field 'duration_ms' must be an integer.")
        if step["duration_ms"] < 0:
            raise ValueError(f"Replay step {index} field 'duration_ms' cannot be negative.")
        if step["id"] in seen_ids:
            raise ValueError(f"Replay step IDs must be unique; duplicate ID: {step['id']}.")
        seen_ids.add(step["id"])

        for field in ("before", "after"):
            if field in step and not isinstance(step[field], str):
                raise ValueError(f"Replay step {index} field '{field}' must be a string.")

    return replay
