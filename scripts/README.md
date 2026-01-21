# Scripts Directory

This directory contains utility scripts for setting up, testing, and managing the Error Triage System.

## Directory Structure

```
scripts/
├── generate_data.sh       # Generate synthetic test data
├── setup_env.sh           # Complete environment setup
├── setup_vectorstore.sh   # Initialize PostgreSQL + pgvector
├── test_workflow.sh       # End-to-end workflow test
├── pipeline_logs.py       # Synthetic data generator
├── sample_logs/           # Primary location for synthetic data
│   ├── pipeline_failures.json
│   └── runbook.json
└── README.md              # This file
```

## Synthetic Data Location

**Primary Location**: `scripts/sample_logs/`

All synthetic data is generated in `scripts/sample_logs/` directory. This is the single source of truth for test data.

For backwards compatibility, the scripts create symlinks from `data/` directory to `scripts/sample_logs/`:
- `data/pipeline_failures.json` → `scripts/sample_logs/pipeline_failures.json`
- `data/runbook.json` → `scripts/sample_logs/runbook.json`

This ensures:
1. All data generation happens in one place (`scripts/sample_logs/`)
2. Code that expects `data/` directory still works
3. Easy to clean up: just delete `scripts/sample_logs/`

## Scripts Overview

### generate_data.sh

Generates synthetic pipeline failure logs and runbook entries for testing.

**Usage**:
```bash
./scripts/generate_data.sh
```

**What it does**:
1. Creates `scripts/sample_logs/` directory
2. Generates 100 synthetic pipeline failure logs
3. Generates runbook knowledge base entries
4. Creates symlinks in `data/` for backwards compatibility

**Output**:
- `scripts/sample_logs/pipeline_failures.json` - 100 synthetic error logs
- `scripts/sample_logs/runbook.json` - Runbook knowledge base
- `data/pipeline_failures.json` - Symlink to above
- `data/runbook.json` - Symlink to above

### setup_env.sh

Complete environment setup - runs all setup scripts in order.

**Usage**:
```bash
./scripts/setup_env.sh
```

**What it does**:
1. Creates Python virtual environment
2. Installs dependencies from requirements.txt
3. Runs generate_data.sh
4. Runs setup_vectorstore.sh

**Requirements**:
- Python 3.10+
- PostgreSQL 14+ with pgvector extension

### setup_vectorstore.sh

Initializes PostgreSQL database and indexes runbook documents.

**Usage**:
```bash
./scripts/setup_vectorstore.sh
```

**What it does**:
1. Checks PostgreSQL connection
2. Creates database and enables pgvector extension
3. Indexes runbook documents from `scripts/sample_logs/runbook.json`
4. Verifies vector store is ready

**Prerequisites**:
- PostgreSQL must be running
- Run `generate_data.sh` first to create runbook data

### test_workflow.sh

Runs end-to-end workflow test with synthetic data.

**Usage**:
```bash
./scripts/test_workflow.sh
```

**What it does**:
1. Checks if test data exists (runs generate_data.sh if needed)
2. Checks if vector store is setup (runs setup_vectorstore.sh if needed)
3. Runs workflow test with synthetic data
4. Displays results

### pipeline_logs.py

Python module for generating synthetic data.

**Usage**:

As a module (used by generate_data.sh):
```python
from pipeline_logs import generate_dataset, generate_runbook_db
generate_dataset(num_logs=100, output_path=Path("sample_logs/pipeline_failures.json"))
generate_runbook_db(output_path=Path("sample_logs/runbook.json"))
```

As a standalone script:
```bash
cd scripts
python pipeline_logs.py
```

**Output**: Creates `scripts/sample_logs/pipeline_failures.json` and `runbook.json`

## Typical Workflow

### First Time Setup

```bash
# 1. Run complete setup (recommended)
./scripts/setup_env.sh

# This will:
# - Create venv and install dependencies
# - Generate test data in scripts/sample_logs/
# - Setup PostgreSQL + pgvector
# - Index runbook documents
```

### Manual Step-by-Step Setup

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate test data
./scripts/generate_data.sh

# 4. Setup vector store
./scripts/setup_vectorstore.sh
```

### Running Tests

```bash
# Activate environment
source venv/bin/activate

# Quick test with synthetic data
./scripts/test_workflow.sh

# Or run directly
python src/main.py --test
```

### Regenerating Data

To regenerate synthetic data:

```bash
# Clean old data
rm -rf scripts/sample_logs/
rm -rf data/  # This removes symlinks

# Regenerate
./scripts/generate_data.sh
```

### Cleaning Up

```bash
# Remove synthetic data only
rm -rf scripts/sample_logs/ data/

# Remove everything (database, venv, etc.)
rm -rf venv/ scripts/sample_logs/ data/ output/ .vectorstore_setup
dropdb ml_platform  # If using local PostgreSQL
```

## Troubleshooting

### "Test data not found" Error

**Solution**: Run `./scripts/generate_data.sh`

The data must be in `scripts/sample_logs/` directory. The script will also create symlinks in `data/` for backwards compatibility.

### "Cannot connect to PostgreSQL" Error

**Solution**:
```bash
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql

# Docker
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres ankane/pgvector
```

### "Runbook not found" Error

**Solution**:
```bash
# Generate data first
./scripts/generate_data.sh

# Then setup vector store
./scripts/setup_vectorstore.sh
```

### Symlinks Not Working (Windows)

On Windows, symlinks may not work. The scripts will automatically fall back to copying files:
- `scripts/sample_logs/` contains the source files
- `data/` contains copies (not symlinks)

Both locations will have the same data.

## Environment Variables

Scripts respect environment variables from `.env` file:

```bash
# Database
DB_HOST=localhost
DB_PORT=5432
DB_NAME=ml_platform
DB_USER=postgres
DB_PASSWORD=postgres

# Models
GEMINI_MODEL=gemini-2.0-flash-exp
EMBEDDING_MODEL=text-embedding-004
```

## Data Format

### pipeline_failures.json

Array of pipeline failure events:
```json
[
  {
    "pipeline_id": "pipeline-1234",
    "pipeline_name": "customer-churn-training",
    "timestamp": "2025-01-20T10:30:00",
    "error_type": "ResourceExhausted",
    "error_message": "Container exceeded memory limit",
    "component": "model-training",
    "stack_trace": "...",
    "metadata": {
      "region": "us-central1",
      "duration_seconds": 1800,
      "retry_count": 2
    }
  }
]
```

### runbook.json

Array of runbook entries for RAG:
```json
[
  {
    "issue": "Container OOM (Out of Memory)",
    "symptoms": ["memory limit exceeded", "OOM killer"],
    "root_cause": "Component memory allocation insufficient",
    "solution": "Increase memory allocation...",
    "prevention": "Monitor memory usage with Cloud Monitoring"
  }
]
```

## Script Exit Codes

All scripts follow standard exit code conventions:
- `0` - Success
- `1` - Error (with descriptive message)

Use in CI/CD:
```bash
./scripts/setup_env.sh && ./scripts/test_workflow.sh || exit 1
```
