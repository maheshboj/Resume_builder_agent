"""Streamlit UI for the AI Job Hunter & Resume Tailoring Agent."""
import os
import uuid
import streamlit as st

from src.gmail_agent import DEFAULT_HIRIST_QUERY, fetch_hirist_job_alerts
from src.graph import create_agent_graph
from src.utils.resume_loader import (
    DEFAULT_SAMPLE_RESUME,
    extract_text_from_docx_bytes,
    load_resume_from_path,
)

st.set_page_config(
    page_title="AI Resume Tailor Agent",
    page_icon="📄",
    layout="wide",
)

st.title("📄 AI Job Hunter & Resume Tailoring Agent")
st.caption(
    "Fetch Job Alerts from Gmail (or paste/browse a JD), select the jobs you want, "
    "and tailor your resume with Human-in-the-Loop review."
)

# --- Session State Initialization ---
if "alerts" not in st.session_state:
    st.session_state.alerts = []
if "graph_runs" not in st.session_state:
    st.session_state.graph_runs = {}  # job_key -> {"app": ..., "config": ..., "state": ...}

# --- Sidebar: Master Resume & Settings ---
with st.sidebar:
    st.header("1. Master Resume")
    resume_source = st.radio(
        "Choose Resume Source",
        ["Sample Candidate (.docx)", "Upload Custom (.docx / .md / .txt)"],
    )

    master_resume_text = ""
    if resume_source == "Sample Candidate (.docx)":
        if os.path.exists(DEFAULT_SAMPLE_RESUME):
            master_resume_text = load_resume_from_path(DEFAULT_SAMPLE_RESUME)
            st.success(f"Loaded: `{os.path.basename(DEFAULT_SAMPLE_RESUME)}`")
        else:
            st.error(f"Sample resume not found at `{DEFAULT_SAMPLE_RESUME}`")
    else:
        uploaded = st.file_uploader("Upload Resume", type=["docx", "md", "txt"])
        if uploaded is not None:
            if uploaded.name.lower().endswith(".docx"):
                master_resume_text = extract_text_from_docx_bytes(uploaded.read())
            else:
                master_resume_text = uploaded.read().decode("utf-8", errors="replace")
            st.success(f"Loaded: `{uploaded.name}`")

    if master_resume_text:
        with st.expander("Preview Extracted Resume Text"):
            st.text_area("Master Resume", master_resume_text, height=250, disabled=True)

    st.divider()
    st.header("2. Job Search Settings")
    gmail_query = st.text_input("Gmail Search Query", value=DEFAULT_HIRIST_QUERY)
    max_alerts = st.slider("Max Gmail Alerts to Load", min_value=1, max_value=30, value=10)

# --- Main Area: Step 1 - Fetch & Select Jobs ---
st.subheader("Step 1: Fetch & Choose Target Jobs")

tab_gmail, tab_manual = st.tabs(["📧 Gmail Job Alerts (Hirist)", "✍️ Paste / Custom JD"])

with tab_gmail:
    if st.button("Fetch Job Alerts from Gmail", type="primary"):
        with st.spinner("Searching Gmail for Hirist Job Alerts..."):
            try:
                st.session_state.alerts = fetch_hirist_job_alerts(
                    query=gmail_query,
                    limit=max_alerts,
                )
                if not st.session_state.alerts:
                    st.warning("No matching Job Alert emails found.")
            except Exception as exc:
                st.error(f"Gmail fetch failed: {exc}")

    selected_jobs = []
    if st.session_state.alerts:
        st.write(f"Found **{len(st.session_state.alerts)}** Job Alert email(s). Select the ones to tailor your resume for:")
        for idx, alert in enumerate(st.session_state.alerts):
            date_str = alert["date"].strftime("%Y-%m-%d %H:%M") if alert["date"] else "Unknown date"
            label = f"[{date_str}] {alert['subject']}"
            checked = st.checkbox(label, key=f"select_alert_{alert['id']}")
            with st.expander(f"Preview: {alert['subject']}"):
                st.text(alert["body"][:1500])
            if checked:
                selected_jobs.append({
                    "key": f"gmail_{alert['id']}",
                    "label": alert["subject"],
                    "raw_text": f"Subject: {alert['subject']}\nDate: {date_str}\n\n{alert['body']}",
                })

with tab_manual:
    manual_title = st.text_input("Job Label (e.g., Senior Data Scientist @ Company)")
    manual_jd = st.text_area("Paste Job Description", height=200)
    if manual_jd.strip():
        selected_jobs.append({
            "key": f"manual_{abs(hash(manual_jd))}",
            "label": manual_title or "Custom Job Description",
            "raw_text": manual_jd.strip(),
        })

# --- Step 2: Run LangGraph Pipeline ---
st.divider()
st.subheader("Step 2: Tailor Resumes (Human-in-the-Loop)")

if not master_resume_text:
    st.info("Load or upload your Master Resume in the sidebar to continue.")
elif not selected_jobs:
    st.info("Select at least one job above (or paste a JD) to start tailoring.")
else:
    if st.button(f"🚀 Run Resume Tailoring for {len(selected_jobs)} Selected Job(s)", type="primary"):
        for job in selected_jobs:
            with st.spinner(f"Analyzing & tailoring resume for: {job['label']}..."):
                app = create_agent_graph(checkpointer=True)
                config = {"configurable": {"thread_id": f"st_{job['key']}_{uuid.uuid4().hex[:6]}"}}
                initial_input = {
                    "job_source": "manual",
                    "raw_job_text": job["raw_text"],
                    "master_resume_md": master_resume_text,
                }
                for _ in app.stream(initial_input, config=config):
                    pass
                st.session_state.graph_runs[job["key"]] = {
                    "label": job["label"],
                    "app": app,
                    "config": config,
                }
        st.success("Tailoring complete! Review the proposed changes below before exporting.")

# --- Step 3: Review, Feedback & Export ---
if st.session_state.graph_runs:
    st.divider()
    st.subheader("Step 3: Review & Export Tailored Resumes")

    for job_key, run_info in st.session_state.graph_runs.items():
        app = run_info["app"]
        config = run_info["config"]
        state_vals = app.get_state(config).values

        parsed_job = state_vals.get("parsed_job")
        fit_report = state_vals.get("fit_report")
        tailored = state_vals.get("tailored_resume")

        with st.container(border=True):
            st.markdown(f"### 📌 {run_info['label']}")

            if parsed_job and fit_report:
                col1, col2, col3 = st.columns(3)
                col1.metric("Match Score", f"{fit_report.match_score}/100")
                col2.metric("Target Role", parsed_job.title)
                col3.metric("Company", parsed_job.company)

                with st.expander("Gap Analysis & ATS Keywords"):
                    st.write("**Matching Skills:**", ", ".join(fit_report.matching_skills))
                    st.write("**Missing Skills:**", ", ".join(fit_report.missing_skills))
                    st.write("**ATS Keywords:**", ", ".join(parsed_job.ats_keywords))

            if tailored:
                st.markdown(f"**Proposed Headline:** `{tailored.headline}`")
                st.markdown(f"**Tailored Summary:** {tailored.tailored_summary}")

                if tailored.bullet_updates:
                    with st.expander(f"View {len(tailored.bullet_updates)} Bullet Point Rewrite(s)"):
                        for b in tailored.bullet_updates:
                            st.markdown(f"**Section:** {b.section}")
                            st.markdown(f"- *Original:* {b.original_text}")
                            st.markdown(f"- *Tailored:* {b.tailored_text}")
                            st.caption(f"Rationale: {b.rationale}")
                            st.divider()

                with st.expander("Preview Full Tailored Markdown"):
                    st.markdown(tailored.full_markdown)

            # HITL Feedback or Approval
            feedback = st.text_input(
                "Optional Feedback (if you want revisions before export)",
                key=f"fb_{job_key}",
            )
            c_rev, c_app = st.columns(2)

            if c_rev.button("🔄 Re-tailor with Feedback", key=f"rev_{job_key}"):
                with st.spinner("Re-tailoring with your feedback..."):
                    app.update_state(config, {"human_approved": False, "human_feedback": feedback})
                    for _ in app.stream(None, config=config):
                        pass
                st.rerun()

            if c_app.button("✅ Approve & Export (.md + .docx)", key=f"app_{job_key}", type="primary"):
                with st.spinner("Generating Markdown and DOCX files..."):
                    app.update_state(config, {"human_approved": True})
                    for _ in app.stream(None, config=config):
                        pass
                st.rerun()

            md_path = state_vals.get("output_markdown_path")
            docx_path = state_vals.get("output_docx_path")
            if md_path and docx_path and os.path.exists(docx_path):
                st.success(f"Exported: `{docx_path}`")
                d1, d2 = st.columns(2)
                with open(docx_path, "rb") as f_docx:
                    d1.download_button(
                        "⬇️ Download DOCX",
                        data=f_docx.read(),
                        file_name=os.path.basename(docx_path),
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key=f"dl_docx_{job_key}",
                    )
                with open(md_path, "rb") as f_md:
                    d2.download_button(
                        "⬇️ Download Markdown",
                        data=f_md.read(),
                        file_name=os.path.basename(md_path),
                        mime="text/markdown",
                        key=f"dl_md_{job_key}",
                    )
