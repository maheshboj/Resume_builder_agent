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

    # Test LangGraph structure compile
    from src.graph import create_agent_graph
    graph = create_agent_graph(checkpointer=True)
    assert graph is not None
    print("✓ LangGraph StateGraph compiled successfully with checkpointing.")

    print("\nALL LOCAL SANITY CHECKS PASSED SUCCESSFULLY! 🎉")

if __name__ == "__main__":
    test_imports_and_schemas()
