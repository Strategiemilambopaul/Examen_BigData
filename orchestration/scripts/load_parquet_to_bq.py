#!/usr/bin/env python3
"""
Charge un Parquet local vers GCS (bronze) puis BigQuery (raw),
avec table partitionnée par year et clusterisée par country_code / indicator_code.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from google.cloud import bigquery, storage


def upload_to_gcs(local_path: Path, bucket_name: str, gcs_path: str) -> str:
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(gcs_path)
    blob.upload_from_filename(str(local_path))
    uri = f"gs://{bucket_name}/{gcs_path}"
    print(f"Uploaded -> {uri}")
    return uri


def load_to_bq(
    gcs_uri: str,
    project_id: str,
    dataset_id: str,
    table_id: str,
) -> None:
    client = bigquery.Client(project=project_id)
    table_ref = f"{project_id}.{dataset_id}.{table_id}"

    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        autodetect=True,
        # Partitionnement temporel sur la colonne year (INTEGER)
        time_partitioning=None,
        clustering_fields=["country_code", "indicator_code"],
    )

    # BigQuery integer-range partitioning on year
    job_config.range_partitioning = bigquery.RangePartitioning(
        field="year",
        range_=bigquery.PartitionRange(start=1960, end=2035, interval=1),
    )

    load_job = client.load_table_from_uri(gcs_uri, table_ref, job_config=job_config)
    load_job.result()
    table = client.get_table(table_ref)
    print(
        f"Loaded {table.num_rows} rows into {table_ref} "
        f"(partition=year, cluster=country_code,indicator_code)"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--parquet", required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--gcs-path", default="bronze/education/wb_education.parquet")
    parser.add_argument("--project", default=os.environ.get("GCP_PROJECT_ID"))
    parser.add_argument("--dataset", default=os.environ.get("GCP_BQ_DATASET_RAW", "rdc_education_raw"))
    parser.add_argument("--table", default="wb_education")
    args = parser.parse_args()

    if not args.project:
        raise SystemExit("GCP_PROJECT_ID / --project requis")

    parquet = Path(args.parquet)
    uri = upload_to_gcs(parquet, args.bucket, args.gcs_path)
    load_to_bq(uri, args.project, args.dataset, args.table)


if __name__ == "__main__":
    main()
