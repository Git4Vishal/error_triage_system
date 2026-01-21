# GCP Error Triage System - Quick Start Guide

Get up and running in **10 minutes** with this condensed setup guide for the universal GCP error triage system.

---

## ⚡ **Prerequisites Check**
```bash
# Python 3.10+
python3 --version  # Should show 3.10 or higher

# PostgreSQL 14+ (for RAG vector store)
psql --version     # Should show 14 or higher

# GCP CLI (optional but recommended)
gcloud --version
```

**Don't have these?** Jump to [Installation](#installation) below.

---

## 🚀 **5-Step Setup**

### **Step 1: Clone & Navigate**
```bash
git clone https://github.com/yourusername/gcp-error-triage-system.git
cd gcp-error-triage-system
```

### **Step 2: One-Command Setup**
```bash
./scripts/setup_env.sh
```

This script will:
- ✅ Create Python virtual environment
- ✅ Install all dependencies
- ✅ Generate synthetic test data
- ✅ Setup PostgreSQL + pgvector
- ✅ Index runbook documents

**Time**: ~3-5 minutes

### **Step 3: Configure Environment**
```bash
# Copy environment template
cp .env.example .env

# Edit with your GCP details
nano .env
```

Required variables:
```bash
GCP_PROJECT_ID=your-project-id
GCP_LOCATION=us-central1
GEMINI_MODEL=gemini-2.0-flash-exp
EMBEDDING_MODEL=text-embedding-004
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

For local testing, **you can use defaults** - synthetic data will work without real GCP credentials.

### **Step 4: Verify Setup**
```bash
# Activate environment
source venv/bin/activate

# Quick verification
python -c "
from src.graph.workflow import create_workflow
workflow = create_workflow()
print('✅ Setup verified!')
"
```

### **Step 5: Run First Test**
```bash
python src/main.py --test
```

**Expected Output**:
```
============================================================
Running Error Triage System - Test Mode
============================================================

Test Case: customer-churn-training
Error Type: MemoryError
Resource ID: pipeline_20250113_001

============================================================
Executing Workflow
============================================================

Analyzing logs for vertex_ai resource pipeline_20250113_001
✓ Error categorized: resource_exhaustion
✓ Root cause identified with 0.92 confidence

Searching runbook for similar issues...
✓ Found 3 similar issues in runbook
✓ Generated remediation plan

Executing auto-fix for resource_exhaustion
✓ Auto-fix applied: Increased memory to 8Gi and CPU to 2 cores

============================================================
Workflow Results
============================================================

✅ Analysis Complete
Service: vertex_ai
Resource: pipeline_20250113_001
Error Category: resource_exhaustion
Root Cause: Container OOM killed due to memory limit
Confidence: 92.0%

📚 Knowledge Retrieval
Similar Issues Found: 3
Top Match: Memory exhaustion in ML training jobs

🔧 Remediation
Auto-fixable: True
Auto-fix Applied: True
Fix Status: success
Fix Message: Increased resources for vertex_ai: memory=8Gi, cpu=2

📢 Notification
Notification Sent: False

⏱️  Performance
Total Processing Time: 45.23s

💾 Results saved to: output/workflow_result_20250113_123456.json
```

**🎉 Success!** You're ready to explore the system.

---

## 📊 **Test Different GCP Services**

### **Cloud Run Error**
```bash
python src/main.py \
  --resource-id my-api-service \
  --service cloud_run \
  --project my-project
```

### **Cloud Function Error**
```bash
python src/main.py \
  --resource-id my-data-processor \
  --service cloud_function \
  --project my-project
```

### **GKE Pod Error**
```bash
python src/main.py \
  --resource-id my-pod-abc123 \
  --service gke \
  --project my-project
```

### **Vertex AI Pipeline (Backwards Compatible)**
```bash
python src/main.py \
  --pipeline-id training-pipeline-123 \
  --pipeline-name ml-training
```

---

## 🚀 **Deploy to GCP**

### **Option 1: Terraform (Recommended)**

The infrastructure uses a modular Terraform structure following best practices. See the [Terraform README](../deploy/terraform/README.md) for detailed deployment instructions.

```bash
cd deploy/terraform

# Copy and configure variables
cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars  # Edit with your GCP project details

# Initialize Terraform
terraform init

# Review the deployment plan
terraform plan -var-file=terraform.tfvars

# Deploy infrastructure
terraform apply -var-file=terraform.tfvars
```

This creates:
- Cloud Logging Log Router and Sink
- Pub/Sub topics for error events (with dead letter queue)
- Cloud Function (Gen 2) for error triage workflow
- Cloud SQL (PostgreSQL + pgvector) for vector store
- BigQuery dataset and table for analytics
- Secret Manager for sensitive data
- Cloud Monitoring alerts
- Service accounts and IAM roles

### **Option 2: Manual Setup**

1. **Create Pub/Sub Topic**:
```bash
gcloud pubsub topics create error-triage-events
```

2. **Create Log Router Sink**:
```bash
gcloud logging sinks create error-triage-sink \
  pubsub.googleapis.com/projects/PROJECT_ID/topics/error-triage-events \
  --log-filter='severity >= ERROR AND (
    resource.type="cloud_run_revision" OR
    resource.type="cloud_function" OR
    resource.type="k8s_container"
  )'
```

3. **Deploy Cloud Function**:
```bash
cd deploy/cloud_function
gcloud functions deploy error-triage-processor \
  --gen2 \
  --runtime=python311 \
  --trigger-topic=error-triage-events \
  --entry-point=process_error_event \
  --memory=2GB \
  --timeout=540s
```

### **Customize Log Filters**

Edit the log filter to capture errors from specific services:

```bash
# Only Cloud Run and Cloud Functions
severity >= ERROR AND (
  resource.type = "cloud_run_revision"
  OR resource.type = "cloud_function"
)

# Specific service only
severity >= ERROR
AND resource.type = "cloud_run_revision"
AND resource.labels.service_name = "my-important-api"

# All supported services
severity >= ERROR AND (
  resource.type = "cloud_run_revision"
  OR resource.type = "cloud_function"
  OR resource.type = "k8s_container"
  OR resource.type = "gce_instance"
  OR resource.type = "aiplatform.googleapis.com/PipelineJob"
)
```

---

## 🔧 **Testing the Deployment**

### **Trigger Test Error**

Deploy a Cloud Run service that will fail:
```bash
# Deploy with intentionally low memory
gcloud run deploy error-test \
  --image=gcr.io/cloudrun/hello \
  --memory=50Mi \
  --region=us-central1

# Trigger the error
curl https://error-test-xxxx-uc.a.run.app
```

### **Check Results**

1. **Cloud Function Logs**:
```bash
gcloud functions logs read error-triage-processor --limit=50
```

2. **BigQuery Results**:
```sql
SELECT
  resource_id,
  service_name,
  error_category,
  auto_fix_applied,
  processing_time_seconds
FROM `project.error_triage_monitoring.error_events`
ORDER BY error_timestamp DESC
LIMIT 10
```

3. **Slack Notifications** (if configured):
Check your Slack channel for error alerts.

---

## 📖 **Understanding the Output**

### **Workflow Result Structure**
```json
{
  "resource_id": "my-api-service",
  "service_name": "cloud_run",
  "resource_type": "cloud_run_revision",
  "error_timestamp": "2025-01-13T10:30:45Z",
  "project_id": "my-project",
  "error_category": "resource_exhaustion",
  "error_type": "MemoryError",
  "root_cause": {
    "category": "resource_exhaustion",
    "details": "Container exceeded memory limit (512MB)",
    "confidence": 0.95,
    "technical_details": "OOM killer terminated process",
    "service_context": "Cloud Run service under load"
  },
  "similar_issues": [
    {
      "issue": "Memory exhaustion in containerized apps",
      "solution": "Increase memory allocation",
      "similarity_score": 0.89
    }
  ],
  "is_auto_fixable": true,
  "auto_fix_applied": true,
  "fix_result": {
    "status": "success",
    "message": "Increased resources for cloud_run: memory=1Gi, cpu=2",
    "action_taken": "increase_resources",
    "new_config": {
      "memory": "1Gi",
      "cpu": "2"
    }
  },
  "notification": null,
  "total_processing_time_seconds": 42.15
}
```

### **Key Fields Explained**

- **service_name**: GCP service (cloud_run, cloud_function, gke, vertex_ai, etc.)
- **resource_id**: Unique identifier (service name, pod name, job ID, etc.)
- **error_category**: One of 7 types (resource_exhaustion, dependency_error, data_error, timeout, permission_error, configuration_error, network_error)
- **confidence**: 0-1 score for root cause accuracy (≥0.7 required for auto-fix)
- **is_auto_fixable**: Can system fix automatically?
- **auto_fix_applied**: Was fix actually applied?
- **notification**: Slack payload if manual intervention needed

---

## 🎯 **Error Categories & Auto-Remediation**

| Category | Description | Auto-Fix | Typical Action |
|----------|-------------|----------|----------------|
| `resource_exhaustion` | OOM, disk full, quota exceeded | ✅ Yes | Increase memory/CPU allocation |
| `timeout` | Operation timeout | ✅ Yes | Extend timeout settings |
| `dependency_error` | Missing packages, import errors | ✅ Yes | Update requirements.txt |
| `network_error` | Transient network issues | ✅ Yes | Restart service |
| `permission_error` | IAM/permission issues | ❌ No | Manual IAM changes required |
| `data_error` | Data quality, schema issues | ❌ No | Manual data review required |
| `configuration_error` | Invalid configuration | ❌ No | Manual config review required |

---

## 🛠️ **Installation (If Missing Prerequisites)**

### **macOS**
```bash
# Install Homebrew (if needed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install prerequisites
brew install python@3.10 postgresql pgvector

# Start PostgreSQL
brew services start postgresql
```

### **Ubuntu/Debian**
```bash
# Add PostgreSQL repository
sudo sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list'
wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | sudo apt-key add -

# Update and install
sudo apt update
sudo apt install -y python3.10 python3.10-venv postgresql-14 postgresql-14-pgvector

# Start PostgreSQL
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### **Docker (Alternative)**
```bash
# PostgreSQL with pgvector
docker run -d \
  --name pgvector \
  -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=error_triage \
  ankane/pgvector:latest

# Verify running
docker ps | grep pgvector
```

---

## 🔧 **Common Commands**

```bash
# Setup
./scripts/setup_env.sh              # Full setup
./scripts/generate_data.sh          # Generate test data only
./scripts/setup_vectorstore.sh      # Setup database only

# Testing
python src/main.py --test           # Quick test
pytest tests/ -v                    # Unit tests

# Service-specific testing
python src/main.py --resource-id test-service --service cloud_run
python src/main.py --resource-id test-fn --service cloud_function
python src/main.py --resource-id test-pod --service gke

# Development
source venv/bin/activate            # Activate environment
deactivate                          # Deactivate environment

# Deployment
cd deploy/terraform
terraform init
terraform plan
terraform apply

# Monitoring
gcloud functions logs read error-triage-processor --limit=50
gcloud pubsub topics list
gcloud logging sinks list
```

---

## 📊 **Analytics Queries**

### **Error Rate by Service**
```sql
SELECT
  service_name,
  error_category,
  COUNT(*) as error_count,
  SUM(CAST(auto_fix_applied AS INT64)) as auto_fixed,
  ROUND(AVG(processing_time_seconds), 2) as avg_time
FROM `project.error_triage_monitoring.error_events`
WHERE error_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
GROUP BY service_name, error_category
ORDER BY error_count DESC
```

### **Auto-Fix Success Rate**
```sql
SELECT
  service_name,
  COUNT(*) as total_errors,
  SUM(CAST(is_auto_fixable AS INT64)) as auto_fixable_count,
  SUM(CAST(auto_fix_applied AS INT64)) as auto_fixed_count,
  ROUND(100.0 * SUM(CAST(auto_fix_applied AS INT64)) / COUNT(*), 2) as success_rate
FROM `project.error_triage_monitoring.error_events`
WHERE error_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
GROUP BY service_name
```

### **Processing Time Trends**
```sql
SELECT
  DATE(error_timestamp) as date,
  service_name,
  ROUND(AVG(processing_time_seconds), 2) as avg_processing_time,
  ROUND(MAX(processing_time_seconds), 2) as max_processing_time
FROM `project.error_triage_monitoring.error_events`
WHERE error_timestamp >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY)
GROUP BY date, service_name
ORDER BY date DESC
```

---

## 🎓 **Learning Path**

### **Beginner** (30 minutes)
1. ✅ Run quick start setup
2. 🧪 Run `python src/main.py --test`
3. 📖 Read output JSON
4. 📊 Review architecture in [architecture.md](./architecture.md)

### **Intermediate** (2 hours)
1. 🚀 Deploy to GCP with Terraform
2. 🔧 Customize log filters for your services
3. 📊 Query BigQuery for analytics
4. 🧪 Run `pytest tests/ -v`

### **Advanced** (4 hours)
1. 🎯 Add support for new GCP service
2. 🔬 Extend error categories
3. 🤖 Customize auto-fix logic
4. 📈 Build Looker Studio dashboard

---

## 🆘 **Quick Fixes**

### **PostgreSQL Not Running**
```bash
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql

# Check status
pg_isready
```

### **Cloud Function Deployment Error**
```bash
# Check IAM permissions
gcloud projects get-iam-policy PROJECT_ID

# Grant Cloud Functions Admin role
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="user:YOUR_EMAIL" \
  --role="roles/cloudfunctions.admin"
```

### **Log Router Not Triggering**
```bash
# Check sink status
gcloud logging sinks describe error-triage-sink

# Test log filter
gcloud logging read 'severity >= ERROR' --limit=10

# Verify Pub/Sub topic permissions
gcloud pubsub topics get-iam-policy error-triage-events
```

### **Reset Everything**
```bash
# Clean output
rm -rf output/*

# Reset database
dropdb error_triage
createdb error_triage

# Regenerate data
./scripts/generate_data.sh

# Re-setup vector store
./scripts/setup_vectorstore.sh
```

---

## ✅ **Verification Checklist**

Before moving to production:

- [ ] All tests pass: `pytest tests/ -v`
- [ ] Vector store working: Check RAG retrieval
- [ ] Workflow completes: `python src/main.py --test`
- [ ] Cloud Function deployed and accessible
- [ ] Log Router sink created and active
- [ ] BigQuery table created and writable
- [ ] Slack notifications working (if configured)
- [ ] Test with real GCP service error

**All checked?** 🎉 You're ready for production!

---

## 📚 **Additional Resources**

- **[Full README](../README.md)** - Complete documentation
- **[Architecture Guide](./architecture.md)** - System design deep dive
- **[Troubleshooting Guide](./troubleshooting.md)** - Common issues
- **[Terraform Documentation](../deploy/terraform/README.md)** - Infrastructure deployment guide
- **[Terraform Variables](../deploy/terraform/terraform.tfvars.example)** - Example configuration

---

<div align="center">

**Questions?** Open an issue or check the [Troubleshooting Guide](./troubleshooting.md)

[⬆ Back to Top](#gcp-error-triage-system---quick-start-guide)

</div>
