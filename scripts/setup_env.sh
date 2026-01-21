#!/bin/bash

# Complete environment setup
# Installs dependencies, sets up database, generates data

set -e

echo "=========================================="
echo "Pipeline Health Monitor - Setup"
echo "=========================================="

# Get project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Project root: ${PROJECT_ROOT}"
cd "${PROJECT_ROOT}"

# Check Python version
echo ""
echo "Checking Python version..."
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python ${PYTHON_VERSION}"

REQUIRED_VERSION="3.9"
if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "❌ Python 3.9+ required"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo ""
echo "Installing dependencies..."
pip install -r requirements.txt

# Create .env file from example
echo ""
echo "Setting up environment variables..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✅ Created .env from .env.example"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env with your GCP credentials:"
    echo "  - GCP_PROJECT_ID"
    echo "  - GOOGLE_APPLICATION_CREDENTIALS"
    echo "  - DB credentials if using remote PostgreSQL"
else
    echo "✅ .env already exists"
fi

# Check if PostgreSQL is available
echo ""
echo "Checking PostgreSQL..."

if command -v psql &> /dev/null; then
    echo "✅ PostgreSQL client found"

    # Check if server is running
    if pg_isready -q 2>/dev/null; then
        echo "✅ PostgreSQL server is running"
    else
        echo "⚠️  PostgreSQL server not running"
        echo ""
        echo "To start PostgreSQL:"
        echo "  macOS: brew services start postgresql"
        echo "  Linux: sudo systemctl start postgresql"
        echo "  Docker: docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector"
    fi
else
    echo "⚠️  PostgreSQL not found"
    echo ""
    echo "Install PostgreSQL with pgvector:"
    echo "  macOS: brew install postgresql pgvector"
    echo "  Docker: docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector"
fi

# Generate data
echo ""
echo "Generating synthetic data..."
bash scripts/generate_data.sh

# Setup vector store
echo ""
echo "Setting up vector store..."
bash scripts/setup_vectorstore.sh

echo ""
echo "=========================================="
echo "✅ Setup Complete!"
echo "=========================================="
echo ""
echo "To test the system:"
echo "  source venv/bin/activate"
echo "  python src/main.py --test"
echo ""
echo "Or use the test script:"
echo "  ./scripts/test_workflow.sh"