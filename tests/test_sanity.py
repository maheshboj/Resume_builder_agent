"""Verification script to test syntax, imports, and schema compatibility."""
import sys
import os

# Add root directory to sys.path
sys.path.insert(0, os.path.abspath("."))

def test_imports_and_schemas():
    print("Testing core imports and schemas...")
    from src.schemas import (
        JobPostingDetails,
        JobFitReport,
        BulletPointUpdate,
        TailoredResume,
        AgentState
    )
    from src.utils.doc_generator import save_resume_files
    
    # Test schema instantiation
    job = JobPostingDetails(
        title="AI Engineer",
        company="TechCorp",
        required_skills=["Python", "LangGraph"],
        responsibilities=["Build agent systems"],
        ats_keywords=["Python", "LangGraph", "FastAPI"]
    )
    assert job.title == "AI Engineer"
    print("✓ Pydantic schemas verified.")

    # Test doc generator
    sample_md = "# Jane Doe\n\n## Summary\nExperienced AI Engineer.\n\n- Spearheaded LLM microservice"
    md_path, docx_path = save_resume_files(sample_md, "Test_Verification_Resume")
    assert os.path.exists(md_path)
    assert os.path.exists(docx_path)
    print(f"✓ Document generation verified: {md_path}, {docx_path}")

    from tempfile import TemporaryDirectory
    from pathlib import Path
    from langchain_core.language_models.fake_chat_models import FakeListChatModel
    from src.replay_capture import ReplayCapture
    from src.resume_agent import ResumeWorkflow

    with TemporaryDirectory() as temp_dir:
        capture = ReplayCapture(
            job_label="Test job",
            job_source="Test input",
            raw_job_text="Sample job posting",
            master_resume_md="# Sample Resume",
            path=Path(temp_dir) / "capture.json",
        )
        workflow = ResumeWorkflow(
            job_source="manual",
            raw_job_text="Sample job posting",
            master_resume_md="# Sample Resume",
            capture=capture,
        )
        agent = workflow.create_agent(model=FakeListChatModel(responses=["Ready."]))
        assert {tool.name for tool in workflow.get_tools()} == {
            "fetch_job_description",
            "extract_job_requirements",
            "analyze_resume_fit",
            "tailor_resume",
        }
        assert agent is not None
    print("✓ Deep Agent created with the resume workflow tools.")

    print("\nALL LOCAL SANITY CHECKS PASSED SUCCESSFULLY! 🎉")

if __name__ == "__main__":
    test_imports_and_schemas()
