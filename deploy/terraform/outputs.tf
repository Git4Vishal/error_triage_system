# ============================================================================
# Infrastructure Outputs
# ============================================================================

output "project_id" {
  description = "GCP Project ID"
  value       = var.project_id
}

output "region" {
  description = "GCP Region"
  value       = var.region
}

output "environment" {
  description = "Environment name"
  value       = var.environment
}

# ============================================================================
# Cloud Function Outputs
# ============================================================================

output "function_name" {
  description = "Cloud Function name"
  value       = google_cloudfunctions2_function.error_triage.name
}

output "function_url" {
  description = "Cloud Function HTTPS endpoint URL"
  value       = google_cloudfunctions2_function.error_triage.service_config[0].uri
}

output "function_service_account" {
  description = "Service account email used by Cloud Function"
  value       = google_service_account.error_triage.email
}

# ============================================================================
# Pub/Sub Outputs
# ============================================================================

output "pubsub_topic_name" {
  description = "Pub/Sub topic name for error events"
  value       = google_pubsub_topic.error_events.name
}

output "pubsub_topic_id" {
  description = "Pub/Sub topic full resource ID"
  value       = google_pubsub_topic.error_events.id
}

output "dead_letter_topic_name" {
  description = "Dead letter topic name for failed messages"
  value       = google_pubsub_topic.dead_letter.name
}

# ============================================================================
# Database Outputs
# ============================================================================

output "database_instance_name" {
  description = "Cloud SQL instance name"
  value       = google_sql_database_instance.vectorstore.name
}

output "database_connection_name" {
  description = "Cloud SQL connection name (for Cloud SQL Proxy)"
  value       = google_sql_database_instance.vectorstore.connection_name
  sensitive   = true
}

output "database_public_ip" {
  description = "Cloud SQL instance public IP address"
  value       = google_sql_database_instance.vectorstore.public_ip_address
}

output "database_name" {
  description = "Database name"
  value       = google_sql_database.ml_platform.name
}

# ============================================================================
# BigQuery Outputs
# ============================================================================

output "bigquery_dataset_id" {
  description = "BigQuery dataset ID"
  value       = google_bigquery_dataset.error_triage.dataset_id
}

output "bigquery_table_id" {
  description = "BigQuery table ID for error events"
  value       = google_bigquery_table.error_events.table_id
}

output "bigquery_table_full_id" {
  description = "Full BigQuery table identifier (project.dataset.table)"
  value       = "${var.project_id}.${google_bigquery_dataset.error_triage.dataset_id}.${google_bigquery_table.error_events.table_id}"
}

# ============================================================================
# Storage Outputs
# ============================================================================

output "function_source_bucket" {
  description = "GCS bucket name for Cloud Function source code"
  value       = google_storage_bucket.function_source.name
}

# ============================================================================
# Logging Outputs
# ============================================================================

output "log_sink_name" {
  description = "Log Router sink name"
  value       = google_logging_project_sink.error_sink.name
}

output "log_sink_writer_identity" {
  description = "Service account identity used by log sink"
  value       = google_logging_project_sink.error_sink.writer_identity
}

# ============================================================================
# Deployment Summary
# ============================================================================

output "deployment_summary" {
  description = "Summary of deployed resources and next steps"
  value       = <<-EOT

  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Error Triage System - Deployment Complete
  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Environment:  ${var.environment}
  Region:       ${var.region}
  Project:      ${var.project_id}

  📦 Deployed Resources:
  ├─ Cloud Function:  ${google_cloudfunctions2_function.error_triage.name}
  ├─ Pub/Sub Topic:   ${google_pubsub_topic.error_events.name}
  ├─ BigQuery Table:  ${var.project_id}.${google_bigquery_dataset.error_triage.dataset_id}.${google_bigquery_table.error_events.table_id}
  ├─ Cloud SQL:       ${google_sql_database_instance.vectorstore.name}
  └─ Log Sink:        ${google_logging_project_sink.error_sink.name}

  🔗 Quick Links:
  • Function Logs:  https://console.cloud.google.com/functions/details/${var.region}/${google_cloudfunctions2_function.error_triage.name}?project=${var.project_id}
  • BigQuery Data:  https://console.cloud.google.com/bigquery?project=${var.project_id}&d=${google_bigquery_dataset.error_triage.dataset_id}
  • Cloud SQL:      https://console.cloud.google.com/sql/instances/${google_sql_database_instance.vectorstore.name}?project=${var.project_id}

  📋 Next Steps:
  1. Initialize database schema and pgvector extension
     $ ./scripts/setup_vectorstore.sh

  2. Index runbook documents into vector store
     $ python -m src.vectorstore.runbook_indexer data/runbook.json

  3. Test the deployment by publishing a test error event
     $ gcloud pubsub topics publish ${google_pubsub_topic.error_events.name} \
       --message='{"resource_id":"test-123","service_name":"test","error_timestamp":"2024-01-01T00:00:00Z"}'

  4. View processed events in BigQuery
     $ bq query --use_legacy_sql=false 'SELECT * FROM `${var.project_id}.${google_bigquery_dataset.error_triage.dataset_id}.${google_bigquery_table.error_events.table_id}` ORDER BY workflow_timestamp DESC LIMIT 10'

  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  EOT
}
