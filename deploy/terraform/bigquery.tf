# BigQuery dataset for error triage analytics
resource "google_bigquery_dataset" "error_triage" {
  dataset_id                 = local.bq_dataset_id
  friendly_name              = "Error Triage Monitoring"
  description                = "Stores error triage workflow results and analytics"
  location                   = var.region
  project                    = var.project_id
  default_table_expiration_ms = local.bq_table_expiration_ms

  labels = local.common_labels

  # Access control
  access {
    role          = "OWNER"
    user_by_email = google_service_account.error_triage.email
  }

  access {
    role          = "READER"
    special_group = "projectReaders"
  }

  depends_on = [google_project_service.required_apis]
}

# BigQuery table for error events
resource "google_bigquery_table" "error_events" {
  dataset_id = google_bigquery_dataset.error_triage.dataset_id
  table_id   = local.bq_table_id
  project    = var.project_id

  labels = local.common_labels

  # Partitioning by timestamp for performance
  time_partitioning {
    type  = "DAY"
    field = "error_timestamp"
  }

  # Clustering for query optimization
  clustering = ["service_name", "error_category", "auto_fix_applied"]

  schema = <<-EOF
[
  {
    "name": "resource_id",
    "type": "STRING",
    "mode": "REQUIRED",
    "description": "Resource identifier (job ID, service name, instance ID, etc.)"
  },
  {
    "name": "service_name",
    "type": "STRING",
    "mode": "REQUIRED",
    "description": "GCP service name (cloud_run, cloud_function, gke, vertex_ai, etc.)"
  },
  {
    "name": "resource_type",
    "type": "STRING",
    "mode": "REQUIRED",
    "description": "Cloud Logging resource type"
  },
  {
    "name": "error_timestamp",
    "type": "TIMESTAMP",
    "mode": "REQUIRED",
    "description": "When the error occurred"
  },
  {
    "name": "error_category",
    "type": "STRING",
    "mode": "REQUIRED",
    "description": "Error category (resource_exhaustion, timeout, dependency_error, etc.)"
  },
  {
    "name": "error_type",
    "type": "STRING",
    "mode": "NULLABLE",
    "description": "Specific error type (MemoryError, TimeoutError, ModuleNotFoundError, etc.)"
  },
  {
    "name": "root_cause",
    "type": "JSON",
    "mode": "NULLABLE",
    "description": "Root cause analysis details with confidence score"
  },
  {
    "name": "is_auto_fixable",
    "type": "BOOLEAN",
    "mode": "REQUIRED",
    "description": "Whether error can be automatically fixed"
  },
  {
    "name": "auto_fix_applied",
    "type": "BOOLEAN",
    "mode": "REQUIRED",
    "description": "Whether auto-fix was successfully applied"
  },
  {
    "name": "fix_result",
    "type": "JSON",
    "mode": "NULLABLE",
    "description": "Auto-fix result details including actions taken"
  },
  {
    "name": "processing_time_seconds",
    "type": "FLOAT",
    "mode": "REQUIRED",
    "description": "Total workflow processing time in seconds"
  },
  {
    "name": "workflow_timestamp",
    "type": "TIMESTAMP",
    "mode": "REQUIRED",
    "description": "When workflow completed"
  },
  {
    "name": "notification_sent",
    "type": "BOOLEAN",
    "mode": "REQUIRED",
    "description": "Whether notification was sent to team"
  },
  {
    "name": "project_id",
    "type": "STRING",
    "mode": "REQUIRED",
    "description": "GCP project ID where error occurred"
  },
  {
    "name": "similar_issues_found",
    "type": "INTEGER",
    "mode": "NULLABLE",
    "description": "Number of similar issues found in runbook"
  },
  {
    "name": "remediation_plan",
    "type": "JSON",
    "mode": "NULLABLE",
    "description": "Generated remediation plan"
  }
]
EOF
}
