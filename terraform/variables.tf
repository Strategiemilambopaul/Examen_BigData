variable "credentials" {
  description = "Chemin vers le fichier JSON du compte de service GCP (vide = ADC / GOOGLE_APPLICATION_CREDENTIALS)"
  type        = string
  default     = ""
}

variable "project" {
  description = "GCP Project ID"
  type        = string
  default     = "project-0b3bad03-dba0-4bba-ac3"
}

variable "region" {
  description = "Région GCP par défaut"
  type        = string
  default     = "europe-west1"
}

variable "location" {
  description = "Localisation BigQuery / GCS (EU multi-région recommandé)"
  type        = string
  default     = "EU"
}

variable "gcs_bucket_name" {
  description = "Nom globalement unique du bucket Data Lake"
  type        = string
  default     = "rdc-education-datalake-elie"
}

variable "gcs_storage_class" {
  description = "Classe de stockage GCS"
  type        = string
  default     = "STANDARD"
}

variable "bq_dataset_raw" {
  description = "Dataset BigQuery pour les tables brutes (bronze/silver raw)"
  type        = string
  default     = "rdc_education_raw"
}

variable "bq_dataset_dbt" {
  description = "Dataset BigQuery cible des modèles dbt (marts)"
  type        = string
  default     = "rdc_education_dbt"
}
