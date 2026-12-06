"""Read-only Streamlit viewer for a saved resume-tailoring replay."""
from pathlib import Path
from typing import Any

import streamlit as st

from src.replay_capture import CAPTURE_PATH
from src.replay_data import load_replay


SAMPLE_REPLAY_PATH = (
    Path(__file__).resolve().parent
    / "data"
    / "replays"
    / "synthetic_resume_tailoring.json"
)
ORIGIN_LABELS = {
    "source": "Fictional job input",
    "job_input": "Job input received",
    "extracted": "Extracted from the job posting",
    "evidence": "Compared with resume evidence",
    "generated": "Generated resume wording",
    "validation": "Review checks",
    "technical": "Technical workflow step",
}


def _show_step_summary(label: str, value: str) -> None:
    st.markdown(f"**{label}**")
    st.write(value)


st.set_page_config(
    page_title="Resume Tailoring Replay",
    page_icon="🧭",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container { max-width: 1180px; padding-top: 2rem; }
    [data-testid="stMetric"] {
        background: #f5f7fb;
        border: 1px solid #e6eaf2;
        padding: 0.8rem 1rem;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Resume tailoring: a single-run replay")
st.caption(
    "Replay a saved run without reconnecting to Gmail, a browser, or a live AI model."
)

if CAPTURE_PATH.exists():
    replay_source = st.radio(
        "Replay source",
        ["Latest live capture", "Sanitized sample"],
        horizontal=True,
    )
    replay_path = (
        CAPTURE_PATH
        if replay_source == "Latest live capture"
        else SAMPLE_REPLAY_PATH
    )
    if replay_source == "Latest live capture":
        st.warning(
            "This local capture contains full job and resume details. It is excluded from Git; "
            "review it before sharing or copying it elsewhere."
        )
else:
    replay_path = SAMPLE_REPLAY_PATH

try:
    replay: dict[str, Any] = load_replay(replay_path)
except (OSError, ValueError) as exc:
    st.error(f"Could not load the saved replay: {exc}")
    st.stop()

steps = replay["steps"]
if "replay_step_index" not in st.session_state:
    st.session_state.replay_step_index = 0
active_index = min(max(st.session_state.replay_step_index, 0), len(steps) - 1)

job_context = replay["job_context"]
is_live_capture = replay.get("capture_kind") == "live"
role_col, company_col, location_col, restart_col = st.columns([2, 2, 1, 1])
role_col.metric("Target role" if is_live_capture else "Example role", job_context.get("title", "Not specified"))
company_col.metric(
    "Target company" if is_live_capture else "Example employer",
    job_context.get("company", "Not specified"),
)
location_col.metric("Workplace", job_context.get("location", "Not specified"))
if restart_col.button("Restart demo", use_container_width=True):
    st.session_state.replay_step_index = 0
    st.rerun()

st.info(replay["run_summary"])
st.markdown("#### Workflow")
step_columns = st.columns(len(steps))
for index, (column, step) in enumerate(zip(step_columns, steps)):
    with column:
        if st.button(
            f"{index + 1}",
            key=f"replay_step_{index}",
            help=step["title"],
            type="primary" if index == active_index else "secondary",
            use_container_width=True,
        ):
            st.session_state.replay_step_index = index
            st.rerun()
        st.caption(step["title"])

active_step = steps[active_index]
st.progress((active_index + 1) / len(steps), text=f"Step {active_index + 1} of {len(steps)}")

with st.container(border=True):
    st.markdown(f"### {active_step['title']}")
    origin = ORIGIN_LABELS.get(active_step.get("content_origin"), "Replay information")
    if active_step.get("content_origin") == "generated" and not is_live_capture:
        origin = "Generated resume wording (illustrative)"
    status = active_step["status"].replace("_", " ").title()
    duration = active_step.get("duration_note")
    if not duration:
        duration_kind = (
            "Observed node duration"
            if is_live_capture
            else "Illustrative duration"
        )
        duration = f"{duration_kind}: {active_step['duration_ms']} ms"
    st.caption(
        f"{status}  ·  {origin}  ·  {duration}"
    )
    st.write(active_step["plain_english_explanation"])

    input_col, output_col = st.columns(2)
    with input_col:
        _show_step_summary("What went in", active_step["input_summary"])
    with output_col:
        _show_step_summary("What came out", active_step["output_summary"])

    if "before" in active_step or "after" in active_step:
        st.markdown("#### Resume wording comparison")
        before_col, after_col = st.columns(2)
        with before_col:
            st.markdown("**Before**")
            st.info(active_step.get("before", "No earlier wording shown."))
        with after_col:
            st.markdown("**After**")
            st.success(active_step.get("after", "No revised wording shown."))

    with st.expander("Technical details"):
        st.write(active_step["technical_details"])
        if "input_details" in active_step:
            st.markdown("**Captured input data**")
            st.json(active_step["input_details"])
        if "output_details" in active_step:
            st.markdown("**Captured output data**")
            st.json(active_step["output_details"])

with st.expander("Preview the complete tailored resume", expanded=active_index == len(steps) - 1):
    st.markdown(replay["final_resume_markdown"])

previous_col, _, next_col = st.columns([1, 4, 1])
if previous_col.button("Previous", disabled=active_index == 0, use_container_width=True):
    st.session_state.replay_step_index = active_index - 1
    st.rerun()
if next_col.button("Next", disabled=active_index == len(steps) - 1, use_container_width=True):
    st.session_state.replay_step_index = active_index + 1
    st.rerun()

if is_live_capture:
    st.caption(
        "This replay contains saved job and resume data from a local run. Generated wording is AI-produced "
        "and should be checked against the source evidence before use."
    )
else:
    st.caption(
        "All people, organizations, job details, resume content, and timings in this demo are fictional. "
        "Generated wording is illustrative and should be checked against real evidence."
    )
