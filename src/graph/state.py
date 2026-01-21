"""State management for error triage workflow"""
from typing import TypedDict, Optional, List, Dict, Literal
from datetime import datetime

class ErrorTriageState(TypedDict):
    """
    Workflow state tracking error diagnosis and remediation for any GCP service.

    State flows through agents:
    1. Log Analyzer: Populates error_logs, root_cause
    2. Knowledge Retriever: Populates remediation_plan, similar_issues
    3. Remediation Executor: Populates auto_fix_applied, fix_result
    4. Notification Generator: Populates notification
    """

    # Input fields - Generic across all services
    resource_id: str  # Resource identifier (job ID, instance ID, function name, etc.)
    service_name: str  # GCP service name (cloud_run, cloud_function, vertex_ai, gke, etc.)
    resource_type: str  # GCP resource type from Cloud Logging
    error_timestamp: str  # When the error occurred

    # Log context from Cloud Logging
    log_filter: Optional[str]  # Original Cloud Logging filter that triggered this
    project_id: str  # GCP project ID
    severity: str  # Log severity (ERROR, CRITICAL, etc.)

    # Log analysis outputs
    error_logs: List[str]
    error_type: str
    error_category: Literal[
        "resource_exhaustion",
        "dependency_error",
        "data_error",
        "timeout",
        "permission_error",
        "configuration_error",
        "network_error",
        "unknown"
    ]
    root_cause: Dict[str, str]  # {"category": str, "details": str, "confidence": float}

    # Knowledge retrieval outputs
    similar_issues: List[Dict[str, str]]  # From runbook search
    remediation_plan: Dict[str, str]  # {"solution": str, "steps": List[str]}

    # Remediation outputs
    is_auto_fixable: bool
    auto_fix_applied: bool
    fix_result: Optional[Dict[str, str]]  # {"status": str, "message": str}

    # Notification outputs
    notification: Optional[Dict[str, str]]  # Slack message payload

    # Metadata
    workflow_start_time: str
    workflow_end_time: Optional[str]
    total_processing_time_seconds: Optional[float]

def create_initial_state(
        resource_id: str,
        service_name: str,
        resource_type: str = "generic",
        error_timestamp: str = None,
        project_id: str = None,
        severity: str = "ERROR",
        log_filter: str = None
) -> ErrorTriageState:
    """
    Create initial state for error triage workflow.

    Args:
        resource_id: Unique identifier for the resource (job ID, instance, etc.)
        service_name: GCP service name (cloud_run, cloud_function, vertex_ai, etc.)
        resource_type: GCP resource type from Cloud Logging
        error_timestamp: When the error occurred (ISO format)
        project_id: GCP project ID
        severity: Log severity level
        log_filter: Cloud Logging filter used

    Returns:
        Initial ErrorTriageState
    """
    import os

    if error_timestamp is None:
        error_timestamp = datetime.now().isoformat()

    if project_id is None:
        project_id = os.getenv("GCP_PROJECT_ID", "unknown-project")

    return ErrorTriageState(
        # Inputs
        resource_id=resource_id,
        service_name=service_name,
        resource_type=resource_type,
        error_timestamp=error_timestamp,
        log_filter=log_filter,
        project_id=project_id,
        severity=severity,

        # Log analysis (to be populated)
        error_logs=[],
        error_type="",
        error_category="unknown",
        root_cause={},

        # Knowledge retrieval (to be populated)
        similar_issues=[],
        remediation_plan={},

        # Remediation (to be populated)
        is_auto_fixable=False,
        auto_fix_applied=False,
        fix_result=None,

        # Notification (to be populated)
        notification=None,

        # Metadata
        workflow_start_time=datetime.now().isoformat(),
        workflow_end_time=None,
        total_processing_time_seconds=None
    )

# Backward compatibility alias
PipelineHealthState = ErrorTriageState