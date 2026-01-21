"""
Cloud Function entry point for GCP Error Triage System.

Triggered by Pub/Sub events from Cloud Logging Log Router.
Handles errors from any GCP service: Cloud Run, Cloud Functions, GKE, Vertex AI, etc.
"""

import os
import json
import logging
import base64
from datetime import datetime
from google.cloud import bigquery

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import workflow (packaged with function)
import sys
sys.path.insert(0, './src')

from graph.state import create_initial_state
from graph.workflow import create_workflow

def process_error_event(event, context):
    """
    Cloud Function entry point for Cloud Logging Pub/Sub events.

    Args:
        event: Pub/Sub event data from Cloud Logging Log Router
        context: Event context

    Returns:
        Success message or error details

    Event format from Cloud Logging:
    {
        "insertId": "...",
        "jsonPayload": {...},
        "logName": "projects/PROJECT_ID/logs/...",
        "receiveTimestamp": "...",
        "resource": {
            "type": "cloud_run_revision",
            "labels": {
                "service_name": "my-service",
                "revision_name": "my-service-v1",
                ...
            }
        },
        "severity": "ERROR",
        "timestamp": "...",
        ...
    }
    """

    logger.info(f"Processing error event: {context.event_id}")

    try:
        # Decode Pub/Sub message
        pubsub_message = base64.b64decode(event['data']).decode('utf-8')
        log_entry = json.loads(pubsub_message)

        logger.info(f"Decoded log entry from: {log_entry.get('logName', 'unknown')}")

        # Extract resource information from Cloud Logging
        resource = log_entry.get('resource', {})
        resource_type = resource.get('type', 'unknown')
        resource_labels = resource.get('labels', {})

        # Map Cloud Logging resource types to service names
        service_mapping = {
            'cloud_run_revision': 'cloud_run',
            'cloud_function': 'cloud_function',
            'k8s_container': 'gke',
            'k8s_pod': 'gke',
            'gce_instance': 'compute_engine',
            'aiplatform.googleapis.com/PipelineJob': 'vertex_ai',
            'gae_app': 'app_engine',
            'cloudsql_database': 'cloud_sql'
        }

        service_name = service_mapping.get(resource_type, 'unknown')

        # Extract resource identifier (varies by service type)
        resource_id = (
            resource_labels.get('service_name') or         # Cloud Run
            resource_labels.get('function_name') or        # Cloud Functions
            resource_labels.get('pod_name') or             # GKE
            resource_labels.get('instance_id') or          # Compute Engine
            resource_labels.get('pipeline_job_id') or      # Vertex AI
            resource_labels.get('module_id') or            # App Engine
            resource_labels.get('database_id') or          # Cloud SQL
            'unknown-resource'
        )

        # Get project ID
        project_id = resource_labels.get('project_id') or log_entry.get('resource', {}).get('labels', {}).get('project_id')
        if not project_id:
            # Extract from logName: projects/PROJECT_ID/logs/...
            log_name = log_entry.get('logName', '')
            if 'projects/' in log_name:
                project_id = log_name.split('projects/')[1].split('/')[0]

        # Get error details
        timestamp = log_entry.get('timestamp', datetime.now().isoformat())
        severity = log_entry.get('severity', 'ERROR')

        logger.info(f"Processing {service_name} error for resource: {resource_id}")

        # Create initial state
        initial_state = create_initial_state(
            resource_id=resource_id,
            service_name=service_name,
            resource_type=resource_type,
            error_timestamp=timestamp,
            project_id=project_id or os.getenv('GCP_PROJECT_ID', 'unknown-project'),
            severity=severity,
            log_filter=None  # Cloud Logging will fetch logs based on resource info
        )

        # Execute workflow
        logger.info("Executing error triage workflow...")
        workflow = create_workflow()
        result = workflow.invoke(initial_state)

        logger.info(f"Workflow completed in {result['total_processing_time_seconds']:.2f}s")

        # Log to BigQuery
        log_to_bigquery(result)

        return {
            "status": "success",
            "service_name": service_name,
            "resource_id": resource_id,
            "auto_fix_applied": result['auto_fix_applied'],
            "processing_time": result['total_processing_time_seconds']
        }

    except Exception as e:
        logger.error(f"Error processing event: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}

def log_to_bigquery(result):
    """Log workflow result to BigQuery for analytics"""

    try:
        project_id = os.getenv('GCP_PROJECT_ID')
        dataset = os.getenv('BQ_DATASET', 'error_triage_monitoring')
        table = os.getenv('BQ_TABLE', 'error_events')

        client = bigquery.Client(project=project_id)
        table_id = f"{project_id}.{dataset}.{table}"

        # Prepare row
        row = {
            "resource_id": result['resource_id'],
            "service_name": result['service_name'],
            "resource_type": result['resource_type'],
            "error_timestamp": result['error_timestamp'],
            "error_category": result['error_category'],
            "error_type": result['error_type'],
            "root_cause": json.dumps(result['root_cause']),
            "is_auto_fixable": result['is_auto_fixable'],
            "auto_fix_applied": result['auto_fix_applied'],
            "fix_result": json.dumps(result.get('fix_result')),
            "processing_time_seconds": result['total_processing_time_seconds'],
            "workflow_timestamp": result['workflow_end_time'],
            "notification_sent": result['notification'] is not None,
            "project_id": result['project_id']
        }

        errors = client.insert_rows_json(table_id, [row])

        if errors:
            logger.error(f"BigQuery insert errors: {errors}")
        else:
            logger.info("Successfully logged to BigQuery")

    except Exception as e:
        logger.warning(f"Could not log to BigQuery: {e}")

# Backwards compatibility for pipeline-specific events
def process_pipeline_failure(event, context):
    """
    Backwards compatible entry point for Vertex AI Pipeline failures.

    Delegates to process_error_event.
    """
    logger.info("Using backwards compatible pipeline failure handler")
    return process_error_event(event, context)

# For local testing
if __name__ == "__main__":
    import base64

    # Test with a Cloud Run error event
    test_log_entry = {
        "insertId": "test-123",
        "logName": "projects/my-project/logs/run.googleapis.com%2Fstderr",
        "resource": {
            "type": "cloud_run_revision",
            "labels": {
                "service_name": "my-api-service",
                "revision_name": "my-api-service-v1",
                "project_id": "my-project",
                "location": "us-central1"
            }
        },
        "severity": "ERROR",
        "timestamp": datetime.now().isoformat(),
        "jsonPayload": {
            "message": "MemoryError: Container exceeded memory limit"
        }
    }

    test_event = {
        'data': base64.b64encode(json.dumps(test_log_entry).encode('utf-8'))
    }

    class MockContext:
        event_id = "test-event-123"

    result = process_error_event(test_event, MockContext())
    print(json.dumps(result, indent=2))
