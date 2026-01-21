# Pub/Sub topic for error events from Log Router
resource "google_pubsub_topic" "error_events" {
  name    = local.pubsub_topic_name
  project = var.project_id

  labels = local.common_labels

  message_retention_duration = "86400s" # 24 hours
}

# Dead letter topic for failed messages
resource "google_pubsub_topic" "dead_letter" {
  name    = local.pubsub_dead_letter_topic_name
  project = var.project_id

  labels = local.common_labels

  message_retention_duration = "604800s" # 7 days
}

# Pub/Sub subscription for Cloud Function
resource "google_pubsub_subscription" "error_events" {
  name    = "${local.pubsub_topic_name}-subscription"
  topic   = google_pubsub_topic.error_events.name
  project = var.project_id

  labels = local.common_labels

  ack_deadline_seconds = local.pubsub_ack_deadline_seconds

  # Exponential backoff retry policy
  retry_policy {
    minimum_backoff = "10s"
    maximum_backoff = "600s"
  }

  # Send failed messages to dead letter queue after 5 attempts
  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.dead_letter.id
    max_delivery_attempts = 5
  }

  # Push mode configuration (Cloud Functions will use this)
  push_config {
    push_endpoint = google_cloudfunctions2_function.error_triage.service_config[0].uri

    attributes = {
      x-goog-version = "v1"
    }

    oidc_token {
      service_account_email = google_service_account.error_triage.email
    }
  }

  depends_on = [google_cloudfunctions2_function.error_triage]
}

# Grant Log Router permission to publish to Pub/Sub topic
resource "google_pubsub_topic_iam_member" "log_sink_publisher" {
  project = var.project_id
  topic   = google_pubsub_topic.error_events.name
  role    = "roles/pubsub.publisher"
  member  = google_logging_project_sink.error_sink.writer_identity
}
