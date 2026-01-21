# Error Triage System - Terraform Infrastructure

This directory contains Terraform configuration for deploying the Error Triage System to Google Cloud Platform.

## Architecture

The infrastructure includes:

- **Cloud Function (Gen 2)**: Processes error events and performs triage
- **Pub/Sub**: Message queue for error events from Log Router
- **Cloud SQL (PostgreSQL)**: Vector store with pgvector for semantic search
- **BigQuery**: Analytics storage for error events and workflow results
- **Secret Manager**: Secure storage for sensitive data
- **Cloud Logging**: Log Router sink to capture errors across GCP services
- **Cloud Monitoring**: Alerts for function errors, latency, and dead letter queue

## File Structure

Following Terraform best practices, the configuration is organized into logical modules:

```
terraform/
├── versions.tf          # Terraform and provider version constraints
├── provider.tf          # Provider configuration
├── locals.tf            # Local values and computed variables
├── variables.tf         # Input variable definitions
├── outputs.tf           # Output values
├── apis.tf              # GCP API enablement
├── iam.tf               # Service accounts and IAM bindings
├── pubsub.tf            # Pub/Sub topics and subscriptions
├── storage.tf           # GCS buckets for function source
├── cloudsql.tf          # Cloud SQL database instances
├── secrets.tf           # Secret Manager secrets
├── bigquery.tf          # BigQuery datasets and tables
├── cloud_function.tf    # Cloud Functions configuration
├── monitoring.tf        # Cloud Monitoring alert policies
├── logging.tf           # Log Router sinks
└── terraform.tfvars.example  # Example variables file
```

## Prerequisites

1. **GCP Project**: Create a GCP project with billing enabled
2. **Terraform**: Install Terraform >= 1.0
3. **gcloud CLI**: Install and authenticate with `gcloud auth application-default login`
4. **GCS Backend**: Create a GCS bucket for Terraform state (optional but recommended)

## Deployment

### 1. Configure Variables

Copy the example variables file and customize:

```bash
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` with your values:

```hcl
project_id  = "your-gcp-project-id"
environment = "dev"
db_password = "your-secure-password-min-16-chars"
region      = "us-central1"
```

### 2. Configure Backend (Optional but Recommended)

Update `versions.tf` with your GCS bucket for state storage:

```hcl
backend "gcs" {
  bucket = "your-terraform-state-bucket"
  prefix = "error-triage-system"
}
```

### 3. Initialize Terraform

```bash
cd deploy/terraform
terraform init
```

### 4. Review the Plan

```bash
terraform plan -var-file=terraform.tfvars
```

### 5. Deploy Infrastructure

```bash
terraform apply -var-file=terraform.tfvars
```

Review the plan and type `yes` to confirm.

### 6. Post-Deployment Setup

After deployment, complete these setup steps:

1. **Initialize Database**:
   ```bash
   ./scripts/setup_vectorstore.sh
   ```

2. **Index Runbook**:
   ```bash
   python -m src.vectorstore.runbook_indexer data/runbook.json
   ```

3. **Test Deployment**:
   ```bash
   gcloud pubsub topics publish <topic-name> \
     --message='{"resource_id":"test-123","service_name":"test","error_timestamp":"2024-01-01T00:00:00Z"}'
   ```

## Environment-Specific Configurations

### Development

```hcl
environment = "dev"
db_tier     = "db-f1-micro"
enable_monitoring_alerts = false
```

### Staging

```hcl
environment = "stg"
db_tier     = "db-n1-standard-1"
enable_monitoring_alerts = true
```

### Production

```hcl
environment = "prod"
db_tier     = "db-n1-standard-2"
enable_monitoring_alerts = true
notification_channels = ["projects/PROJECT/notificationChannels/CHANNEL_ID"]
```

Production also enables:
- Regional high availability for Cloud SQL
- Point-in-time recovery
- SSL required for database connections
- Deletion protection
- Minimum 1 function instance (reduced cold starts)

## Variables Reference

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `project_id` | GCP project ID | `"my-project-123"` |
| `environment` | Environment name | `"dev"`, `"stg"`, `"prod"` |
| `db_password` | Database password (min 16 chars) | `"securepassword123456"` |

### Optional Variables

See `variables.tf` for complete list with descriptions and defaults.

Key optional variables:
- `region`: GCP region (default: `us-central1`)
- `db_tier`: Cloud SQL instance size (default: `db-f1-micro`)
- `gemini_model`: LLM model name (default: `gemini-2.0-flash-exp`)
- `embedding_model`: Embedding model (default: `text-embedding-004`)
- `notification_channels`: List of monitoring notification channel IDs
- `slack_webhook_url`: Slack webhook for error notifications

## Outputs

After deployment, Terraform outputs useful information:

```bash
terraform output deployment_summary  # Shows deployment summary
terraform output function_url        # Cloud Function URL
terraform output bigquery_table_full_id  # BigQuery table path
```

## Cost Estimation

Approximate monthly costs for each environment:

### Development (~$30-50/month)
- Cloud Function: ~$5-10 (low traffic)
- Cloud SQL: ~$7 (db-f1-micro)
- BigQuery: ~$5 (90-day retention)
- Storage: ~$1
- Other: ~$12-27

### Production (~$150-300/month)
- Cloud Function: ~$50-100 (higher traffic)
- Cloud SQL: ~$50-100 (db-n1-standard-2, HA)
- BigQuery: ~$20-40
- Storage: ~$5-10
- Other: ~$25-50

Actual costs depend on:
- Error event volume
- Function execution time
- Database queries
- BigQuery analysis queries

## Maintenance

### Update Function Code

1. Update code in `../cloud_function/`
2. Run `terraform apply` to redeploy

Terraform will detect source code changes via the archive hash.

### Rotate Database Password

1. Update password in Secret Manager:
   ```bash
   echo -n "new-password" | gcloud secrets versions add error-triage-dev-db-password --data-file=-
   ```

2. Update database user:
   ```bash
   gcloud sql users set-password vectorstore_user \
     --instance=error-triage-dev-vectorstore \
     --password=new-password
   ```

### Scale Resources

Update variables and apply:

```hcl
db_tier = "db-n1-standard-4"  # Larger instance
```

```bash
terraform apply
```

## Troubleshooting

### API Not Enabled

If you see errors about APIs not being enabled:

```bash
gcloud services enable cloudfunctions.googleapis.com \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  --project=your-project-id
```

### Permission Denied

Ensure your account has necessary roles:

```bash
gcloud projects add-iam-policy-binding your-project-id \
  --member=user:you@example.com \
  --role=roles/editor
```

### State Lock Issues

If state is locked:

```bash
terraform force-unlock LOCK_ID
```

### Plan Shows Unexpected Changes

Check if resources were modified outside Terraform:

```bash
terraform refresh
terraform plan
```

## Cleanup

To destroy all infrastructure:

```bash
terraform destroy -var-file=terraform.tfvars
```

**Warning**: This will delete all resources including:
- Cloud SQL database and all data
- BigQuery datasets and tables
- All stored error events

For production, consider setting `deletion_protection = true` in Cloud SQL settings.

## Best Practices

1. **State Management**: Always use remote state (GCS backend)
2. **Variable Files**: Never commit `terraform.tfvars` with sensitive data
3. **Plan First**: Always run `terraform plan` before `apply`
4. **Version Control**: Use consistent Terraform and provider versions
5. **Environments**: Use separate projects or workspaces for dev/stg/prod
6. **Secrets**: Store sensitive values in Secret Manager, not variables
7. **Tagging**: Resources are automatically tagged with environment labels
8. **Monitoring**: Enable alerts in production environments

## Support

For issues or questions:
- Review logs in Cloud Logging
- Check Terraform state: `terraform show`
- View outputs: `terraform output`
- Consult the main project README
