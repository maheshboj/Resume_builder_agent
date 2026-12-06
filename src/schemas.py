"""Pydantic schemas representing the State and Data Models for the Agent."""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class JobPostingDetails(BaseModel):
    """Structured extraction of a job posting."""
    title: str = Field(description="Target job title")
    company: str = Field(description="Company name")
    location: Optional[str] = Field(default=None, description="Job location or Remote status")
    seniority_level: Optional[str] = Field(default="Not specified", description="e.g. Intern, Entry-level, Mid, Senior")
    required_skills: List[str] = Field(default_factory=list, description="Must-have technical and domain skills")
    preferred_skills: List[str] = Field(default_factory=list, description="Nice-to-have skills")
    responsibilities: List[str] = Field(default_factory=list, description="Key duties and deliverables")
    ats_keywords: List[str] = Field(default_factory=list, description="Keywords critical for ATS algorithms")


class JobFitReport(BaseModel):
    """Analysis of candidate fit against the job requirements."""
    match_score: int = Field(description="Fit score out of 100 based strictly on experience")
    matching_skills: List[str] = Field(description="Skills candidate already possesses")
    missing_skills: List[str] = Field(description="Required skills missing from candidate's profile")
    strongest_selling_points: List[str] = Field(description="Top 3-4 strengths to highlight")
    recommendations: List[str] = Field(description="Strategy for tailoring bullet points")


class BulletPointUpdate(BaseModel):
    """Represents a specific bullet point change for educational clarity."""
    section: str = Field(description="e.g. Experience / Project name")
    original_text: str = Field(description="Original bullet point text")
    tailored_text: str = Field(description="Rewritten bullet point using STAR and ATS keywords")
    rationale: str = Field(description="Why this change improves job alignment")


class TailoredResume(BaseModel):
    """The generated tailored resume content."""
    headline: str = Field(description="Targeted professional title / headline")
    tailored_summary: str = Field(description="2-3 sentence tailored profile summary")
    highlighted_skills: List[str] = Field(description="Relevant technical skills grouped or prioritized")
    bullet_updates: List[BulletPointUpdate] = Field(default_factory=list, description="List of bullet modifications")
    full_markdown: str = Field(description="Complete revised resume in Markdown format")


class AgentState(BaseModel):
    """LangGraph State holding the entire pipeline context."""
    job_source: str = "gmail"  # "gmail" or "browser"
    gmail_query: Optional[str] = None
    job_query: Optional[str] = None
    job_url: Optional[str] = None
    raw_job_text: Optional[str] = None
    parsed_job: Optional[JobPostingDetails] = None
    master_resume_md: Optional[str] = None
    fit_report: Optional[JobFitReport] = None
    tailored_resume: Optional[TailoredResume] = None
    human_approved: bool = False
    human_feedback: Optional[str] = None
    output_markdown_path: Optional[str] = None
    output_docx_path: Optional[str] = None
