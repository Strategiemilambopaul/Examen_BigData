#!/usr/bin/env python3
"""
Ingestion batch Banque mondiale (WDI / EdStats) → Parquet (bronze).
- Interroge l'API publique api.worldbank.org (sans clé) indicateur par indicateur
- Joint les métadonnées pays (région, niveau de revenu, agrégat ou pays)
- Gère les erreurs HTTP / réseau avec relances (backoff) sans crash brutal
- Écrit un Parquet colonnaire au format long (pays × indicateur × année)
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import pandas as pd

API = "https://api.worldbank.org/v2"
YEAR_START, YEAR_END = 1990, 2024

# Indicateurs éducation retenus (code WDI → libellé court)
INDICATORS = {
    "SE.PRE.ENRR": "Scolarisation préprimaire (% brut)",
    "SE.PRM.ENRR": "Scolarisation primaire (% brut)",
    "SE.SEC.ENRR": "Scolarisation secondaire (% brut)",
    "SE.TER.ENRR": "Scolarisation supérieure (% brut)",
    "SE.PRM.NENR": "Scolarisation primaire (% net)",
    "SE.PRM.UNER.ZS": "Enfants non scolarisés (% âge primaire)",
    "SE.PRM.CMPT.ZS": "Taux d'achèvement du primaire (%)",
    "SE.SEC.CMPT.LO.ZS": "Taux d'achèvement du secondaire inférieur (%)",
    "SE.ADT.LITR.ZS": "Alphabétisation des adultes 15+ (%)",
    "SE.ADT.1524.LT.ZS": "Alphabétisation des jeunes 15-24 (%)",
    "SE.PRM.ENRL.TC.ZS": "Élèves par enseignant (primaire)",
    "SE.XPD.TOTL.GD.ZS": "Dépenses publiques d'éducation (% PIB)",
    "SE.XPD.TOTL.GB.ZS": "Dépenses d'éducation (% dépenses publiques)",
    "SE.ENR.PRIM.FM.ZS": "Indice de parité filles/garçons (primaire)",
    "SE.ENR.SECO.FM.ZS": "Indice de parité filles/garçons (secondaire)",
    "SP.POP.TOTL": "Population totale",
}

HEADERS = {"User-Agent": "rdc-education-analytics/1.0"}


def get_json(url: str, timeout: int = 120, attempts: int = 6) -> list:
    """GET JSON avec relances exponentielles (l'API WB est parfois lente / 502)."""
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urlopen(Request(url, headers=HEADERS), timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if isinstance(payload, list) and len(payload) == 1 and "message" in payload[0]:
                raise ValueError(f"API error: {payload[0]['message']}")
            return payload
        except HTTPError as exc:
            last_exc = exc
            print(f"ERROR HTTP {exc.code} tentative {attempt}: {url}", file=sys.stderr)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            last_exc = exc
            print(f"ERROR réseau tentative {attempt}: {exc}", file=sys.stderr)
        time.sleep(min(2**attempt, 30))
    raise SystemExit(f"Échec définitif après {attempts} tentatives : {url} ({last_exc})")


def fetch_all_pages(path: str, params: str) -> list[dict]:
    rows: list[dict] = []
    page, pages = 1, 1
    while page <= pages:
        meta, data = get_json(f"{API}/{path}?format=json&per_page=20000&page={page}&{params}")[:2]
        pages = int(meta.get("pages", 1))
        rows.extend(data or [])
        page += 1
    return rows


def fetch_countries() -> pd.DataFrame:
    rows = fetch_all_pages("country", "")
    out = pd.DataFrame(
        {
            "country_code": [r["id"] for r in rows],
            "region": [r["region"]["value"].strip() for r in rows],
            "income_group": [r["incomeLevel"]["value"].strip() for r in rows],
            "is_aggregate": [r["region"]["id"] == "NA" for r in rows],
        }
    )
    print(f"Pays / agrégats : {len(out)}")
    return out


def fetch_indicator(code: str) -> pd.DataFrame:
    rows = fetch_all_pages(f"country/all/indicator/{code}", f"date={YEAR_START}:{YEAR_END}")
    df = pd.DataFrame(
        {
            "country_code": [r["countryiso3code"] for r in rows],
            "country_name": [r["country"]["value"] for r in rows],
            "indicator_code": code,
            "indicator_name": [r["indicator"]["value"] for r in rows],
            "year": [r["date"] for r in rows],
            "value": [r["value"] for r in rows],
        }
    )
    df = df[df["value"].notna() & (df["country_code"] != "")]
    print(f"  {code:<20} {len(df):>6} valeurs")
    return df


def build_dataset() -> pd.DataFrame:
    countries = fetch_countries()
    print(f"Téléchargement de {len(INDICATORS)} indicateurs ({YEAR_START}-{YEAR_END})")
    with ThreadPoolExecutor(max_workers=4) as pool:
        frames = list(pool.map(fetch_indicator, INDICATORS))
    df = pd.concat(frames, ignore_index=True)

    df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["country_code", "year", "value"])
    df["year"] = df["year"].astype(int)

    df = df.merge(countries, on="country_code", how="left")
    df["is_aggregate"] = df["is_aggregate"].fillna(True).astype(bool)
    df["indicator_label_fr"] = df["indicator_code"].map(INDICATORS)
    df["ingested_at"] = pd.Timestamp.now("UTC")
    return df[
        [
            "country_code", "country_name", "region", "income_group", "is_aggregate",
            "indicator_code", "indicator_name", "indicator_label_fr", "year", "value",
            "ingested_at",
        ]
    ]


def main() -> None:
    # Console Windows (cp1252) : forcer l'UTF-8 pour les accents des logs
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Banque mondiale Éducation → Parquet")
    parser.add_argument("--output", required=True, help="Chemin du fichier .parquet de sortie")
    args = parser.parse_args()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    df = build_dataset()
    print(f"Writing {len(df)} rows → {output}")
    df.to_parquet(output, index=False, engine="pyarrow")
    print("OK")


if __name__ == "__main__":
    main()
