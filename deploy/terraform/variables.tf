# ============================================================================
# Required Variables
# ============================================================================

variable "project_id" {
  description = "GCP project ID where resources will be deployed"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, stg, prod)"
  type        = string

  validation {
    condition     = contains(["dev", "stg", "prod"], var.environment)
    error_message = "Environment must be one of: dev, stg, prod"
  }
}

variable "db_password" {
  description = "Password for Cloud SQL database user"
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.db_password) >= 16
    error_message = "Database password must be at least 16 characters long"
  }
}

# ============================================================================
# Optional Variables - Location & Networking
# ============================================================================

variable "region" {
  description = "GCP region for resource deployment"
  type        = string
  default     = "us-central1"
}

variable "vpc_network_id" {
  description = "VPC network ID for Cloud SQL private IP (format: projects/PROJECT/global/networks/NETWORK)"
  type        = string
  default     = ""
}

variable "vpc_connector_name" {
  description = "Serverless VPC Access connector name for Cloud Function (optional)"
  type        = string
  default     = ""
}

variable "authorized_networks" {
  description = "List of authorized networks for Cloud SQL access"
  type = list(object({
    name = string
    cidr = string
  }))
  default = [
    {
      name = "allow-all-temporary"
      cidr = "0.0.0.0/0"
    }
  ]
}

# ============================================================================
# Database Configuration
# ============================================================================

variable "db_tier" {
  description = "Cloud SQL instance tier (machine type)"
  type        = string
  default     = "db-f1-micro"

  validation {
    condition     = can(regex("^db-", var.db_tier))
    error_message = "Database tier must start with 'db-'"
  }
}

variable "db_disk_size_gb" {
  description = "Cloud SQL disk size in GB"
  type        = number
  default     = 20

  validation {
    condition     = var.db_disk_size_gb >= 10 && var.db_disk_size_gb <= 65536
    error_message = "Database disk size must be between 10 and 65536 GB"
  }
}

# ============================================================================
# AI Model Configuration
# ============================================================================

variable "gemini_model" {
  description = "Gemini model name for error analysis"
  type        = string
  default     = "gemini-2.0-flash-exp"
}

variable "embedding_model" {
  description = "Embedding model name for vector search"
  type        = string
  default     = "text-embedding-004"
}

variable "temperature" {
  description = "LLM temperature for response generation (0.0 to 1.0)"
  type        = string
  default     = "0.0"

  validation {
    condition     = can(tonumber(var.temperature)) && tonumber(var.temperature) >= 0 && tonumber(var.temperature) <= 1
    error_message = "Temperature must be a number between 0.0 and 1.0"
  }
}

# ============================================================================
# Monitoring & Alerting
# ============================================================================

variable "enable_monitoring_alerts" {
  description = "Enable Cloud Monitoring alert policies"
  type        = bool
  default     = true
}

variable "notification_channels" {
  description = "List of notification channel IDs for alerts"
  type        = list(string)
  default     = []
}

variable "alert_error_rate_threshold" {
  description = "Threshold for function error rate alert (errors per second)"
  type        = number
  default     = 5
}

variable "alert_latency_threshold_ms" {
  description = "Threshold for function latency alert (milliseconds)"
  type        = number
  default     = 30000 # 30 seconds
}

# ============================================================================
# Logging Configuration
# ============================================================================

variable "log_filter" {
  description = "Custom log filter for Log Router sink (leave empty for default)"
  type        = string
  default     = ""
}

variable "enable_log_exclusions" {
  description = "Enable log exclusions to reduce noise (e.g., health checks)"
  type        = bool
  default     = true
}

variable "enable_bigquery_log_export" {
  description = "Export Cloud Function logs to BigQuery for analysis"
  type        = bool
  default     = false
}

# ============================================================================
# Integration Configuration
# ============================================================================

variable "slack_webhook_url" {
  description = "Slack webhook URL for notifications (optional)"
  type        = string
  default     = ""
  sensitive   = true
}
