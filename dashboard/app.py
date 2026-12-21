"""
RDC Energy Analytics — Dashboard décisionnel (Streamlit)
Capstone UPC 2026 — Big Data Analytics

Tuiles minimales (grille examen) :
1. Évolution temporelle — production / mix RDC vs pairs
2. Distribution catégorielle — mix par source d'énergie

Source privilégiée : marts dbt dans BigQuery.
Fallback local : data/owid_energy.parquet (après ingestion).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from google.cloud import bigquery
from google.oauth2 import service_account

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")



def _cloud_secrets() -> dict:
    """Secrets Streamlit Community Cloud (.streamlit/secrets.toml), vide en local."""
    try:
        return dict(st.secrets)
    except Exception:
        return {}


SECRETS = _cloud_secrets()
SA_INFO = dict(SECRETS["gcp_service_account"]) if "gcp_service_account" in SECRETS else None

PROJECT = SECRETS.get("GCP_PROJECT_ID") or os.getenv("GCP_PROJECT_ID", "project-0b3bad03-dba0-4bba-ac3")
DATASET = SECRETS.get("GCP_BQ_DATASET_DBT") or os.getenv("GCP_BQ_DATASET_DBT", "rdc_energy_dbt")
CREDS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", str(ROOT / "keys" / "sa-bigdata.json"))
creds_path = Path(CREDS)
if not creds_path.is_absolute():
    creds_path = (ROOT / creds_path).resolve()
if creds_path.exists():
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(creds_path)

AFRICA_ISO = [
    "COD", "COG", "AGO", "ZMB", "RWA", "UGA", "BDI", "TZA", "KEN", "ETH",
    "NGA", "GHA", "CIV", "SEN", "ZAF", "EGY", "MAR", "CMR", "GAB", "MOZ",
]
PEER_DEFAULT = ["COD", "AGO", "ZMB", "RWA", "KEN", "NGA", "ZAF"]
SOURCE_COLS = {
    "coal": ("coal_share_elec", "coal_electricity", "Fossil", "Charbon"),
    "gas": ("gas_share_elec", "gas_electricity", "Fossil", "Gaz naturel"),
    "oil": ("oil_share_elec", "oil_electricity", "Fossil", "Pétrole"),
    "hydro": ("hydro_share_elec", "hydro_electricity", "Renewable", "Hydroélectricité"),
    "nuclear": ("nuclear_share_elec", "nuclear_electricity", "Low-carbon", "Nucléaire"),
    "solar": ("solar_share_elec", "solar_electricity", "Renewable", "Solaire"),
    "wind": ("wind_share_elec", "wind_electricity", "Renewable", "Éolien"),
    "biofuel": ("biofuel_share_elec", "biofuel_electricity", "Renewable", "Biocarburants"),
    "other_renewable": (
        "other_renewables_share_elec",
        "other_renewable_electricity",
        "Renewable",
        "Autres renouvelables",
    ),
}

st.set_page_config(page_title="RDC Energy Analytics", layout="wide")


@st.cache_resource
def get_client() -> bigquery.Client:
    # Streamlit Cloud : clé du compte de service fournie via st.secrets
    if SA_INFO:
        creds = service_account.Credentials.from_service_account_info(SA_INFO)
        return bigquery.Client(project=PROJECT, credentials=creds)
    # Local : GOOGLE_APPLICATION_CREDENTIALS (keys/sa-bigdata.json)
    return bigquery.Client(project=PROJECT)


# Délais maximum : évite un chargement infini si BigQuery est injoignable
BQ_RETRY = bigquery.DEFAULT_RETRY.with_deadline(30)
BQ_TIMEOUT_S = 60
BQ_ERROR: str | None = None


@st.cache_data(ttl=600)
def run_query(sql: str) -> pd.DataFrame:
    job = get_client().query(sql, location="EU", retry=BQ_RETRY, timeout=BQ_TIMEOUT_S)
    job.result(timeout=BQ_TIMEOUT_S, retry=BQ_RETRY)
    return job.to_dataframe(create_bqstorage_client=False)


def fq(table: str) -> str:
    return f"`{PROJECT}.{DATASET}.{table}`"


@st.cache_data(ttl=600)
def load_local_parquet() -> pd.DataFrame | None:
    path = ROOT / "data" / "owid_energy.parquet"
    if not path.exists():
        return None
    df = pd.read_parquet(path)
    return df.rename(columns={"country": "country_name", "iso_code": "country_code"})


def bigquery_ready() -> bool:
    global BQ_ERROR
    key_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    has_local_key = bool(key_path) and Path(key_path).is_file()
    if not (SA_INFO or has_local_key):
        BQ_ERROR = (
            "aucune clé de compte de service trouvée. Sur Streamlit Cloud, ajoutez la section "
            "[gcp_service_account] dans Settings → Secrets (voir .streamlit/secrets.toml.example)."
        )
        return False
    try:
        run_query(f"select 1 as ok from {fq('fact_energy_yearly')} limit 1")
        return True
    except Exception as exc:  # affiché dans la page pour faciliter le diagnostic
        BQ_ERROR = f"{type(exc).__name__}: {str(exc)[:300]}"
        return False


def countries_from_local(df: pd.DataFrame) -> pd.DataFrame:
    sub = df[df["country_code"].isin(AFRICA_ISO)][["country_code", "country_name"]].drop_duplicates()
    return sub.sort_values("country_name")


def kpi_from_local(df: pd.DataFrame, codes: list[str], year_min: int, year_max: int) -> pd.DataFrame:
    out = df[
        df["country_code"].isin(codes)
        & df["year"].between(year_min, year_max)
    ].copy()
    return pd.DataFrame(
        {
            "country_code": out["country_code"],
            "year": out["year"],
            "electricity_generation_twh": out.get("electricity_generation"),
            "renewables_share_elec_pct": out.get("renewables_share_elec"),
            "fossil_share_elec_pct": out.get("fossil_share_elec"),
            "hydro_share_elec_pct": out.get("hydro_share_elec"),
            "greenhouse_gas_emissions": out.get("greenhouse_gas_emissions"),
            "carbon_intensity_elec": out.get("carbon_intensity_elec"),
        }
    )


def mix_from_local(df: pd.DataFrame, focus: str, year: int) -> pd.DataFrame:
    row = df[(df["country_code"] == focus) & (df["year"] == year)]
    if row.empty:
        return pd.DataFrame()
    rec = row.iloc[0]
    rows = []
    for source, (share_col, gen_col, family, label) in SOURCE_COLS.items():
        share = rec.get(share_col)
        gen = rec.get(gen_col)
        if pd.isna(share) and pd.isna(gen):
            continue
        rows.append(
            {
                "country_code": focus,
                "energy_source": source,
                "source_label_fr": label,
                "source_family": family,
                "share_elec_pct": share,
                "generation_twh": gen,
            }
        )
    return pd.DataFrame(rows).sort_values("share_elec_pct", ascending=False)


st.title("RDC Energy Analytics")
st.markdown(
    """
    **Problématique** — Suivre la transition énergétique de la République Démocratique du Congo
    face à ses pairs africains : production électrique, mix (hydro vs fossile), intensité carbone
    et émissions GES. Source : *Our World in Data – Energy*.
    """
)

use_bq = bigquery_ready()
local_df = load_local_parquet()

if use_bq:
    st.success("Source : BigQuery (marts dbt)")
    countries_df = run_query(
        f"""
        select country_code, country_name
        from {fq('dim_country')}
        where is_africa = true
        order by country_name
        """
    )
elif local_df is not None:
    st.info(
        "BigQuery indisponible — affichage local à partir de `data/owid_energy.parquet`. "
        "Pour la démo examen : Terraform + pipeline + dbt puis relancer le dashboard."
    )
    countries_df = countries_from_local(local_df)
else:
    if BQ_ERROR:
        st.error(f"Connexion BigQuery impossible — {BQ_ERROR}")
    st.error(
        "Aucune source de données. Lancez d'abord l'ingestion "
        "(`python orchestration/scripts/ingest_owid_energy.py --output data/owid_energy.parquet`) "
        "ou le pipeline Cloud."
    )
    st.stop()

available = countries_df["country_code"].tolist()
default_selection = [c for c in PEER_DEFAULT if c in available] or available[:5]

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    selected = st.multiselect(
        "Pays (Afrique)",
        options=available,
        default=default_selection,
        format_func=lambda c: f"{c} — {countries_df.set_index('country_code').loc[c, 'country_name']}",
    )
with col_f2:
    year_min, year_max = st.slider("Période", 1990, 2024, (2000, 2023))
with col_f3:
    focus = st.selectbox("Pays focus", options=selected or ["COD"], index=0)

if not selected:
    st.warning("Sélectionnez au moins un pays.")
    st.stop()

if use_bq:
    codes_sql = ", ".join(f"'{c}'" for c in selected)
    kpi = run_query(
        f"""
        select
          country_code,
          year,
          electricity_generation_twh,
          renewables_share_elec_pct,
          fossil_share_elec_pct,
          hydro_share_elec_pct,
          greenhouse_gas_emissions,
          carbon_intensity_elec
        from {fq('fact_energy_yearly')}
        where country_code in ({codes_sql})
          and year between {year_min} and {year_max}
        """
    )
else:
    kpi = kpi_from_local(local_df, selected, year_min, year_max)

latest_focus = (
    kpi[kpi["country_code"] == focus].sort_values("year").tail(1)
    if focus in set(kpi["country_code"].astype(str))
    else pd.DataFrame()
)

k1, k2, k3, k4 = st.columns(4)
if not latest_focus.empty:
    row = latest_focus.iloc[0]
    k1.metric(
        "Production élec. (TWh)",
        f"{row['electricity_generation_twh']:.2f}" if pd.notna(row["electricity_generation_twh"]) else "N/A",
    )
    k2.metric(
        "Part renouvelables (%)",
        f"{row['renewables_share_elec_pct']:.1f}" if pd.notna(row["renewables_share_elec_pct"]) else "N/A",
    )
    k3.metric(
        "Part hydro (%)",
        f"{row['hydro_share_elec_pct']:.1f}" if pd.notna(row["hydro_share_elec_pct"]) else "N/A",
    )
    k4.metric(
        "Émissions GES",
        f"{row['greenhouse_gas_emissions']:.2f}" if pd.notna(row["greenhouse_gas_emissions"]) else "N/A",
    )
else:
    st.info(f"Pas de KPI récent pour {focus} sur la période choisie.")

st.divider()

st.subheader("1. Évolution temporelle — production électrique (TWh)")
fig_time = px.line(
    kpi.sort_values("year"),
    x="year",
    y="electricity_generation_twh",
    color="country_code",
    markers=True,
    labels={
        "year": "Année",
        "electricity_generation_twh": "Production (TWh)",
        "country_code": "Pays",
    },
    title="Production électrique annuelle — RDC vs pairs africains",
)
fig_time.update_layout(legend_title_text="Pays", hovermode="x unified")
st.plotly_chart(fig_time, width="stretch")
st.caption(
    "Lecture métier : la trajectoire de la RDC (COD) se compare aux pairs régionaux. "
    "Un écart durable signale un déficit d'accès / capacité de production."
)

st.subheader("2. Distribution catégorielle — mix électrique par source")
max_year = int(kpi["year"].max()) if not kpi.empty else year_max
mix_year = st.slider(
    "Année du mix",
    min_value=year_min,
    max_value=year_max,
    value=min(year_max, max_year),
)

if use_bq:
    mix = run_query(
        f"""
        select
          country_code,
          energy_source,
          source_label_fr,
          source_family,
          share_elec_pct,
          generation_twh
        from {fq('fact_electricity_mix')}
        where country_code = '{focus}'
          and year = {mix_year}
          and share_elec_pct is not null
        order by share_elec_pct desc
        """
    )
else:
    mix = mix_from_local(local_df, focus, mix_year)

if mix.empty:
    st.warning(f"Aucun mix disponible pour {focus} en {mix_year}.")
else:
    fig_cat = px.bar(
        mix,
        x="source_label_fr",
        y="share_elec_pct",
        color="source_family",
        labels={
            "source_label_fr": "Source d'énergie",
            "share_elec_pct": "Part du mix électrique (%)",
            "source_family": "Famille",
        },
        title=f"Mix électrique de {focus} — {mix_year}",
    )
    fig_cat.update_layout(xaxis_title="Source", yaxis_title="Part (%)")
    st.plotly_chart(fig_cat, width="stretch")
    st.caption(
        "Pour la RDC, l'hydroélectricité domine souvent le mix : un actif stratégique "
        "pour une transition bas-carbone, à condition d'étendre l'accès et la capacité."
    )

with st.expander("Données brutes (faits annuels)"):
    st.dataframe(kpi.sort_values(["country_code", "year"]), width="stretch")
