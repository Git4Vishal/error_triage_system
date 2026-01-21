# Cloud Function (Gen 2) for error triage processing
resource "google_cloudfunctions2_function" "error_triage" {
  name     = local.function_name
  location = var.region
  project  = var.project_id

  labels = local.common_labels

  description = "Processes error events from Log Router, performs triage, and takes remediation actions"

  build_config {
    runtime     = local.function_runtime
    entry_point = "process_error_event"

    source {
      storage_source {
        bucket = google_storage_bucket.function_source.name
        object = google_storage_bucket_object.function_source.name
      }
    }

    # Build environment variables
    environment_variables = {
      GOOGLE_FUNCTION_SOURCE = "terraform"
    }
  }

  service_config {
    max_instance_count               = local.function_max_instances
    min_instance_count               = local.function_min_instances
    max_instance_request_concurrency = 1
    available_memory                 = local.function_memory
    timeout_seconds                  = local.function_timeout_seconds
    service_account_email            = google_service_account.error_triage.email

    # Runtime environment variables
    environment_variables = {
      GCP_PROJECT_ID     = var.project_id
      GCP_LOCATION       = var.region
      ENVIRONMENT        = var.environment
      DB_HOST            = google_sql_database_instance.vectorstore.public_ip_address
      DB_NAME            = google_sql_database.ml_platform.name
      DB_USER            = google_sql_user.vectorstore_user.name
      DB_PORT            = "5432"
      BQ_DATASET         = google_bigquery_dataset.error_triage.dataset_id
      BQ_TABLE           = google_bigquery_table.error_events.table_id
      GEMINI_MODEL       = var.gemini_model
      EMBEDDING_MODEL    = var.embedding_model
      RUNBOOK_COLLECTION = "error_runbooks"
      TEMPERATURE        = var.temperature
      LOG_LEVEL          = var.environment == "prod" ? "INFO" : "DEBUG"
    }

    # Secret environment variables (from Secret Manager)
    secret_environment_variables {
      key        = "DB_PASSWORD"
      project_id = var.project_id
      secret     = google_secret_manager_secret.db_password.secret_id
      version    = "latest"
    }

    dynamic "secret_environment_variables" {
      for_each = var.slack_webhook_url != "" ? [1] : []
      content {
        key        = "SLACK_WEBHOOK_URL"
        project_id = var.project_id
        secret     = google_secret_manager_secret.slack_webhook[0].secret_id
        version    = "latest"
      }
    }

    # VPC connector for Cloud SQL private IP access (optional)
    dynamic "vpc_connector" {
      for_each = var.vpc_connector_name != "" ? [1] : []
      content {
        connector = var.vpc_connector_name
      }
    }
  }

  # Event trigger for Pub/Sub
  event_trigger {
    trigger_region        = var.region
    event_type            = "google.cloud.pubsub.topic.v1.messagePublished"
    pubsub_topic          = google_pubsub_topic.error_events.id
    retry_policy          = "RETRY_POLICY_RETRY"
    service_account_email = google_service_account.error_triage.email
  }

  depends_on = [
    google_project_service.required_apis,
    google_storage_bucket_object.function_source
  ]
}

# Optional: Slack webhook secret
resource "google_secret_manager_secret" "slack_webhook" {
  count     = var.slack_webhook_url != "" ? 1 : 0
  secret_id = "${local.resource_prefix}-slack-webhook"
  project   = var.project_id

  labels = local.common_labels

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "slack_webhook" {
  count       = var.slack_webhook_url != "" ? 1 : 0
  secret      = google_secret_manager_secret.slack_webhook[0].id
  secret_data = var.slack_webhook_url

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret_iam_member" "slack_webhook_access" {
  count     = var.slack_webhook_url != "" ? 1 : 0
  project   = var.project_id
  secret_id = google_secret_manager_secret.slack_webhook[0].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.error_triage.email}"
}
