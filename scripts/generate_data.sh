#!/bin/bash

# Generate synthetic data for Pipeline Health Monitor
# This script creates test datasets for local development and testing

set -e

echo "=========================================="
echo "Generating Synthetic Data"
echo "=========================================="

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORKING_DIR="${PROJECT_ROOT}/scripts"

echo "Project root: ${PROJECT_ROOT}"
echo "WORKING directory: ${WORKING_DIR}"

# Create data directory if it doesn't exist
#mkdir -p "${DATA_DIR}"
mkdir -p "${WORKING_DIR}/sample_logs"

# Activate virtual environment if it exists
if [ -d "${PROJECT_ROOT}/venv" ]; then
    echo "Activating virtual environment..."
    source "${PROJECT_ROOT}/venv/bin/activate"
fi

# Generate pipeline failures
echo ""
echo "Generating pipeline failure logs..."
cd "${PROJECT_ROOT}"
python3 << 'EOF'
import sys
import os
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, 'scripts')
from pipeline_logs import generate_dataset, generate_runbook_db

# Use absolute path relative to project root
project_root = Path.cwd()
data_dir = project_root / "scripts" / "sample_logs"
data_dir.mkdir(parents=True, exist_ok=True)

failures_path = data_dir / "pipeline_failures.json"
runbook_path = data_dir / "runbook.json"

print(f"Project root: {project_root}")
print(f"Data directory: {data_dir}")
print(f"Generating pipeline failures: {failures_path}")
generate_dataset(num_logs=100, output_path=failures_path)

print(f"Generating runbook database: {runbook_path}")
generate_runbook_db(output_path=runbook_path)

print("✅ Synthetic data generation complete!")
EOF

# Verify files were created
echo ""
echo "Verifying generated files..."

if [ -f "${WORKING_DIR}/sample_logs/pipeline_failures.json" ]; then
    echo "✅ pipeline_failures.json created"
    FAILURE_COUNT=$(grep -o '"pipeline_id"' "${WORKING_DIR}/sample_logs/pipeline_failures.json" | wc -l)
    echo "   - Contains ${FAILURE_COUNT} pipeline failures"
else
    echo "❌ pipeline_failures.json not found"
    exit 1
fi

if [ -f "${WORKING_DIR}/sample_logs/runbook.json" ]; then
    echo "✅ runbook.json created"
    RUNBOOK_COUNT=$(grep -o '"issue"' "${WORKING_DIR}/sample_logs/runbook.json" | wc -l)
    echo "   - Contains ${RUNBOOK_COUNT} runbook entries"
else
    echo "❌ runbook.json not found"
    exit 1
fi

echo ""
echo "Creating data directory symlinks for backwards compatibility..."

# Create data directory if it doesn't exist
mkdir -p "${PROJECT_ROOT}/data"

# Create symlinks from data/ to scripts/sample_logs/
ln -sf "${PROJECT_ROOT}/scripts/sample_logs/pipeline_failures.json" "${PROJECT_ROOT}/data/pipeline_failures.json" 2>/dev/null || true
ln -sf "${PROJECT_ROOT}/scripts/sample_logs/runbook.json" "${PROJECT_ROOT}/data/runbook.json" 2>/dev/null || true

if [ -L "${PROJECT_ROOT}/data/pipeline_failures.json" ]; then
    echo "✅ Created symlink: data/pipeline_failures.json -> scripts/sample_logs/pipeline_failures.json"
else
    # If symlink failed, try copying
    cp "${WORKING_DIR}/sample_logs/pipeline_failures.json" "${PROJECT_ROOT}/data/pipeline_failures.json" 2>/dev/null || true
    cp "${WORKING_DIR}/sample_logs/runbook.json" "${PROJECT_ROOT}/data/runbook.json" 2>/dev/null || true
    echo "✅ Copied files to data/ directory"
fi

echo ""
echo "=========================================="
echo "Data Generation Complete!"
echo "=========================================="
echo ""
echo "Generated files:"
echo "  - ${WORKING_DIR}/sample_logs/pipeline_failures.json (primary location)"
echo "  - ${WORKING_DIR}/sample_logs/runbook.json (primary location)"
echo "  - ${PROJECT_ROOT}/data/pipeline_failures.json (symlink)"
echo "  - ${PROJECT_ROOT}/data/runbook.json (symlink)"
echo ""
echo "Next steps:"
echo "  1. Run setup_vectorstore.sh to initialize database"
echo "  2. Run test_workflow.sh to test the system"