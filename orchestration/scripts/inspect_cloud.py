"""
Inspection du Cloud depuis le terminal (sans console web ni gcloud).

Usage :
    python orchestration/scripts/inspect_cloud.py gcs      # Data Lake : objets du bucket GCS
    python orchestration/scripts/inspect_cloud.py bq       # Warehouse : tables, partition, clustering
    python orchestration/scripts/inspect_cloud.py query    # Requête de démo : production RDC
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
BUCKET = os.getenv("GCP_BUCKET_NAME", "rdc-energy-datalake-elie")
DATASETS = [
    os.getenv("GCP_BQ_DATASET_RAW", "rdc_energy_raw"),
    os.getenv("GCP_BQ_DATASET_DBT", "rdc_energy_dbt"),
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
    title("REQUÊTE DE DÉMO — production électrique de la RDC (TWh)")
    client = bigquery.Client(project=PROJECT)
    sql = f"""
        select year, round(electricity_generation_twh, 2) as production_twh,
               round(hydro_share_elec_pct, 1) as part_hydro_pct
        from `{PROJECT}.{DATASETS[1]}.fact_energy_yearly`
        where country_code = 'COD' and year between 2018 and 2023
        order by year
    """
    job = client.query(sql, location=LOCATION)
    rows = list(job.result())
    print(f"  {'Année':<8}{'Production (TWh)':>18}{'Part hydro (%)':>18}")
    for row in rows:
        print(f"  {row.year:<8}{row.production_twh:>18}{row.part_hydro_pct:>18}")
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
