# Secret Manager secret for database password
resource "google_secret_manager_secret" "db_password" {
  secret_id = local.db_password_secret_id
  project   = var.project_id

  labels = local.common_labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required_apis]
}

# Secret version containing the actual password
resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = var.db_password

  lifecycle {
    ignore_changes = [secret_data]
  }
}
