# Cloud SQL PostgreSQL instance for vector store (pgvector)
resource "google_sql_database_instance" "vectorstore" {
  name             = "${local.resource_prefix}-vectorstore"
  database_version = "POSTGRES_15"
  region           = var.region
  project          = var.project_id

  settings {
    tier              = local.db_tier
    availability_type = local.db_availability_type
    disk_size         = var.db_disk_size_gb
    disk_type         = "PD_SSD"
    disk_autoresize   = true

    # Backup configuration
    backup_configuration {
      enabled                        = true
      start_time                     = "03:00"
      point_in_time_recovery_enabled = var.environment == "prod"
      transaction_log_retention_days = 7
      backup_retention_settings {
        retained_backups = 7
        retention_unit   = "COUNT"
      }
    }

    # IP configuration
    ip_configuration {
      ipv4_enabled    = true
      require_ssl     = var.environment == "prod"
      private_network = var.vpc_network_id

      # Authorized networks (restrict in production)
      dynamic "authorized_networks" {
        for_each = var.authorized_networks
        content {
          name  = authorized_networks.value.name
          value = authorized_networks.value.cidr
        }
      }
    }

    # Database flags for optimization
    database_flags {
      name  = "max_connections"
      value = "100"
    }

    database_flags {
      name  = "shared_buffers"
      value = "262144" # 256MB in 8KB pages
    }

    # Maintenance window
    maintenance_window {
      day          = 7 # Sunday
      hour         = 3 # 3 AM
      update_track = "stable"
    }

    # Insights configuration
    insights_config {
      query_insights_enabled  = true
      query_string_length     = 1024
      record_application_tags = true
      record_client_address   = true
    }

    user_labels = local.common_labels
  }

  deletion_protection = local.db_deletion_protection

  depends_on = [google_project_service.required_apis]
}

# Database for application data
resource "google_sql_database" "ml_platform" {
  name     = local.db_name
  instance = google_sql_database_instance.vectorstore.name
  project  = var.project_id
}

# Database user
resource "google_sql_user" "vectorstore_user" {
  name     = "vectorstore_user"
  instance = google_sql_database_instance.vectorstore.name
  password = var.db_password
  project  = var.project_id
}
