"""Integration tests for workflow"""
import pytest
from src.graph.workflow import create_workflow, should_notify
from src.graph.state import create_initial_state

def test_workflow_compilation():
    """Test that workflow compiles without errors"""

    workflow = create_workflow()
    assert workflow is not None

def test_conditional_routing_auto_fix():
    """Test conditional routing when auto-fix is applied"""

    state = create_initial_state("test-123", "test-pipeline")
    state["auto_fix_applied"] = True

    route = should_notify(state)
    assert route == "END"  # Should skip notification

def test_conditional_routing_manual():
    """Test conditional routing when manual intervention needed"""

    state = create_initial_state("test-123", "test-pipeline")
    state["auto_fix_applied"] = False

    route = should_notify(state)
    assert route == "notify"  # Should send notification

@pytest.mark.integration
def test_end_to_end_workflow():
    """
    Full integration test with real workflow execution.

    Uses synthetic data from data/pipeline_failures.json
    """

    import json
    from pathlib import Path

    # Load test data
    data_path = Path(__file__).parent.parent / "data" / "pipeline_failures.json"

    if not data_path.exists():
        pytest.skip("Test data not found - run generate_data.sh")

    with open(data_path, 'r') as f:
        failures = json.load(f)

    # Test with first failure
    test_case = failures[0]

    state = create_initial_state(
        pipeline_id=test_case['pipeline_id'],
        pipeline_name=test_case['pipeline_name'],
        failure_timestamp=test_case['timestamp']
    )

    workflow = create_workflow()
    result = workflow.invoke(state)

    # Verify complete execution
    assert result['workflow_end_time'] is not None
    assert result['total_processing_time_seconds'] > 0
    assert result['error_category'] != "unknown"

    print(f"\n✅ End-to-End Test Passed")
    print(f"Pipeline: {result['pipeline_name']}")
    print(f"Error: {result['error_category']}")
    print(f"Auto-fixed: {result['auto_fix_applied']}")
    print(f"Duration: {result['total_processing_time_seconds']:.2f}s")