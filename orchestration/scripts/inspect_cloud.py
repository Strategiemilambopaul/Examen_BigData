"""
Inspection du Cloud depuis le terminal (sans console web ni gcloud).

Usage :
    python orchestration/scripts/inspect_cloud.py gcs      # Data Lake : objets du bucket GCS
    python orchestration/scripts/inspect_cloud.py bq       # Warehouse : tables, partition, clustering
    python orchestration/scripts/inspect_cloud.py query    # Requête de démo : indicateurs RDC
    python orchestration/scripts/inspect_cloud.py all      # Tout

Authentification : clé du compte de service (GOOGLE_APPLICATION_CREDENTIALS dans .env).
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google.cloud import bigquery, storage

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

PROJECT = os.getenv("GCP_PROJECT_ID", "project-0b3bad03-dba0-4bba-ac3")
BUCKET = os.getenv("GCP_BUCKET_NAME", "rdc-education-datalake-elie")
DATASETS = [
    os.getenv("GCP_BQ_DATASET_RAW", "rdc_education_raw"),
    os.getenv("GCP_BQ_DATASET_DBT", "rdc_education_dbt"),
]
LOCATION = os.getenv("GCP_LOCATION", "EU")

# Clé relative (./keys/...) → chemin absolu depuis la racine du projet
creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "keys/sa-bigdata.json")
creds_path = Path(creds) if Path(creds).is_absolute() else (ROOT / creds).resolve()
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(creds_path)


def title(text: str) -> None:
    print(f"\n{'=' * 70}\n  {text}\n{'=' * 70}")


def show_gcs() -> None:
    title(f"DATA LAKE (GCS) — gs://{BUCKET}")
    client = storage.Client(project=PROJECT)
    blobs = list(client.list_blobs(BUCKET))
    if not blobs:
        print("  (bucket vide)")
    for blob in blobs:
        size_mb = blob.size / 1_000_000
        print(f"  {blob.name:<45} {size_mb:>6.2f} Mo   {blob.updated:%Y-%m-%d %H:%M} UTC")


def describe_partition(table: bigquery.Table) -> str:
    if table.range_partitioning:
        rp = table.range_partitioning
        r = rp.range_
        return f"RANGE({rp.field}) {r.start}->{r.end} pas {r.interval}"
    if table.time_partitioning:
        return f"TIME({table.time_partitioning.field or '_PARTITIONTIME'})"
    return "-"


def show_bq() -> None:
    client = bigquery.Client(project=PROJECT)
    for dataset in DATASETS:
        title(f"DATA WAREHOUSE (BigQuery) — {dataset}")
        print(f"  {'Table':<24} {'Type':<6} {'Lignes':>8}  {'Partition':<30} Clustering")
        print(f"  {'-' * 24} {'-' * 6} {'-' * 8}  {'-' * 30} {'-' * 24}")
        for item in client.list_tables(f"{PROJECT}.{dataset}"):
            table = client.get_table(item.reference)
            rows = f"{table.num_rows:,}".replace(",", " ") if table.table_type == "TABLE" else "-"
            cluster = ", ".join(table.clustering_fields or []) or "-"
            print(
                f"  {table.table_id:<24} {table.table_type[:6]:<6} {rows:>8}  "
                f"{describe_partition(table):<30} {cluster}"
            )


def show_query() -> None:
    title("REQUÊTE DE DÉMO — éducation en RDC (2015-2024)")
    client = bigquery.Client(project=PROJECT)
    sql = f"""
        select year,
               round(primary_gross_enrollment_pct, 1) as scol_primaire,
               round(primary_completion_pct, 1) as achevement_primaire,
               round(pupil_teacher_ratio_primary, 1) as eleves_par_enseignant
        from `{PROJECT}.{DATASETS[1]}.fact_education_yearly`
        where country_code = 'COD' and year between 2015 and 2024
        order by year
    """
    job = client.query(sql, location=LOCATION)
    rows = list(job.result())

    def fmt(value) -> str:
        return "-" if value is None else f"{value}"

    print(f"  {'Année':<8}{'Scol. primaire %':>18}{'Achèvement %':>15}{'Élèves/ens.':>14}")
    for row in rows:
        print(
            f"  {row.year:<8}{fmt(row.scol_primaire):>18}"
            f"{fmt(row.achevement_primaire):>15}{fmt(row.eleves_par_enseignant):>14}"
        )
    scanned = (job.total_bytes_processed or 0) / 1_000
    print(f"\n  Octets scannés : {scanned:.1f} Ko (partition pruning sur year)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspection GCS + BigQuery")
    parser.add_argument("what", choices=["gcs", "bq", "query", "all"], nargs="?", default="all")
    what = parser.parse_args().what
    if what in ("gcs", "all"):
        show_gcs()
    if what in ("bq", "all"):
        show_bq()
    if what in ("query", "all"):
        show_query()
    print()


if __name__ == "__main__":
    main()
