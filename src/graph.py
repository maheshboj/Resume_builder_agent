"""LangGraph Pipeline Definition with Human-in-the-Loop review gate."""
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from src.schemas import AgentState
from src.nodes import (
    browser_fetch_node,
    parse_job_node,
    fit_analysis_node,
    tailor_resume_node,
    export_documents_node,
)


def review_checkpoint_node(state: AgentState) -> Dict[str, Any]:
    """Human-in-the-loop review node.
    
    When running in LangGraph with an interrupt, this node halts execution
    allowing the user to inspect the state, approve, or provide feedback.
    """
    return {}


def should_continue(state: AgentState) -> Literal["export_documents", "tailor_resume"]:
    """Conditional Edge: If approved by user, proceed to export; otherwise re-tailor with feedback."""
    if state.human_approved:
        return "export_documents"
    return "tailor_resume"


def create_agent_graph(checkpointer: bool = True):
    """Builds and compiles the complete LangGraph workflow."""
    workflow = StateGraph(AgentState)

    # Add Nodes
    workflow.add_node("browser_fetch", browser_fetch_node)
    workflow.add_node("parse_job", parse_job_node)
    workflow.add_node("fit_analysis", fit_analysis_node)
    workflow.add_node("tailor_resume", tailor_resume_node)
    workflow.add_node("human_review", review_checkpoint_node)
    workflow.add_node("export_documents", export_documents_node)

    # Define Linear Flow into Review
    workflow.add_edge(START, "browser_fetch")
    workflow.add_edge("browser_fetch", "parse_job")
    workflow.add_edge("parse_job", "fit_analysis")
    workflow.add_edge("fit_analysis", "tailor_resume")
    workflow.add_edge("tailor_resume", "human_review")

    # Conditional Branch based on student's approval
    workflow.add_conditional_edges(
        "human_review",
        should_continue,
        {
            "export_documents": "export_documents",
            "tailor_resume": "tailor_resume",
        }
    )

    workflow.add_edge("export_documents", END)

    if checkpointer:
        memory = MemorySaver()
        # Set interrupt before human_review so execution halts for user feedback
        app = workflow.compile(
            checkpointer=memory,
            interrupt_before=["human_review"]
        )
    else:
        app = workflow.compile()

    return app
