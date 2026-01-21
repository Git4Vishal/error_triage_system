# Pipeline Health Monitor - Troubleshooting Guide

Comprehensive solutions for common issues and errors.

---

## 📋 **Table of Contents**

1. [Setup Issues](#setup-issues)
2. [Database Problems](#database-problems)
3. [GCP Authentication](#gcp-authentication)
4. [Workflow Errors](#workflow-errors)
5. [Performance Issues](#performance-issues)
6. [Deployment Problems](#deployment-problems)
7. [Testing Failures](#testing-failures)
8. [Advanced Debugging](#advanced-debugging)

---

## 🔧 **Setup Issues**

### **Issue: `python: command not found`**

**Symptoms**:
```bash
$ python --version
python: command not found
```

**Solution**:
```bash
# Try python3
python3 --version

# If that works, create alias
echo "alias python=python3" >> ~/.bashrc  # Linux
echo "alias python=python3" >> ~/.zshrc   # macOS
source ~/.bashrc  # or ~/.zshrc

# Or install Python 3.10+
# macOS
brew install python@3.10

# Ubuntu
sudo apt install python3.10 python3.10-venv
```

---

### **Issue: `pip install` fails with permission error**

**Symptoms**:
```bash
ERROR: Could not install packages due to an EnvironmentError: 
[Errno 13] Permission denied
```

**Solution**:
```bash
# NEVER use sudo with pip!
# Instead, use virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# If still fails, upgrade pip first
pip install --upgrade pip
```

---

### **Issue: `ModuleNotFoundError: No module named 'langgraph'`**

**Symptoms**:
```python
ModuleNotFoundError: No module named 'langgraph'
```

**Solution**:
```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Verify activation (should show venv path)
which python

# Reinstall dependencies
pip install -r requirements.txt

# Verify installation
pip list | grep langgraph
```

---

### **Issue: Setup script fails midway**

**Symptoms**:
```bash
./scripts/setup_env.sh
❌ PostgreSQL connection failed
```

**Solution**:
```bash
# Run step-by-step manually
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Check which step failed
./scripts/generate_data.sh     # If this fails, check disk space
./scripts/setup_vectorstore.sh # If this fails, check PostgreSQL
```

---

## 💾 **Database Problems**

### **Issue: `psql: command not found`**

**Symptoms**:
```bash
$ psql --version
psql: command not found
```

**Solution**:
```bash
# macOS
brew install postgresql
brew services start postgresql

# Ubuntu/Debian
sudo apt update
sudo apt install postgresql-14

# Verify installation
psql --version
pg_isready
```

---

### **Issue: `FATAL: database "ml_platform" does not exist`**

**Symptoms**:
```
psycopg2.OperationalError: FATAL: database "ml_platform" does not exist
```

**Solution**:
```bash
# Connect as postgres user
psql -U postgres

# Create database
CREATE DATABASE ml_platform;

# Grant permissions
GRANT ALL PRIVILEGES ON DATABASE ml_platform TO your_user;

# Exit
\q

# Verify
psql -U postgres -l | grep ml_platform
```

---

### **Issue: `ERROR: extension "vector" does not exist`**

**Symptoms**:
```sql
ERROR: extension "vector" does not exist
```

**Solution**:

**Option 1: Install pgvector**
```bash
# macOS
brew install pgvector

# Ubuntu (from source)
cd /tmp
git clone https://github.com/pgvector/pgvector.git
cd pgvector
make
sudo make install

# Restart PostgreSQL
brew services restart postgresql  # macOS
sudo systemctl restart postgresql # Linux
```

**Option 2: Use Docker**
```bash
# Stop existing PostgreSQL
brew services stop postgresql  # macOS
sudo systemctl stop postgresql # Linux

# Run pgvector container
docker run -d \
  --name pgvector \
  -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=ml_platform \
  -v pgvector_data:/var/lib/postgresql/data \
  ankane/pgvector:latest

# Update .env
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres
```

**Option 3: Create extension manually**
```bash
# Connect to database
psql -U postgres -d ml_platform

# Create extension
CREATE EXTENSION vector;

# Verify
\dx vector
```

---

### **Issue: `connection refused` to PostgreSQL**

**Symptoms**:
```
psycopg2.OperationalError: could not connect to server: 
Connection refused
```

**Diagnosis**:
```bash
# Check if PostgreSQL is running
pg_isready

# Check which port it's on
sudo lsof -i :5432
# or
sudo netstat -tulpn | grep 5432
```

**Solution**:

**If not running**:
```bash
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql
sudo systemctl enable postgresql  # Auto-start on boot

# Verify
pg_isready
```

**If running on different port**:
```bash
# Find PostgreSQL port
sudo -u postgres psql -c "SHOW port;"

# Update .env
DB_PORT=5433  # or whatever port it shows
```

**If using Docker**:
```bash
# Check container
docker ps | grep pgvector

# If not running, start it
docker start pgvector

# View logs
docker logs pgvector
```

---

### **Issue: `too many connections` error**

**Symptoms**:
```
psycopg2.OperationalError: FATAL: sorry, too many clients already
```

**Solution**:
```bash
# Connect as postgres
psql -U postgres

# Check current connections
SELECT count(*) FROM pg_stat_activity;

# Check max connections
SHOW max_connections;

# Increase max connections
ALTER SYSTEM SET max_connections = 200;

# Restart PostgreSQL
brew services restart postgresql  # macOS
sudo systemctl restart postgresql # Linux

# Or kill idle connections
SELECT pg_terminate_backend(pid) 
FROM pg_stat_activity 
WHERE state = 'idle' 
  AND state_change < current_timestamp - INTERVAL '5 minutes';
```

---

## 🔐 **GCP Authentication**

### **Issue: `Could not automatically determine credentials`**

**Symptoms**:
```
google.auth.exceptions.DefaultCredentialsError: 
Could not automatically determine credentials
```

**Solution**:

**Option 1: Service Account Key (Recommended for local dev)**
```bash
# Download service account key from GCP Console
# https://console.cloud.google.com/iam-admin/serviceaccounts

# Set environment variable
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/key.json"

# Or add to .env
echo "GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json" >> .env

# Verify
gcloud auth application-default print-access-token
```

**Option 2: Application Default Credentials**
```bash
# Login with gcloud
gcloud auth application-default login

# Set project
gcloud config set project your-project-id

# Verify
gcloud auth list
```

**Option 3: Skip GCP for testing**
```bash
# Use synthetic data mode (no GCP needed)
python src/main.py --test

# This uses local data from data/pipeline_failures.json
```

---

### **Issue: `Permission denied` for Vertex AI**

**Symptoms**:
```
google.api_core.exceptions.PermissionDenied: 
403 The caller does not have permission
```

**Solution**:
```bash
# Check current account
gcloud auth list

# Grant necessary roles to service account
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:YOUR_SA@YOUR_PROJECT.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"

# Or use your user account for testing
gcloud auth application-default login

# Verify permissions
gcloud projects get-iam-policy YOUR_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:YOUR_SA@*"
```

---

### **Issue: Quota exceeded errors**

**Symptoms**:
```
google.api_core.exceptions.ResourceExhausted: 
429 Quota exceeded for quota metric 'aiplatform.googleapis.com/...'
```

**Solution**:
```bash
# Check current quota usage
gcloud alpha monitoring read-time-series \
  --project=YOUR_PROJECT_ID \
  --filter='metric.type="serviceruntime.googleapis.com/quota/rate/net_usage"'

# Request quota increase
# Go to: https://console.cloud.google.com/iam-admin/quotas
# Filter for "Vertex AI API"
# Select quota and click "EDIT QUOTAS"

# Temporary workaround: Add delays
# In src/agents/log_analyzer.py, add:
import time
time.sleep(2)  # Add 2 second delay between API calls
```

---

## 🔄 **Workflow Errors**

### **Issue: Workflow times out**

**Symptoms**:
```
TimeoutError: Workflow exceeded 60 second timeout
```

**Solution**:

**Increase timeout**:
```python
# In src/main.py
import asyncio

# Increase timeout
result = await asyncio.wait_for(
    workflow.ainvoke(state),
    timeout=300  # 5 minutes instead of 60s
)
```

**Optimize workflow**:
```python
# Check which agent is slow
from datetime import datetime

start = datetime.now()
result = workflow.invoke(state)
end = datetime.now()
print(f"Total time: {(end - start).total_seconds()}s")

# Profile each step
# Add timing to each agent
```

---

### **Issue: `KeyError` in workflow state**

**Symptoms**:
```python
KeyError: 'error_logs'
```

**Solution**:
```python
# Check state initialization
from graph.state import create_initial_state

state = create_initial_state(
    pipeline_id="test-123",
    pipeline_name="test-pipeline",
    failure_timestamp="2025-01-13T10:00:00Z"
)

# Verify all required fields
required_fields = [
    'pipeline_id',
    'pipeline_name', 
    'failure_timestamp'
]

for field in required_fields:
    assert field in state, f"Missing required field: {field}"
```

---

### **Issue: Vector search returns no results**

**Symptoms**:
```
WARNING: No similar issues found in runbook
similar_issues: []
```

**Diagnosis**:
```bash
# Check if runbook is indexed
psql -U postgres -d ml_platform

# Check collection exists
SELECT collection_id, name 
FROM langchain_pg_collection 
WHERE name = 'pipeline_runbooks';

# Check embeddings count
SELECT COUNT(*) 
FROM langchain_pg_embedding 
WHERE collection_id = (
    SELECT collection_id 
    FROM langchain_pg_collection 
    WHERE name = 'pipeline_runbooks'
);
```

**Solution**:
```bash
# Re-index runbook
cd project_1_pipeline_health

python -c "
import sys
sys.path.insert(0, 'src')
from vectorstore.runbook_indexer import index_runbook
index_runbook('data/runbook.json')
"

# Verify indexing
python -c "
import sys
sys.path.insert(0, 'src')
from vectorstore.runbook_indexer import RunbookIndexer
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import PGVector
from vectorstore.setup_pgvector import get_connection_string

embeddings = GoogleGenerativeAIEmbeddings(model='text-embedding-004')
vectorstore = PGVector(
    connection_string=get_connection_string(),
    embedding_function=embeddings,
    collection_name='pipeline_runbooks'
)

results = vectorstore.similarity_search('memory exceeded', k=3)
print(f'Found {len(results)} results')
for r in results:
    print(f'- {r.page_content[:100]}...')
"
```

---

### **Issue: Auto-fix not applied**

**Symptoms**:
```json
{
  "is_auto_fixable": true,
  "auto_fix_applied": false,
  "fix_result": null
}
```

**Diagnosis**:
```python
# Check confidence score
print(f"Confidence: {result['root_cause']['confidence']}")

# Must be > 0.7 for auto-fix
if result['root_cause']['confidence'] < 0.7:
    print("Confidence too low for auto-fix")
```

**Solution**:

**Lower confidence threshold** (for testing):
```python
# In src/graph/conditional_edges.py
def should_auto_remediate(state):
    confidence = state['root_cause'].get('confidence', 0)
    
    # Lower threshold temporarily
    if confidence > 0.5:  # Was 0.7
        return "remediate"
    return "notify"
```

**Improve log analysis** (for production):
```python
# Add more context to logs
# In src/tools/log_fetcher.py
def fetch_pipeline_logs(pipeline_id, timestamp):
    # Increase log window
    time_range = 7200  # 2 hours instead of 1 hour
    
    # Get more log entries
    max_results = 100  # Instead of 50
```

---

## ⚡ **Performance Issues**

### **Issue: Slow vector search (>5 seconds)**

**Diagnosis**:
```bash
psql -U postgres -d ml_platform

# Check table size
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE tablename LIKE '%embedding%';

# Check if index exists
\d langchain_pg_embedding
```

**Solution**:

**Create vector index**:
```sql
-- Connect to database
psql -U postgres -d ml_platform

-- Create HNSW index for fast vector search
CREATE INDEX IF NOT EXISTS langchain_pg_embedding_embedding_idx 
ON langchain_pg_embedding 
USING hnsw (embedding vector_cosine_ops);

-- Or IVFFlat index (alternative)
CREATE INDEX IF NOT EXISTS langchain_pg_embedding_embedding_idx 
ON langchain_pg_embedding 
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);

-- Analyze table
ANALYZE langchain_pg_embedding;
```

**Optimize query**:
```python
# In src/agents/knowledge_retriever.py
def search_runbook(self, query, k=3):
    # Add filter to narrow search
    results = self.vectorstore.similarity_search(
        query,
        k=k,
        filter={"category": state['error_category']}  # Filter by category
    )
```

---

### **Issue: High memory usage**

**Symptoms**:
```bash
$ ps aux | grep python
python  12345  85.2  5.2  # High memory %
```

**Solution**:

**Reduce batch size**:
```python
# In src/tools/log_fetcher.py
def fetch_pipeline_logs(...):
    max_results = 20  # Reduce from 50
```

**Stream results**:
```python
# Instead of loading all at once
results = vectorstore.similarity_search(query, k=100)  # ❌

# Stream in batches
for i in range(0, 100, 10):
    batch = vectorstore.similarity_search(query, k=10, offset=i)
    process_batch(batch)  # ✅
```

**Use Docker with memory limits**:
```bash
docker run --rm \
  --memory="2g" \
  --memory-swap="2g" \
  pipeline-health-monitor:latest
```

---

## 🚀 **Deployment Problems**

### **Issue: Cloud Function deployment fails**

**Symptoms**:
```
ERROR: (gcloud.functions.deploy) OperationError: 
code=3, message=Build failed
```

**Solution**:

**Check build logs**:
```bash
# View detailed logs
gcloud functions describe pipeline-health-monitor-dev \
  --gen2 \
  --region=us-central1 \
  --format="value(buildConfig.buildLogsLink)"

# Or check Cloud Build
gcloud builds list --limit=5
```

**Common fixes**:
```bash
# Fix 1: requirements.txt missing package
cat deploy/cloud_function/requirements.txt
# Add missing packages

# Fix 2: Timeout during build
gcloud functions deploy ... --timeout=540s

# Fix 3: Memory limit during build
gcloud functions deploy ... --memory=2Gi

# Fix 4: Missing files in package
cd deploy/cloud_function
ls -la
# Ensure src/ directory is present
```

---

### **Issue: Terraform apply fails**

**Symptoms**:
```
Error: Error creating Function: googleapi: Error 403
```

**Solution**:

**Enable APIs**:
```bash
# Enable required APIs
gcloud services enable cloudfunctions.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com

# Verify
gcloud services list --enabled
```

**Check permissions**:
```bash
# Check your account
gcloud auth list

# Check roles
gcloud projects get-iam-policy YOUR_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:user:YOUR_EMAIL"

# Need: roles/editor or equivalent
```

**Clean state and retry**:
```bash
cd deploy/terraform

# Remove lock
rm -rf .terraform.lock.hcl

# Re-initialize
terraform init

# Re-plan
terraform plan -var="environment=dev"
```

---

### **Issue: Cloud SQL connection fails from function**

**Symptoms**:
```
google.api_core.exceptions.PermissionDenied: 
Cloud SQL Admin API has not been enabled
```

**Solution**:

**Enable Cloud SQL Admin API**:
```bash
gcloud services enable sqladmin.googleapis.com
```

**Grant permissions**:
```bash
# Grant Cloud SQL Client role to function service account
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:pipeline-health-monitor@YOUR_PROJECT.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"
```

**Use connection string correctly**:
```python
# In Cloud Function, use Unix socket
# .env
DB_HOST=/cloudsql/YOUR_PROJECT:REGION:INSTANCE_NAME
DB_PORT=5432

# Not:
# DB_HOST=35.x.x.x (IP won't work without VPC)
```

---

## 🧪 **Testing Failures**

### **Issue: pytest fails with import errors**

**Symptoms**:
```
E   ModuleNotFoundError: No module named 'src'
```

**Solution**:
```bash
# Ensure you're in project root
cd project_1_pipeline_health

# Set PYTHONPATH
export PYTHONPATH=$(pwd)

# Or use pytest with coverage which sets path automatically
pytest tests/ --cov=src

# Or add to pytest.ini
cat > pytest.ini << EOF
[pytest]
pythonpath = .
testpaths = tests
EOF
```

---

### **Issue: Tests pass locally but fail in CI**

**Diagnosis**:
```yaml
# Check .github/workflows/ci.yml
# Look for environment differences
```

**Solution**:

**Match CI environment locally**:
```bash
# Use same Python version as CI
pyenv install 3.10.13
pyenv local 3.10.13

# Use same PostgreSQL version as CI
docker run -d -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres \
  postgres:14-alpine

# Install exact dependencies
pip install -r requirements.txt --no-cache-dir
```

**Check CI logs**:
```bash
# GitHub Actions
# Go to Actions tab → Failed run → View logs

# Look for:
# - Missing environment variables
# - Different package versions
# - Database connection issues
```

---

## 🔍 **Advanced Debugging**

### **Enable Debug Logging**
```python
# In src/main.py
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Or use environment variable
import os
if os.getenv('DEBUG'):
    logging.basicConfig(level=logging.DEBUG)
```

---

### **Trace Workflow Execution**
```python
# In src/graph/workflow.py
from langgraph.checkpoint.memory import MemorySaver

# Add checkpointer
checkpointer = MemorySaver()
workflow = create_workflow().compile(checkpointer=checkpointer)

# Run with tracking
config = {"configurable": {"thread_id": "debug-123"}}
result = workflow.invoke(state, config=config)

# View checkpoint
for checkpoint in checkpointer.list(config):
    print(checkpoint)
```

---

### **Profile Performance**
```python
import cProfile
import pstats

# Profile workflow
profiler = cProfile.Profile()
profiler.enable()

result = workflow.invoke(state)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumtime')
stats.print_stats(20)  # Top 20 slowest functions
```

---

### **Inspect Vector Store**
```sql
-- Connect to database
psql -U postgres -d ml_platform

-- View collections
SELECT * FROM langchain_pg_collection;

-- View embeddings (first 5)
SELECT 
    id,
    collection_id,
    LEFT(document, 100) as document_preview,
    cmetadata
FROM langchain_pg_embedding
LIMIT 5;

-- Check embedding dimensions
SELECT 
    collection_id,
    COUNT(*) as count,
    AVG(array_length(embedding, 1)) as avg_dimensions
FROM langchain_pg_embedding
GROUP BY collection_id;

-- Find duplicates
SELECT 
    document,
    COUNT(*) as count
FROM langchain_pg_embedding
GROUP BY document
HAVING COUNT(*) > 1;
```

---

### **Network Debugging**
```bash
# Test GCP connectivity
curl -H "Metadata-Flavor: Google" \
  http://metadata.google.internal/computeMetadata/v1/instance/

# Test Vertex AI endpoint
gcloud ai endpoints list --region=us-central1

# Test database connectivity
nc -zv localhost 5432

# Test with telnet
telnet localhost 5432
```

---

## 📞 **Getting More Help**

### **Collect Debug Information**
```bash
# Run this script to collect debug info
cat > debug_info.sh << 'EOF'
#!/bin/bash
echo "=== System Info ==="
uname -a
python3 --version
psql --version

echo -e "\n=== Python Packages ==="
pip list | grep -E "langgraph|langchain|pgvector"

echo -e "\n=== Database Status ==="
pg_isready
psql -U postgres -l

echo -e "\n=== Environment Variables ==="
env | grep -E "DB_|GCP_|PYTHONPATH"

echo -e "\n=== Recent Logs ==="
tail -n 20 output/workflow.log 2>/dev/null || echo "No logs found"

echo -e "\n=== Disk Space ==="
df -h

echo -e "\n=== Memory ==="
free -h 2>/dev/null || vm_stat
EOF

chmod +x debug_info.sh
./debug_info.sh > debug_output.txt
```

### **Report an Issue**

When reporting issues, include:
1. Output of `debug_info.sh`
2. Full error traceback
3. Steps to reproduce
4. Expected vs actual behavior
5. Environment (macOS/Linux/Docker)

---

<div align="center">

**Still stuck?** Open an issue on [GitHub](https://github.com/yourusername/ml-platform-agents/issues)

[⬆ Back to Top](#pipeline-health-monitor---troubleshooting-guide)

</div>