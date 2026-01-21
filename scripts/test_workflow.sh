#!/bin/bash

# Test the complete workflow end-to-end
# Runs workflow with synthetic data and displays results

set -e

echo "=========================================="
echo "Testing Pipeline Health Monitor"
echo "=========================================="

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Project root: ${PROJECT_ROOT}"

# Check prerequisites
echo ""
echo "Checking prerequisites..."

# Check if data exists in scripts/sample_logs
if [ ! -f "${PROJECT_ROOT}/scripts/sample_logs/pipeline_failures.json" ]; then
    echo "❌ Test data not found at scripts/sample_logs/"
    echo "Running generate_data.sh..."
    bash "${PROJECT_ROOT}/scripts/generate_data.sh"
fi

# Check if vector store is setup
if [ ! -f "${PROJECT_ROOT}/.vectorstore_setup" ]; then
    echo "❌ Vector store not setup"
    echo "Running setup_vectorstore.sh..."
    bash "${PROJECT_ROOT}/scripts/setup_vectorstore.sh"
    touch "${PROJECT_ROOT}/.vectorstore_setup"
fi

# Load environment
if [ -f "${PROJECT_ROOT}/.env" ]; then
    set -a
    source "${PROJECT_ROOT}/.env"
    set +a
fi

# Activate virtual environment
if [ -d "${PROJECT_ROOT}/venv" ]; then
    source "${PROJECT_ROOT}/venv/bin/activate"
fi

# Run workflow test
echo ""
echo "=========================================="
echo "Executing Workflow Test"
echo "=========================================="
echo ""

cd "${PROJECT_ROOT}"
python src/main.py --test

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "✅ Workflow Test Passed!"
    echo "=========================================="
    echo ""
    echo "Output saved to: output/workflow_result_*.json"
else
    echo ""
    echo "=========================================="
    echo "❌ Workflow Test Failed"
    echo "=========================================="
    exit 1
fi