output "gcs_bucket_name" {
  description = "Nom du bucket Data Lake"
  value       = google_storage_bucket.datalake.name
}

output "gcs_bucket_url" {
  description = "URL gs:// du Data Lake"
  value       = google_storage_bucket.datalake.url
}

output "bq_dataset_raw" {
  description = "Dataset BigQuery raw"
  value       = google_bigquery_dataset.raw.dataset_id
}

output "bq_dataset_dbt" {
  description = "Dataset BigQuery dbt"
  value       = google_bigquery_dataset.dbt.dataset_id
}

output "project_id" {
  description = "GCP Project ID"
  value       = var.project
}
