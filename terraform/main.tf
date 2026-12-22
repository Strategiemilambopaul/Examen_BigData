terraform {
  required_version = ">= 1.5.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.6"
    }
  }
}

provider "google" {
  credentials = var.credentials != "" && fileexists(var.credentials) ? file(var.credentials) : null
  project     = var.project
  region      = var.region
}

# -----------------------------------------------------------------------------
# Data Lake — Google Cloud Storage (stockage bronze Parquet)
# -----------------------------------------------------------------------------
resource "google_storage_bucket" "datalake" {
  name                        = var.gcs_bucket_name
  location                    = var.location
  storage_class               = var.gcs_storage_class
  uniform_bucket_level_access = true
  force_destroy               = true

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = 1
    }
    action {
      type = "AbortIncompleteMultipartUpload"
    }
  }

  labels = {
    project     = "rdc-education-analytics"
    environment = "capstone"
    layer       = "datalake"
  }
}

# -----------------------------------------------------------------------------
# Data Warehouse — BigQuery datasets
# -----------------------------------------------------------------------------
resource "google_bigquery_dataset" "raw" {
  dataset_id                 = var.bq_dataset_raw
  friendly_name              = "RDC Education Raw"
  description                = "Tables brutes Banque mondiale (éducation) chargées depuis le Data Lake"
  location                   = var.location
  delete_contents_on_destroy = true

  labels = {
    project = "rdc-education-analytics"
    layer   = "raw"
  }
}

resource "google_bigquery_dataset" "dbt" {
  dataset_id                 = var.bq_dataset_dbt
  friendly_name              = "RDC Education dbt Marts"
  description                = "Modèles dbt (staging, dimensions, faits) pour le dashboard"
  location                   = var.location
  delete_contents_on_destroy = true

  labels = {
    project = "rdc-education-analytics"
    layer   = "marts"
  }
}
