# Cloud Monitoring alert for Cloud Function errors
resource "google_monitoring_alert_policy" "function_errors" {
  count = var.enable_monitoring_alerts ? 1 : 0

  display_name = "${local.function_name} - High Error Rate"
  project      = var.project_id
  combiner     = "OR"

  documentation {
    content   = "Cloud Function ${local.function_name} is experiencing high error rates. Check logs and dead letter queue."
    mime_type = "text/markdown"
  }

  conditions {
    display_name = "Error rate above threshold"

    condition_threshold {
      filter = join(" AND ", [
        "resource.type=\"cloud_function\"",
        "resource.labels.function_name=\"${local.function_name}\"",
        "metric.type=\"cloudfunctions.googleapis.com/function/execution_count\"",
        "metric.labels.status!=\"ok\""
      ])

      duration   = "300s"
      comparison = "COMPARISON_GT"
      threshold_value = var.alert_error_rate_threshold

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }

  notification_channels = var.notification_channels

  alert_strategy {
    auto_close = "86400s" # 24 hours

    notification_rate_limit {
      period = "3600s" # Max 1 notification per hour
    }
  }

  user_labels = local.common_labels
}

# Alert for Cloud Function execution time
resource "google_monitoring_alert_policy" "function_latency" {
  count = var.enable_monitoring_alerts ? 1 : 0

  display_name = "${local.function_name} - High Latency"
  project      = var.project_id
  combiner     = "OR"

  documentation {
    content   = "Cloud Function ${local.function_name} is experiencing high latency. Check for database or API performance issues."
    mime_type = "text/markdown"
  }

  conditions {
    display_name = "Execution time above threshold"

    condition_threshold {
      filter = join(" AND ", [
        "resource.type=\"cloud_function\"",
        "resource.labels.function_name=\"${local.function_name}\"",
        "metric.type=\"cloudfunctions.googleapis.com/function/execution_times\""
      ])

      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = var.alert_latency_threshold_ms

      aggregations {
        alignment_period     = "60s"
        per_series_aligner   = "ALIGN_DELTA"
        cross_series_reducer = "REDUCE_PERCENTILE_95"
        group_by_fields      = ["resource.function_name"]
      }
    }
  }

  notification_channels = var.notification_channels

  alert_strategy {
    auto_close = "86400s"

    notification_rate_limit {
      period = "3600s"
    }
  }

  user_labels = local.common_labels
}

# Alert for dead letter queue messages
resource "google_monitoring_alert_policy" "dead_letter_queue" {
  count = var.enable_monitoring_alerts ? 1 : 0

  display_name = "Dead Letter Queue - Messages Accumulating"
  project      = var.project_id
  combiner     = "OR"

  documentation {
    content   = "Dead letter queue has accumulated messages. Investigate failed processing in ${local.function_name}."
    mime_type = "text/markdown"
  }

  conditions {
    display_name = "Dead letter queue has messages"

    condition_threshold {
      filter = join(" AND ", [
        "resource.type=\"pubsub_topic\"",
        "resource.labels.topic_id=\"${local.pubsub_dead_letter_topic_name}\"",
        "metric.type=\"pubsub.googleapis.com/topic/num_unacked_messages_by_region\""
      ])

      duration        = "600s"
      comparison      = "COMPARISON_GT"
      threshold_value = 10

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }

  notification_channels = var.notification_channels

  alert_strategy {
    auto_close = "86400s"
  }

  user_labels = local.common_labels
}

# Cloud SQL monitoring alert
resource "google_monitoring_alert_policy" "cloudsql_cpu" {
  count = var.enable_monitoring_alerts ? 1 : 0

  display_name = "Cloud SQL - High CPU Usage"
  project      = var.project_id
  combiner     = "OR"

  documentation {
    content   = "Cloud SQL instance ${google_sql_database_instance.vectorstore.name} is experiencing high CPU usage."
    mime_type = "text/markdown"
  }

  conditions {
    display_name = "CPU utilization above 80%"

    condition_threshold {
      filter = join(" AND ", [
        "resource.type=\"cloudsql_database\"",
        "resource.labels.database_id=\"${var.project_id}:${google_sql_database_instance.vectorstore.name}\"",
        "metric.type=\"cloudsql.googleapis.com/database/cpu/utilization\""
      ])

      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_MEAN"
      }
    }
  }

  notification_channels = var.notification_channels

  alert_strategy {
    auto_close = "86400s"
  }

  user_labels = local.common_labels
}
