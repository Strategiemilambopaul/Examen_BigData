"""
Convertit la clé JSON du compte de service en bloc TOML pour Streamlit Cloud.

Usage :
    python dashboard/make_secrets.py keys/sa-bigdata.json

Écrit .streamlit/secrets.toml (UTF-8). Le fichier produit contient un SECRET : il est ignoré par Git
(.streamlit/secrets.toml). Copier son contenu dans
Streamlit Cloud → App → Settings → Secrets, puis ne jamais le committer.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".streamlit" / "secrets.toml"


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage : python dashboard/make_secrets.py <cle_sa.json>")

    info = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    project = os.getenv("GCP_PROJECT_ID", info.get("project_id", ""))
    dataset = os.getenv("GCP_BQ_DATASET_DBT", "rdc_energy_dbt")

    # json.dumps produit des chaînes TOML valides (échappement de \n, guillemets)
    lines = [
        f"GCP_PROJECT_ID = {json.dumps(project)}",
        f"GCP_BQ_DATASET_DBT = {json.dumps(dataset)}",
        "",
        "[gcp_service_account]",
    ]
    lines += [f"{key} = {json.dumps(value)}" for key, value in info.items()]
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Secrets ecrits dans {OUTPUT} (ignore par Git).")


if __name__ == "__main__":
    main()
