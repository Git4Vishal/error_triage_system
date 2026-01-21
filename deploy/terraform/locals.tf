locals {
  # Common labels applied to all resources
  common_labels = {
    environment = var.environment
    component   = "error-triage-system"
    managed_by  = "terraform"
  }

  # Resource naming
  resource_prefix = "error-triage-${var.environment}"

  # Cloud Function settings
  function_name            = "${local.resource_prefix}-processor"
  function_runtime         = "python311"
  function_memory          = "2Gi"
  function_timeout_seconds = 540
  function_max_instances   = var.environment == "prod" ? 20 : 10
  function_min_instances   = var.environment == "prod" ? 1 : 0

  # Database settings
  db_name               = "ml_platform"
  db_tier               = var.db_tier
  db_availability_type  = var.environment == "prod" ? "REGIONAL" : "ZONAL"
  db_deletion_protection = var.environment == "prod"

  # BigQuery settings
  bq_dataset_id              = "error_triage_${var.environment}"
  bq_table_id                = "error_events"
  bq_table_expiration_days   = 90
  bq_table_expiration_ms     = local.bq_table_expiration_days * 24 * 60 * 60 * 1000

  # Pub/Sub settings
  pubsub_topic_name             = "${local.resource_prefix}-events"
  pubsub_dead_letter_topic_name = "${local.resource_prefix}-dead-letter"
  pubsub_ack_deadline_seconds   = 600

  # Secret Manager
  db_password_secret_id = "${local.resource_prefix}-db-password"

  # Storage
  function_source_bucket = "${var.project_id}-${local.resource_prefix}-function"

  # Log sink settings
  log_sink_name = "${local.resource_prefix}-log-sink"
}