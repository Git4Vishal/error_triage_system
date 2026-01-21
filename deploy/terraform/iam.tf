# Service Account for Cloud Function
resource "google_service_account" "error_triage" {
  account_id   = "${local.resource_prefix}-sa"
  display_name = "Error Triage System Service Account"
  description  = "Service account for error triage workflow and Cloud Functions"
  project      = var.project_id
}

# IAM roles for the service account
resource "google_project_iam_member" "error_triage_permissions" {
  for_each = toset([
    "roles/logging.logWriter",        # Write logs
    "roles/logging.viewer",           # Read logs for analysis
    "roles/aiplatform.user",          # Use Vertex AI (Gemini)
    "roles/bigquery.dataEditor",      # Write to BigQuery
    "roles/pubsub.subscriber",        # Subscribe to Pub/Sub
    "roles/cloudsql.client",          # Connect to Cloud SQL
  ])

  project = var.project_id
  role    = each.key
  member  = "serviceAccount:${google_service_account.error_triage.email}"
}

# Grant access to Secret Manager secret
resource "google_secret_manager_secret_iam_member" "function_secret_access" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.db_password.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.error_triage.email}"
}
