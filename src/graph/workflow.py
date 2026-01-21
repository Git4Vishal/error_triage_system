"""LangGraph workflow orchestration for generic error triage"""
from langgraph.graph import StateGraph, END
from ..graph.state import ErrorTriageState
from ..agents.log_analyzer import log_analysis_agent
from ..agents.knowledge_retriever import knowledge_retrieval_agent
from ..agents.remediation_executor import remediation_agent
from ..agents.notification_generator import notification_agent
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def should_notify(state: ErrorTriageState) -> str:
    """
    Conditional routing: notify only if manual intervention needed.

    Returns:
        "notify" if manual intervention needed, END otherwise
    """

    if state.get("auto_fix_applied"):
        logger.info("Auto-fix applied successfully, skipping notification")
        return END
    else:
        logger.info("Manual intervention required, routing to notification")
        return "notify"

def finalize_workflow(state: ErrorTriageState) -> dict:
    """Add workflow completion metadata"""

    end_time = datetime.now()
    start_time = datetime.fromisoformat(state["workflow_start_time"])
    duration = (end_time - start_time).total_seconds()

    return {
        "workflow_end_time": end_time.isoformat(),
        "total_processing_time_seconds": duration
    }

def create_workflow() -> StateGraph:
    """
    Create the LangGraph workflow for generic error triage.

    Workflow:
    1. Analyze logs → 2. Retrieve knowledge → 3. Attempt remediation → 4. Notify (conditional)

    Supports any GCP service: Cloud Run, Cloud Functions, GKE, Vertex AI, etc.

    Returns:
        Compiled StateGraph
    """

    # Create graph
    workflow = StateGraph(ErrorTriageState)

    # Add nodes
    workflow.add_node("analyze_logs", log_analysis_agent)
    workflow.add_node("retrieve_knowledge", knowledge_retrieval_agent)
    workflow.add_node("remediate", remediation_agent)
    workflow.add_node("notify", notification_agent)
    workflow.add_node("finalize", finalize_workflow)

    # Define edges
    workflow.set_entry_point("analyze_logs")

    # Sequential: analyze → retrieve
    workflow.add_edge("analyze_logs", "retrieve_knowledge")

    # Sequential: retrieve → remediate
    workflow.add_edge("retrieve_knowledge", "remediate")

    # Conditional: remediate → notify OR finalize
    workflow.add_conditional_edges(
        "remediate",
        should_notify,
        {
            "notify": "notify",
            END: "finalize"
        }
    )

    # Both paths lead to finalize
    workflow.add_edge("notify", "finalize")
    workflow.add_edge("finalize", END)

    # Compile
    app = workflow.compile()

    logger.info("Workflow compiled successfully")
    return app

def visualize_workflow(output_path: str = "workflow_diagram.png"):
    """
    Generate visualization of the workflow.

    Requires: pip install pygraphviz (optional)
    """

    try:
        from IPython.display import Image, display

        workflow = create_workflow()

        # Get mermaid diagram
        diagram = workflow.get_graph().draw_mermaid()

        logger.info("Workflow diagram:")
        logger.info(diagram)

        return diagram

    except ImportError:
        logger.warning("IPython not available for visualization")
        return None