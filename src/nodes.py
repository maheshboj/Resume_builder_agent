"""Nodes for LangGraph: Extraction, Analysis, Tailoring, and Exporter."""
import os
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from src.config import get_llm
from src.schemas import (
    AgentState,
    JobPostingDetails,
    JobFitReport,
    TailoredResume,
)
from src.browser_agent import run_browser_search
from src.gmail_agent import DEFAULT_HIRIST_QUERY, fetch_latest_job_alert_text


def browser_fetch_node(state: AgentState) -> Dict[str, Any]:
    """Node 1: Fetches job text from Gmail Job Alerts (default) or Browser-use."""
    # If raw job text is already provided, skip external fetch
    if state.raw_job_text and len(state.raw_job_text.strip()) > 50:
        return {"raw_job_text": state.raw_job_text}

    if state.job_source == "gmail":
        try:
            query = state.gmail_query or DEFAULT_HIRIST_QUERY
            gmail_text = fetch_latest_job_alert_text(query=query, limit=1)
            if gmail_text:
                return {"raw_job_text": gmail_text}
        except Exception:
            pass  # Fall back to Browser-use if token.json is missing or Gmail fails

    target = state.job_url or state.job_query or "AI Engineer Job Posting"
    raw_text = run_browser_search(target, headless=False)
    return {"raw_job_text": raw_text}


def parse_job_node(state: AgentState) -> Dict[str, Any]:
    """Node 2: Structured information extraction from raw job text using Pydantic."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(JobPostingDetails)

    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert technical recruiter. Extract structured information from the provided job description."),
        ("user", "Job Description:\n\n{raw_text}\n\nExtract all key details accurately.")
    ])

    chain = prompt | structured_llm
    parsed = chain.invoke({"raw_text": state.raw_job_text or "No text provided"})
    return {"parsed_job": parsed}


def fit_analysis_node(state: AgentState) -> Dict[str, Any]:
    """Node 3: Compares master resume against job requirements (Gap Analysis)."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(JobFitReport)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an ATS optimization specialist and career coach.
Analyze the candidate's Master Resume against the extracted Job Posting.
Evaluate strictly on evidence in the resume. DO NOT assume skills the candidate has not mentioned.
Identify matches, gaps, and give clear recommendations for STAR-method bullet tailoring."""),
        ("user", """Job Posting Details:
{job_json}

Master Resume:
{master_resume}

Provide the Fit Report.""")
    ])

    chain = prompt | structured_llm
    report = chain.invoke({
        "job_json": state.parsed_job.model_dump_json() if state.parsed_job else "{}",
        "master_resume": state.master_resume_md or ""
    })
    return {"fit_report": report}


def tailor_resume_node(state: AgentState) -> Dict[str, Any]:
    """Node 4: Tailors resume bullet points and summary without hallucination."""
    llm = get_llm()
    structured_llm = llm.with_structured_output(TailoredResume)

    feedback_context = f"\nHuman Reviewer Feedback to address: {state.human_feedback}" if state.human_feedback else ""

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an elite executive resume writer.
Your mission is to rewrite and tailor the candidate's Master Resume for the target job.
RULES:
1. STRICT HONESTY: Do NOT invent experiences, companies, or tools the candidate did not use.
2. STAR METHOD: Reframe existing bullet points to emphasize Situation/Task, Action, and Measurable Result where possible.
3. ATS ALIGNMENT: Integrate matched keywords naturally into technical skills and bullet points.
4. HEADLINE & SUMMARY: Write a punchy 2-3 sentence summary specifically targeting this role.
5. Provide the complete updated markdown resume in full_markdown."""),
        ("user", """Target Job Posting:
{job_json}

Fit & Gap Report:
{fit_json}

Master Resume:
{master_resume}
{feedback}

Generate the tailored resume.""")
    ])

    chain = prompt | structured_llm
    tailored = chain.invoke({
        "job_json": state.parsed_job.model_dump_json() if state.parsed_job else "{}",
        "fit_json": state.fit_report.model_dump_json() if state.fit_report else "{}",
        "master_resume": state.master_resume_md or "",
        "feedback": feedback_context
    })
    return {"tailored_resume": tailored}


def export_documents_node(state: AgentState) -> Dict[str, Any]:
    """Node 5: Writes final tailored resume to Markdown and DOCX."""
    from src.utils.doc_generator import save_resume_files

    company = state.parsed_job.company if state.parsed_job else "Company"
    title = state.parsed_job.title if state.parsed_job else "Job"
    
    clean_company = "".join(c for c in company if c.isalnum() or c in (" ", "_")).rstrip()
    filename_prefix = f"Tailored_Resume_{clean_company.replace(' ', '_')}"

    md_path, docx_path = save_resume_files(
        markdown_content=state.tailored_resume.full_markdown if state.tailored_resume else "",
        filename_prefix=filename_prefix
    )

    return {
        "output_markdown_path": md_path,
        "output_docx_path": docx_path
    }
