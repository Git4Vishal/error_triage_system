# Log Router Sink - Routes ERROR and CRITICAL logs to Pub/Sub
resource "google_logging_project_sink" "error_sink" {
  name    = local.log_sink_name
  project = var.project_id

  # Destination: Pub/Sub topic for error events
  destination = "pubsub.googleapis.com/projects/${var.project_id}/topics/${google_pubsub_topic.error_events.name}"

  # Filter: Capture ERROR and CRITICAL logs from GCP services
  # Customize this based on which services you want to monitor
  filter = var.log_filter != "" ? var.log_filter : <<-EOT
    severity >= ERROR
    AND (
      resource.type = "cloud_run_revision"
      OR resource.type = "cloud_function"
      OR resource.type = "k8s_container"
      OR resource.type = "k8s_pod"
      OR resource.type = "gce_instance"
      OR resource.type = "aiplatform.googleapis.com/PipelineJob"
      OR resource.type = "gae_app"
      OR resource.type = "cloud_composer_environment"
    )
  EOT

  # Use unique writer identity for this sink
  unique_writer_identity = true

  # Exclusions to reduce noise (optional)
  dynamic "exclusions" {
    for_each = var.enable_log_exclusions ? [1] : []
    content {
      name        = "exclude-health-checks"
      description = "Exclude health check errors"
      filter      = "jsonPayload.message=~\"health check\" OR httpRequest.requestUrl=~\"/health\""
    }
  }
}

# Export logs to BigQuery for long-term analysis (optional)
resource "google_logging_project_sink" "bigquery_export" {
  count = var.enable_bigquery_log_export ? 1 : 0

  name    = "${local.log_sink_name}-bigquery"
  project = var.project_id

  destination = "bigquery.googleapis.com/projects/${var.project_id}/datasets/${google_bigquery_dataset.error_triage.dataset_id}"

  # Export all error triage related logs
  filter = <<-EOT
    resource.type = "cloud_function"
    AND resource.labels.function_name = "${local.function_name}"
  EOT

  unique_writer_identity = true

  bigquery_options {
    use_partitioned_tables = true
  }
}

# Grant BigQuery write permission to log sink (if enabled)
resource "google_bigquery_dataset_iam_member" "log_sink_writer" {
  count = var.enable_bigquery_log_export ? 1 : 0

  project    = var.project_id
  dataset_id = google_bigquery_dataset.error_triage.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = google_logging_project_sink.bigquery_export[0].writer_identity
}
