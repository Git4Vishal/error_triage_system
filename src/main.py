"""Main entry point for GCP Error Triage System"""
import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graph.state import create_initial_state
from src.graph.workflow import create_workflow

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_environment():
    """Load environment variables"""

    # Try to load .env file
    env_path = Path(__file__).parent.parent / ".env"
    if env_path.exists():
        load_dotenv(env_path)
        logger.info("Loaded environment from .env file")
    else:
        logger.warning(".env file not found, using system environment variables")


def run_workflow_test():
    """
    Run workflow with synthetic test data.

    Demonstrates end-to-end functionality for various GCP services.
    """

    logger.info("=" * 60)
    logger.info("Running Error Triage System - Test Mode")
    logger.info("=" * 60)

    # Load test data
    data_dir = Path(__file__).parent.parent / "data"
    failures_file = data_dir / "pipeline_failures.json"

    if not failures_file.exists():
        logger.error(f"Test data not found: {failures_file}")
        logger.info("Please run: ./scripts/generate_data.sh")
        return

    with open(failures_file, 'r') as f:
        failures = json.load(f)

    # Use first failure as test case (backwards compatibility)
    test_failure = failures[0]

    logger.info(f"\nTest Case: {test_failure.get('pipeline_name', 'Unknown Service')}")
    logger.info(f"Error Type: {test_failure['error_type']}")
    logger.info(f"Resource ID: {test_failure.get('pipeline_id', 'unknown')}")

    # Create initial state (backwards compatible with pipeline data)
    initial_state = create_initial_state(
        resource_id=test_failure.get('pipeline_id', 'test-resource-123'),
        service_name=test_failure.get('service_name', 'vertex_ai'),
        resource_type=test_failure.get('resource_type', 'vertex_ai'),
        error_timestamp=test_failure['timestamp']
    )

    # Create and run workflow
    logger.info("\n" + "=" * 60)
    logger.info("Executing Workflow")
    logger.info("=" * 60 + "\n")

    workflow = create_workflow()

    # Run workflow
    result = workflow.invoke(initial_state)

    # Display results
    logger.info("\n" + "=" * 60)
    logger.info("Workflow Results")
    logger.info("=" * 60)

    logger.info(f"\n✅ Analysis Complete")
    logger.info(f"Service: {result['service_name']}")
    logger.info(f"Resource: {result['resource_id']}")
    logger.info(f"Error Category: {result['error_category']}")
    logger.info(f"Root Cause: {result['root_cause']['details']}")
    logger.info(f"Confidence: {result['root_cause']['confidence']:.1%}")

    logger.info(f"\n📚 Knowledge Retrieval")
    logger.info(f"Similar Issues Found: {len(result['similar_issues'])}")

    if result['similar_issues']:
        logger.info(f"Top Match: {result['similar_issues'][0]['issue']}")

    logger.info(f"\n🔧 Remediation")
    logger.info(f"Auto-fixable: {result['is_auto_fixable']}")
    logger.info(f"Auto-fix Applied: {result['auto_fix_applied']}")

    if result['fix_result']:
        logger.info(f"Fix Status: {result['fix_result']['status']}")
        logger.info(f"Fix Message: {result['fix_result']['message']}")

    logger.info(f"\n📢 Notification")
    logger.info(f"Notification Sent: {result['notification'] is not None}")

    logger.info(f"\n⏱️  Performance")
    logger.info(f"Total Processing Time: {result['total_processing_time_seconds']:.2f}s")

    # Save results
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)

    output_file = output_dir / f"workflow_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2, default=str)

    logger.info(f"\n💾 Results saved to: {output_file}")

    return result


def run_workflow_from_event(event_data: dict):
    """
    Run workflow from Cloud Logging Pub/Sub event.

    Production entry point for Cloud Functions.

    Args:
        event_data: Dict with resource_id, service_name, error_timestamp, etc.
    """

    logger.info("Processing error event from Cloud Logging")

    # Extract event data
    resource_id = event_data.get('resource_id') or event_data.get('pipeline_id')
    service_name = event_data.get('service_name', 'unknown')
    resource_type = event_data.get('resource_type', service_name)
    error_timestamp = event_data.get('error_timestamp') or event_data.get('timestamp', datetime.now().isoformat())
    project_id = event_data.get('project_id', os.getenv('GCP_PROJECT_ID', 'unknown-project'))
    severity = event_data.get('severity', 'ERROR')
    log_filter = event_data.get('log_filter')

    if not resource_id:
        logger.error("No resource_id in event data")
        return None

    # Create initial state
    initial_state = create_initial_state(
        resource_id=resource_id,
        service_name=service_name,
        resource_type=resource_type,
        error_timestamp=error_timestamp,
        project_id=project_id,
        severity=severity,
        log_filter=log_filter
    )

    # Run workflow
    workflow = create_workflow()
    result = workflow.invoke(initial_state)

    # Log to BigQuery (production)
    try:
        from google.cloud import bigquery

        client = bigquery.Client()
        table_id = f"{os.getenv('GCP_PROJECT_ID')}.{os.getenv('BQ_DATASET')}.{os.getenv('BQ_TABLE')}"

        # Flatten result for BigQuery
        bq_row = {
            "resource_id": result['resource_id'],
            "service_name": result['service_name'],
            "resource_type": result['resource_type'],
            "error_timestamp": result['error_timestamp'],
            "error_category": result['error_category'],
            "error_type": result['error_type'],
            "root_cause": json.dumps(result['root_cause']),
            "auto_fix_applied": result['auto_fix_applied'],
            "processing_time_seconds": result['total_processing_time_seconds'],
            "workflow_timestamp": result['workflow_end_time'],
            "project_id": result['project_id']
        }

        errors = client.insert_rows_json(table_id, [bq_row])

        if errors:
            logger.error(f"Failed to log to BigQuery: {errors}")
        else:
            logger.info("Logged result to BigQuery")

    except Exception as e:
        logger.warning(f"Could not log to BigQuery: {e}")

    return result


def main():
    """Main entry point with CLI"""

    parser = argparse.ArgumentParser(
        description="GCP Error Triage System - Automated error diagnosis and remediation"
    )
    parser.add_argument("--test", action="store_true", help="Run test workflow")
    parser.add_argument("--resource-id", help="Resource identifier (job ID, instance, etc.)")
    parser.add_argument("--service", help="GCP service name (cloud_run, cloud_function, gke, vertex_ai, etc.)")
    parser.add_argument("--timestamp", help="Error timestamp (ISO format)")
    parser.add_argument("--project", help="GCP project ID")

    # Backwards compatibility
    parser.add_argument("--pipeline-id", help="(Deprecated) Use --resource-id instead")
    parser.add_argument("--pipeline-name", help="(Deprecated) Use --service instead")

    args = parser.parse_args()

    # Load environment
    load_environment()

    if args.test:
        # Run test workflow
        run_workflow_test()

    elif args.resource_id or args.pipeline_id:
        # Run workflow for specific resource
        resource_id = args.resource_id or args.pipeline_id
        service_name = args.service or args.pipeline_name or "unknown"

        event_data = {
            "resource_id": resource_id,
            "service_name": service_name,
            "error_timestamp": args.timestamp or datetime.now().isoformat(),
            "project_id": args.project or os.getenv('GCP_PROJECT_ID', 'unknown-project')
        }
        run_workflow_from_event(event_data)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
