#!/bin/bash

# Setup PostgreSQL + pgvector for runbook storage
# This script initializes the database and indexes runbook documents

set -e

echo "=========================================="
echo "Setting Up Vector Store"
echo "=========================================="

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Project root: ${PROJECT_ROOT}"

# Load environment variables
if [ -f "${PROJECT_ROOT}/.env" ]; then
    echo "Loading environment from .env file..."
    set -a
    source "${PROJECT_ROOT}/.env"
    set +a
else
    echo "⚠️  Warning: .env file not found"
    echo "Using default values from .env.example"
fi

# Default values if not set in .env
DB_HOST=${DB_HOST:-localhost}
DB_PORT=${DB_PORT:-5432}
DB_NAME=${DB_NAME:-ml_platform}
DB_USER=${DB_USER:-postgres}
DB_PASSWORD=${DB_PASSWORD:-postgres}

echo ""
echo "Database Configuration:"
echo "  Host: ${DB_HOST}"
echo "  Port: ${DB_PORT}"
echo "  Database: ${DB_NAME}"
echo "  User: ${DB_USER}"

# Check if PostgreSQL is running
echo ""
echo "Checking PostgreSQL connection..."

if command -v psql &> /dev/null; then
    # Try to connect
    if PGPASSWORD="${DB_PASSWORD}" psql -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d postgres -c '\q' 2>/dev/null; then
        echo "✅ PostgreSQL is running and accessible"
    else
        echo "❌ Cannot connect to PostgreSQL"
        echo ""
        echo "Please ensure PostgreSQL is running:"
        echo "  - macOS: brew services start postgresql"
        echo "  - Linux: sudo systemctl start postgresql"
        echo "  - Docker: docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector"
        exit 1
    fi
else
    echo "⚠️  psql command not found, skipping connection check"
    echo "Assuming PostgreSQL is running..."
fi

# Activate virtual environment
if [ -d "${PROJECT_ROOT}/venv" ]; then
    echo ""
    echo "Activating virtual environment..."
    source "${PROJECT_ROOT}/venv/bin/activate"
fi

# Run database setup
echo ""
echo "Running database setup..."

cd "${PROJECT_ROOT}"
python3 << 'EOF'
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path.cwd() / "src"))

from vectorstore.setup_pgvector import setup_vectorstore

if setup_vectorstore():
    print("✅ Database setup complete!")
else:
    print("❌ Database setup failed")
    sys.exit(1)
EOF

if [ $? -ne 0 ]; then
    echo "❌ Database setup failed"
    exit 1
fi

# Index runbook documents
echo ""
echo "Indexing runbook documents..."

# Check if runbook data exists
if [ ! -f "${PROJECT_ROOT}/scripts/sample_logs/runbook.json" ]; then
    echo "⚠️  Runbook data not found"
    echo "Running generate_data.sh first..."
    bash "${PROJECT_ROOT}/scripts/generate_data.sh"
fi

python3 << 'EOF'
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path.cwd() / "src"))

from vectorstore.runbook_indexer import index_runbook

# Use scripts/sample_logs/runbook.json
runbook_path = Path("scripts/sample_logs/runbook.json")

if not runbook_path.exists():
    print(f"❌ Runbook not found at: {runbook_path.absolute()}")
    print("Please run generate_data.sh first")
    sys.exit(1)

print(f"Indexing runbook from: {runbook_path.absolute()}")
if index_runbook(str(runbook_path)):
    print("✅ Runbook indexing complete!")
else:
    print("❌ Runbook indexing failed")
    sys.exit(1)
EOF

if [ $? -ne 0 ]; then
    echo "❌ Runbook indexing failed"
    exit 1
fi

echo ""
echo "=========================================="
echo "Vector Store Setup Complete!"
echo "=========================================="
echo ""
echo "Database is ready to use."
echo ""
echo "Next steps:"
echo "  1. Run test_workflow.sh to test the system"
echo "  2. Or run: python src/main.py --test"