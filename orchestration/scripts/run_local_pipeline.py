#!/usr/bin/env python3
"""
Pipeline local reproductible (sans UI Kestra) :
  ingest → GCS → BigQuery raw → dbt build

Prérequis :
  - .env renseigné + keys/sa-bigdata.json
  - terraform apply déjà exécuté
  - pip install -r orchestration/scripts/requirements.txt
  - dbt-bigquery installé
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))


def load_env() -> None:
    load_dotenv(ROOT / ".env")
    creds = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", str(ROOT / "keys" / "sa-bigdata.json"))
    creds_path = Path(creds)
    if not creds_path.is_absolute():
        creds_path = (ROOT / creds_path).resolve()
    if not creds_path.exists():
        raise SystemExit(
            f"Clé GCP introuvable: {creds_path}\n"
            "Placez le JSON du compte de service dans keys/sa-bigdata.json"
        )
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(creds_path)


def dbt_bin() -> str:
    candidate = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    if candidate.exists():
        return str(candidate)
    return "dbt"


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(cwd or ROOT))


def step_ingest() -> Path:
    import ingest_wb_education as ingest
    import load_parquet_to_bq as load

    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    parquet = data_dir / "wb_education.parquet"

    # Reuse CLI entrypoints
    sys.argv = ["ingest_wb_education.py", "--output", str(parquet)]
    ingest.main()

    bucket = os.getenv("GCP_BUCKET_NAME", "rdc-education-datalake-elie")
    project = os.getenv("GCP_PROJECT_ID", "project-0b3bad03-dba0-4bba-ac3")
    dataset = os.getenv("GCP_BQ_DATASET_RAW", "rdc_education_raw")

    sys.argv = [
        "load_parquet_to_bq.py",
        "--parquet",
        str(parquet),
        "--bucket",
        bucket,
        "--project",
        project,
        "--dataset",
        dataset,
        "--table",
        "wb_education",
    ]
    load.main()
    return parquet


def step_dbt() -> None:
    # Ensure profiles.yml exists
    profiles = ROOT / "dbt" / "profiles.yml"
    example = ROOT / "dbt" / "profiles.yml.example"
    if not profiles.exists():
        text = example.read_text(encoding="utf-8")
        keyfile = os.environ["GOOGLE_APPLICATION_CREDENTIALS"].replace("\\", "/")
        text = text.replace("../keys/sa-bigdata.json", keyfile)
        profiles.write_text(text, encoding="utf-8")
        print(f"Generated {profiles}")

    env = os.environ.copy()
    env.setdefault("GCP_PROJECT_ID", "project-0b3bad03-dba0-4bba-ac3")
    env.setdefault("GCP_BQ_DATASET_RAW", "rdc_education_raw")

    dbt = dbt_bin()
    run([dbt, "deps", "--profiles-dir", "."], cwd=ROOT / "dbt")
    run([dbt, "build", "--profiles-dir", "."], cwd=ROOT / "dbt")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", choices=["ingest", "dbt", "all"], default="all")
    args = parser.parse_args()

    load_env()

    if args.step in ("ingest", "all"):
        step_ingest()
    if args.step in ("dbt", "all"):
        step_dbt()
    print("Pipeline terminé avec succès.")


if __name__ == "__main__":
    main()
