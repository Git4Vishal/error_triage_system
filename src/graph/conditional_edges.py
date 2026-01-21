"""Conditional edge logic for workflow routing"""
from ..graph.state import PipelineHealthState
from typing import Literal

def should_auto_remediate(state: PipelineHealthState) -> Literal["remediate", "notify"]:
    """
    Decide whether to attempt auto-remediation or go straight to notification.

    Criteria:
    - High confidence in diagnosis (>0.7)
    - Error category is auto-fixable
    - No previous failed remediation attempts

    Returns:
        "remediate" to attempt fix, "notify" to skip to notification
    """

    confidence = state.get("root_cause", {}).get("confidence", 0.0)
    error_category = state.get("error_category", "unknown")

    # Auto-fixable categories
    auto_fixable = ["resource_exhaustion", "dependency_error", "timeout"]

    if confidence < 0.7:
        return "notify"

    if error_category not in auto_fixable:
        return "notify"

    return "remediate"

def should_escalate(state: PipelineHealthState) -> Literal["notify", "END"]:
    """
    Decide whether to escalate to human or end workflow.

    Returns:
        "notify" if manual intervention needed, END otherwise
    """

    if state.get("auto_fix_applied"):
        return "END"

    # If fix failed but category was auto-fixable, still notify
    if state.get("is_auto_fixable"):
        return "notify"

    # Manual intervention required
    return "notify"