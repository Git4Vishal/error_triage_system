"""Generate synthetic Vertex AI Pipeline failure logs"""
import random
import json
from datetime import datetime, timedelta
from typing import List, Dict
from pathlib import Path

FAILURE_PATTERNS = {
    "resource_exhaustion": {
        "error_type": "ResourceExhausted",
        "messages": [
            "Container exceeded memory limit (4Gi). Process killed by OOM killer.",
            "Disk space exhausted. Unable to write checkpoint file.",
            "CPU quota exceeded for region us-central1. Consider using different region."
        ],
        "remediation": "Increase resource allocation in component spec"
    },
    "dependency_error": {
        "error_type": "ModuleNotFoundError",
        "messages": [
            "No module named 'sklearn'. Add to requirements.txt",
            "ImportError: cannot import name 'BatchPredictionJob' from 'google.cloud.aiplatform'",
            "Package version conflict: pandas 2.0 required but 1.5 installed"
        ],
        "remediation": "Fix dependency in requirements.txt"
    },
    "data_error": {
        "error_type": "ValueError",
        "messages": [
            "Input file gs://bucket/data.csv not found",
            "DataFrame has null values in required column 'user_id'",
            "Schema mismatch: expected 15 columns, got 12"
        ],
        "remediation": "Validate input data schema"
    },
    "timeout": {
        "error_type": "TimeoutError",
        "messages": [
            "Component execution exceeded 3600s timeout",
            "BigQuery job timeout after 6 hours",
            "Training job timeout: no convergence after 24h"
        ],
        "remediation": "Increase timeout or optimize processing"
    },
    "permission_error": {
        "error_type": "PermissionDenied",
        "messages": [
            "Service account lacks storage.objects.get permission",
            "Insufficient IAM permissions to access BigQuery dataset",
            "403 Forbidden: Access denied to Vertex AI API"
        ],
        "remediation": "Grant required IAM permissions"
    }
}

def generate_pipeline_failure_log(
        failure_type: str = None,
        timestamp: datetime = None
) -> Dict:
    """Generate a single pipeline failure log"""

    if failure_type is None:
        failure_type = random.choice(list(FAILURE_PATTERNS.keys()))

    if timestamp is None:
        timestamp = datetime.now() - timedelta(hours=random.randint(1, 72))

    pattern = FAILURE_PATTERNS[failure_type]

    log = {
        "pipeline_id": f"pipeline-{random.randint(1000, 9999)}",
        "pipeline_name": random.choice([
            "customer-churn-training",
            "recommendation-inference",
            "data-validation-pipeline",
            "feature-engineering-batch"
        ]),
        "timestamp": timestamp.isoformat(),
        "error_type": pattern["error_type"],
        "error_message": random.choice(pattern["messages"]),
        "component": random.choice([
            "data-preprocessing",
            "model-training",
            "model-evaluation",
            "batch-prediction"
        ]),
        "stack_trace": generate_stack_trace(failure_type),
        "metadata": {
            "region": random.choice(["us-central1", "us-east1", "us-west1"]),
            "duration_seconds": random.randint(60, 3600),
            "retry_count": random.randint(0, 3)
        }
    }

    return log

def generate_stack_trace(failure_type: str) -> str:
    """Generate realistic stack trace"""
    base_trace = """
Traceback (most recent call last):
  File "/opt/conda/lib/python3.10/site-packages/kfp/components/executor.py", line 120, in execute
    result = component_func(**inputs)
  File "/component/src/main.py", line 45, in run_training
    model.fit(X_train, y_train)
"""

    if failure_type == "resource_exhaustion":
        return base_trace + "MemoryError: Unable to allocate array with shape (1000000, 1000)"
    elif failure_type == "dependency_error":
        return base_trace + "ModuleNotFoundError: No module named 'sklearn'"
    elif failure_type == "data_error":
        return base_trace + "ValueError: DataFrame contains null values in column 'user_id'"
    else:
        return base_trace + f"{FAILURE_PATTERNS[failure_type]['error_type']}: Operation failed"

def generate_dataset(
        num_logs: int = 100,
        output_path: Path = None
) -> List[Dict]:
    """Generate dataset of pipeline failure logs"""

    logs = []
    for i in range(num_logs):
        # Weight distribution to make resource_exhaustion most common
        weights = [0.4, 0.25, 0.15, 0.1, 0.1]
        failure_type = random.choices(
            list(FAILURE_PATTERNS.keys()),
            weights=weights
        )[0]

        log = generate_pipeline_failure_log(failure_type)
        logs.append(log)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(logs, f, indent=2)
        print(f"Generated {num_logs} pipeline failure logs at {output_path}")

    return logs

# Generate runbook knowledge base
RUNBOOK_ENTRIES = [
    {
        "issue": "Container OOM (Out of Memory)",
        "symptoms": ["memory limit exceeded", "OOM killer", "container killed"],
        "root_cause": "Component memory allocation insufficient for dataset size",
        "solution": """
1. Increase memory allocation in component decorator:
   @component(memory="8Gi")  # Increase from 4Gi
   
2. Or optimize data processing:
   - Use chunked reading: pd.read_csv(file, chunksize=10000)
   - Enable garbage collection: import gc; gc.collect()
   - Use data streaming instead of loading entire dataset
        """,
        "prevention": "Monitor memory usage with Cloud Monitoring alerts"
    },
    {
        "issue": "Missing Python Dependencies",
        "symptoms": ["ModuleNotFoundError", "ImportError", "No module named"],
        "root_cause": "Package not installed or version mismatch",
        "solution": """
1. Add missing package to requirements.txt:
   scikit-learn==1.3.0
   
2. Rebuild component image:
   docker build -t gcr.io/project/component:v2 .
   docker push gcr.io/project/component:v2
   
3. Update pipeline to use new image
        """,
        "prevention": "Use dependency locking (pip-compile) and automated testing"
    }
]

def generate_runbook_db(output_path: Path = None) -> List[Dict]:
    """Generate runbook knowledge base"""
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(RUNBOOK_ENTRIES, f, indent=2)
        print(f"Generated runbook database at {output_path}")

    return RUNBOOK_ENTRIES

if __name__ == "__main__":
    # Generate datasets - use relative path from scripts directory
    output_dir = Path(__file__).parent / "sample_logs"
    output_dir.mkdir(parents=True, exist_ok=True)

    logs_path = output_dir / "pipeline_failures.json"
    runbook_path = output_dir / "runbook.json"

    generate_dataset(num_logs=100, output_path=logs_path)
    generate_runbook_db(output_path=runbook_path)

    print(f"\n✅ Data generated in: {output_dir.absolute()}")