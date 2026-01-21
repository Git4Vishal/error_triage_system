"""Log Fetcher Tool - Retrieves logs from Cloud Logging for any GCP service"""
from typing import List
from google.cloud import logging as cloud_logging
from datetime import datetime, timedelta
import json
import logging

logger = logging.getLogger(__name__)

class LogFetcherTool:
    """
    Fetches logs from Cloud Logging for any GCP resource.

    Supports multiple resource types:
    - Cloud Run services
    - Cloud Functions
    - GKE containers
    - Vertex AI pipelines
    - Compute Engine VMs
    - Any custom resource with Cloud Logging integration

    In production: Queries actual Cloud Logging API
    For demo: Returns synthetic logs
    """

    # Common resource type mappings
    RESOURCE_TYPE_FILTERS = {
        "cloud_run": "cloud_run_revision",
        "cloud_function": "cloud_function",
        "gke": "k8s_container",
        "vertex_ai": "aiplatform.googleapis.com/PipelineJob",
        "compute_engine": "gce_instance",
        "app_engine": "gae_app",
        "cloud_sql": "cloudsql_database"
    }

    def __init__(self, project_id: str):
        self.project_id = project_id
        self.logging_client = None
        try:
            self.logging_client = cloud_logging.Client(project=project_id)
        except Exception as e:
            logger.warning(f"Could not initialize Cloud Logging client: {e}")

    def build_filter(
            self,
            resource_id: str,
            resource_type: str,
            timestamp: str,
            severity: str = "ERROR",
            custom_filter: str = None,
            time_window_hours: int = 1
    ) -> str:
        """
        Build a Cloud Logging filter query.

        Args:
            resource_id: Resource identifier
            resource_type: GCP resource type
            timestamp: Error timestamp
            severity: Minimum severity level
            custom_filter: Optional custom filter from Pub/Sub message
            time_window_hours: Hours to look back from timestamp

        Returns:
            Cloud Logging filter string
        """
        # If custom filter provided, use it directly
        if custom_filter:
            return custom_filter

        # Parse timestamp
        try:
            error_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except ValueError:
            error_time = datetime.now()

        start_time = error_time - timedelta(hours=time_window_hours)

        # Build filter based on resource type
        base_filter = f'''
            timestamp>="{start_time.isoformat()}"
            AND timestamp<="{error_time.isoformat()}"
            AND severity>="{severity}"
        '''

        # Add resource-specific filters
        if resource_type in self.RESOURCE_TYPE_FILTERS:
            gcp_resource_type = self.RESOURCE_TYPE_FILTERS[resource_type]
            base_filter += f'\n            AND resource.type="{gcp_resource_type}"'

        # Add resource ID filter (flexible to match various label formats)
        if resource_id:
            base_filter += f'\n            AND "{resource_id}"'

        return base_filter

    def fetch_logs(
            self,
            resource_id: str,
            resource_type: str,
            timestamp: str,
            severity: str = "ERROR",
            custom_filter: str = None,
            max_entries: int = 50
    ) -> List[str]:
        """
        Fetch logs from Cloud Logging API for any GCP resource.

        Args:
            resource_id: Resource identifier (job ID, service name, instance ID, etc.)
            resource_type: Service type (cloud_run, cloud_function, vertex_ai, etc.)
            timestamp: Error timestamp (ISO format)
            severity: Minimum severity level
            custom_filter: Optional custom Cloud Logging filter
            max_entries: Maximum log entries to retrieve

        Returns:
            List of log messages
        """

        if not self.logging_client:
            logger.warning("Cloud Logging not available, using mock logs")
            return self._get_mock_logs(resource_id, resource_type)

        try:
            # Build filter
            filter_str = self.build_filter(
                resource_id=resource_id,
                resource_type=resource_type,
                timestamp=timestamp,
                severity=severity,
                custom_filter=custom_filter
            )

            logger.info(f"Fetching logs with filter: {filter_str}")

            # Fetch logs
            entries = list(self.logging_client.list_entries(
                filter_=filter_str,
                max_results=max_entries,
                order_by=cloud_logging.DESCENDING
            ))

            # Extract log messages
            logs = []
            for entry in entries:
                if hasattr(entry, 'payload'):
                    # Handle different payload types
                    if isinstance(entry.payload, dict):
                        # JSON payload
                        msg = entry.payload.get('message', str(entry.payload))
                    else:
                        # Text payload
                        msg = str(entry.payload)
                    logs.append(msg)

            logger.info(f"Fetched {len(logs)} log entries from Cloud Logging")
            return logs if logs else self._get_mock_logs(resource_id, resource_type)

        except Exception as e:
            logger.error(f"Error fetching logs from Cloud Logging: {e}")
            return self._get_mock_logs(resource_id, resource_type)

    def _get_mock_logs(self, resource_id: str, resource_type: str) -> List[str]:
        """
        Return mock logs for demo/testing based on resource type.

        Args:
            resource_id: Resource identifier
            resource_type: Service type

        Returns:
            List of mock log messages
        """

        # Try to load from synthetic data for backwards compatibility
        from pathlib import Path
        data_path = Path(__file__).parent.parent.parent / "data" / "pipeline_failures.json"

        if data_path.exists() and resource_type in ["vertex_ai", "pipeline"]:
            with open(data_path, 'r') as f:
                failures = json.load(f)

            # Find matching resource
            matching = [f for f in failures if f.get('pipeline_id') == resource_id]
            if matching:
                failure = matching[0]
                return [
                    failure.get('error_message', 'Unknown error'),
                    failure.get('stack_trace', 'No stack trace available')
                ]

        # Return resource-type-specific mock logs
        mock_logs = {
            "cloud_run": [
                "Error: Container failed to start",
                "ERROR: Application startup failed with exit code 1",
                "Traceback: ModuleNotFoundError: No module named 'flask'"
            ],
            "cloud_function": [
                "Error: Function execution failed",
                "MemoryError: Function exceeded memory limit (512MB)",
                "Crash: Process terminated due to timeout"
            ],
            "gke": [
                "Error: Pod failed with CrashLoopBackOff",
                "ImagePullBackOff: Failed to pull image from registry",
                "OOMKilled: Container exceeded memory limit"
            ],
            "vertex_ai": [
                "MemoryError: Unable to allocate array",
                "Container exceeded memory limit (4Gi)",
                "Process killed by OOM killer"
            ]
        }

        return mock_logs.get(resource_type, [
            "Generic error occurred in resource",
            f"Resource ID: {resource_id}",
            "Check Cloud Logging for more details"
        ])

def fetch_logs(
        resource_id: str,
        resource_type: str,
        timestamp: str,
        project_id: str = None,
        severity: str = "ERROR",
        custom_filter: str = None
) -> List[str]:
    """
    Convenience function to fetch logs for any GCP resource.

    Args:
        resource_id: Resource identifier
        resource_type: GCP service type
        timestamp: Error timestamp
        project_id: GCP project ID (defaults to env var)
        severity: Minimum severity level
        custom_filter: Optional custom Cloud Logging filter

    Returns:
        List of log messages
    """

    import os
    if project_id is None:
        project_id = os.getenv("GCP_PROJECT_ID", "demo-project")

    fetcher = LogFetcherTool(project_id)
    return fetcher.fetch_logs(
        resource_id=resource_id,
        resource_type=resource_type,
        timestamp=timestamp,
        severity=severity,
        custom_filter=custom_filter
    )

# Backward compatibility
def fetch_pipeline_logs(
        pipeline_id: str,
        timestamp: str,
        project_id: str = None
) -> List[str]:
    """
    Backward compatibility wrapper for pipeline logs.

    Args:
        pipeline_id: Pipeline ID
        timestamp: Failure timestamp
        project_id: GCP project ID

    Returns:
        List of log messages
    """
    return fetch_logs(
        resource_id=pipeline_id,
        resource_type="vertex_ai",
        timestamp=timestamp,
        project_id=project_id
    )
