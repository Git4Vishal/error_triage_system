"""Unit tests for agents"""
import pytest
from src.graph.state import create_initial_state, PipelineHealthState
from src.agents.log_analyzer import LogAnalyzerAgent
from src.agents.remediation_executor import RemediationExecutorAgent
from langchain_google_genai import ChatGoogleGenerativeAI
import os

@pytest.fixture
def sample_state():
    """Create sample state for testing"""
    return create_initial_state(
        pipeline_id="test-pipeline-123",
        pipeline_name="test-training-pipeline"
    )

@pytest.fixture
def llm():
    """Create LLM instance"""
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp"),
        temperature=0.0
    )

def test_log_analyzer_pattern_matching(llm, sample_state):
    """Test log analyzer pattern matching"""

    analyzer = LogAnalyzerAgent(llm)

    # Test OOM error
    oom_message = "Container exceeded memory limit (4Gi). Process killed by OOM killer."
    category = analyzer._pattern_match_category(oom_message)
    assert category == "resource_exhaustion"

    # Test import error
    import_message = "ModuleNotFoundError: No module named 'sklearn'"
    category = analyzer._pattern_match_category(import_message)
    assert category == "dependency_error"

    # Test timeout
    timeout_message = "Component execution exceeded 3600s timeout"
    category = analyzer._pattern_match_category(timeout_message)
    assert category == "timeout"

def test_remediation_auto_fixable():
    """Test remediation auto-fix detection"""

    executor = RemediationExecutorAgent()

    # Auto-fixable
    assert executor.is_auto_fixable("resource_exhaustion") == True
    assert executor.is_auto_fixable("dependency_error") == True
    assert executor.is_auto_fixable("timeout") == True

    # Not auto-fixable
    assert executor.is_auto_fixable("permission_error") == False
    assert executor.is_auto_fixable("data_error") == False
    assert executor.is_auto_fixable("unknown") == False

def test_remediation_executor_resource_fix(sample_state):
    """Test resource exhaustion fix"""

    executor = RemediationExecutorAgent()

    # Set error category
    sample_state["error_category"] = "resource_exhaustion"

    result = executor.execute_fix(sample_state)

    assert result["is_auto_fixable"] == True
    assert "fix_result" in result
    assert result["fix_result"]["action_taken"] == "update_resources"

@pytest.mark.asyncio
async def test_workflow_execution(sample_state):
    """Test complete workflow execution"""

    from src.graph.workflow import create_workflow

    workflow = create_workflow()

    # This will use mock logs from synthetic data
    result = workflow.invoke(sample_state)

    # Verify all required fields are populated
    assert "error_category" in result
    assert "root_cause" in result
    assert "remediation_plan" in result
    assert "is_auto_fixable" in result
    assert "workflow_end_time" in result

    print(f"\nWorkflow Test Results:")
    print(f"Error Category: {result['error_category']}")
    print(f"Auto-fixable: {result['is_auto_fixable']}")
    print(f"Processing Time: {result['total_processing_time_seconds']:.2f}s")