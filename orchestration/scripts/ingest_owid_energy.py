#!/usr/bin/env python3
"""
Ingestion batch OWID Energy → Parquet (bronze).
- Télécharge le CSV officiel
- Sélectionne les colonnes analytiques
- Gère les erreurs HTTP sans crash brutal
- Écrit un Parquet colonnaire prêt pour GCS / BigQuery
"""

from __future__ import annotations

import argparse
import sys
import tempfile
import time
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

OWID_URL = "https://nyc3.digitaloceanspaces.com/owid-public/data/energy/owid-energy-data.csv"

KEEP_COLUMNS = [
    "country",
    "year",
    "iso_code",
    "population",
    "electricity_demand",
    "electricity_generation",
    "per_capita_electricity",
    "primary_energy_consumption",
    "greenhouse_gas_emissions",
    "carbon_intensity_elec",
    "fossil_electricity",
    "fossil_share_elec",
    "renewables_electricity",
    "renewables_share_elec",
    "low_carbon_electricity",
    "low_carbon_share_elec",
    "coal_electricity",
    "coal_share_elec",
    "gas_electricity",
    "gas_share_elec",
    "oil_electricity",
    "oil_share_elec",
    "hydro_electricity",
    "hydro_share_elec",
    "nuclear_electricity",
    "nuclear_share_elec",
    "solar_electricity",
    "solar_share_elec",
    "wind_electricity",
    "wind_share_elec",
    "biofuel_electricity",
    "biofuel_share_elec",
    "other_renewable_electricity",
    "other_renewables_share_elec",
]


def download_csv(url: str, dest: Path, timeout: int = 180, attempts: int = 5) -> None:
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        req = Request(url, headers={"User-Agent": "rdc-energy-analytics/1.0"})
        try:
            with urlopen(req, timeout=timeout) as resp:
                if getattr(resp, "status", 200) >= 400:
                    raise HTTPError(url, resp.status, "bad status", resp.headers, None)
                expected = resp.headers.get("Content-Length")
                chunks: list[bytes] = []
                while True:
                    chunk = resp.read(1024 * 256)
                    if not chunk:
                        break
                    chunks.append(chunk)
                data = b"".join(chunks)
            if expected and len(data) != int(expected):
                raise IncompleteRead(data, int(expected) - len(data))
            dest.write_bytes(data)
            print(f"Downloaded {url} ({len(data)} bytes, attempt {attempt})")
            return
        except HTTPError as exc:
            last_exc = exc
            print(f"ERROR HTTP {exc.code} tentative {attempt}: {url}", file=sys.stderr)
        except (URLError, IncompleteRead, TimeoutError, OSError) as exc:
            last_exc = exc
            print(f"ERROR réseau tentative {attempt}: {exc}", file=sys.stderr)
        time.sleep(min(2 * attempt, 8))
    raise SystemExit(1) from last_exc


def transform(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, low_memory=False)
    missing = [c for c in KEEP_COLUMNS if c not in df.columns]
    if missing:
        print(f"WARN colonnes absentes (ignorées): {missing}", file=sys.stderr)
    cols = [c for c in KEEP_COLUMNS if c in df.columns]
    out = df[cols].copy()

    # Typage
    out["year"] = pd.to_numeric(out["year"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["country", "year"])
    out["year"] = out["year"].astype(int)

    numeric_cols = [c for c in cols if c not in ("country", "iso_code", "year")]
    for col in numeric_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out["iso_code"] = out["iso_code"].fillna("").astype(str)
    out["ingested_at"] = pd.Timestamp.now("UTC")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="OWID Energy → Parquet")
    parser.add_argument("--url", default=OWID_URL)
    parser.add_argument("--output", required=True, help="Chemin du fichier .parquet de sortie")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "owid-energy-data.csv"
        print(f"Downloading {args.url}")
        download_csv(args.url, csv_path)
        print(f"Transforming {csv_path} ({csv_path.stat().st_size} bytes)")
        df = transform(csv_path)
        print(f"Writing {len(df)} rows → {output}")
        df.to_parquet(output, index=False, engine="pyarrow")
        print("OK")


if __name__ == "__main__":
    main()
