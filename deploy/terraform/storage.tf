# GCS bucket for Cloud Function source code
resource "google_storage_bucket" "function_source" {
  name     = local.function_source_bucket
  location = var.region
  project  = var.project_id

  labels = local.common_labels

  uniform_bucket_level_access = true

  # Lifecycle rule to clean up old function versions
  lifecycle_rule {
    condition {
      age = 30 # days
    }
    action {
      type = "Delete"
    }
  }

  # Versioning for rollback capability
  versioning {
    enabled = true
  }
}

# Upload function source code as ZIP
data "archive_file" "function_source" {
  type        = "zip"
  source_dir  = "${path.module}/../cloud_function"
  output_path = "${path.module}/.tmp/function-source.zip"
  excludes    = ["__pycache__", "*.pyc", ".pytest_cache", "*.egg-info"]
}

resource "google_storage_bucket_object" "function_source" {
  name   = "function-source-${data.archive_file.function_source.output_md5}.zip"
  bucket = google_storage_bucket.function_source.name
  source = data.archive_file.function_source.output_path

  # Only update if source code changes
  lifecycle {
    create_before_destroy = true
  }
}
