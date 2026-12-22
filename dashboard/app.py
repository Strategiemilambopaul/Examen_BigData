"""
RDC Education Analytics — Dashboard décisionnel (Streamlit)
Capstone UPC 2026 — Big Data Analytics

Tuiles (grille examen : au moins une temporelle et une catégorielle) :
1. Évolution temporelle — un indicateur éducation, RDC vs pairs et références
2. Distribution catégorielle — scolarisation par niveau d'enseignement
3. Classement — position de la RDC parmi les pays sélectionnés

Source privilégiée : marts dbt dans BigQuery (fact_education_indicator).
Fallback local : data/wb_education.parquet (après ingestion).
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
# Streamlit Cloud expose chaque secret de premier niveau comme variable d'environnement :
# un ancien secret GCP_BQ_DATASET_DBT masquerait le dataset éducation. Sur le Cloud
# (clé fournie par st.secrets), seul le secret BQ_DATASET_DBT est donc pris en compte.
if SA_INFO:
    DATASET = SECRETS.get("BQ_DATASET_DBT", "rdc_education_dbt")
else:
    DATASET = os.getenv("GCP_BQ_DATASET_DBT", "rdc_education_dbt")
CREDS = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", str(ROOT / "keys" / "sa-bigdata.json"))
creds_path = Path(CREDS)
if not creds_path.is_absolute():
    creds_path = (ROOT / creds_path).resolve()
if creds_path.exists():
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(creds_path)

FOCUS = "COD"
PEER_DEFAULT = ["COD", "AGO", "ZMB", "RWA", "KEN", "NGA", "ZAF"]
BENCHMARKS = {"SSF": "Afrique subsaharienne", "WLD": "Monde"}
AFRICA_ISO = [
    "COD", "COG", "AGO", "ZMB", "RWA", "UGA", "BDI", "TZA", "KEN", "ETH", "SSD", "CAF",
    "CMR", "GAB", "NGA", "GHA", "CIV", "SEN", "ZAF", "EGY", "MAR", "DZA", "TUN", "MOZ",
    "MWI", "MDG", "MLI", "BFA", "NER", "TCD", "BEN", "TGO", "GIN", "LBR", "SLE", "BWA",
    "NAM", "LSO", "SWZ",
]

# Référentiel des indicateurs (miroir de dim_indicator, utilisé en mode local)
# code: (libellé, niveau, ordre du niveau, unité, plus haut = mieux)
INDICATORS = {
    "SE.PRE.ENRR": ("Scolarisation préprimaire (% brut)", "Préprimaire", 1, "%", True),
    "SE.PRM.ENRR": ("Scolarisation primaire (% brut)", "Primaire", 2, "%", True),
    "SE.SEC.ENRR": ("Scolarisation secondaire (% brut)", "Secondaire", 3, "%", True),
    "SE.TER.ENRR": ("Scolarisation supérieure (% brut)", "Supérieur", 4, "%", True),
    "SE.PRM.NENR": ("Scolarisation primaire (% net)", "Primaire", 2, "%", True),
    "SE.PRM.UNER.ZS": ("Enfants non scolarisés (% âge primaire)", "Primaire", 2, "%", False),
    "SE.PRM.CMPT.ZS": ("Taux d'achèvement du primaire (%)", "Primaire", 2, "%", True),
    "SE.SEC.CMPT.LO.ZS": ("Taux d'achèvement du secondaire inférieur (%)", "Secondaire", 3, "%", True),
    "SE.ADT.LITR.ZS": ("Alphabétisation des adultes 15+ (%)", "Tous niveaux", 5, "%", True),
    "SE.ADT.1524.LT.ZS": ("Alphabétisation des jeunes 15-24 (%)", "Tous niveaux", 5, "%", True),
    "SE.PRM.ENRL.TC.ZS": ("Élèves par enseignant (primaire)", "Primaire", 2, "élèves", False),
    "SE.XPD.TOTL.GD.ZS": ("Dépenses publiques d'éducation (% PIB)", "Tous niveaux", 5, "%", True),
    "SE.XPD.TOTL.GB.ZS": ("Dépenses d'éducation (% dépenses publiques)", "Tous niveaux", 5, "%", True),
    "SE.ENR.PRIM.FM.ZS": ("Indice de parité filles/garçons (primaire)", "Primaire", 2, "indice", True),
    "SE.ENR.SECO.FM.ZS": ("Indice de parité filles/garçons (secondaire)", "Secondaire", 3, "indice", True),
}
ENROLLMENT_BY_LEVEL = ["SE.PRE.ENRR", "SE.PRM.ENRR", "SE.SEC.ENRR", "SE.TER.ENRR"]
KPI_SHORT = {
    "SE.PRM.CMPT.ZS": "Achèvement primaire",
    "SE.SEC.ENRR": "Scol. secondaire",
    "SE.ADT.LITR.ZS": "Alphab. adultes",
    "SE.PRM.ENRL.TC.ZS": "Élèves par enseignant",
    "SE.XPD.TOTL.GD.ZS": "Dépenses éduc. / PIB",
}
KPI_CODES = list(KPI_SHORT)

st.set_page_config(page_title="RDC Education Analytics", layout="wide")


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
    path = ROOT / "data" / "wb_education.parquet"
    if not path.exists():
        return None
    return pd.read_parquet(path)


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
        run_query(f"select 1 as ok from {fq('fact_education_yearly')} limit 1")
        return True
    except Exception as exc:  # affiché dans la page pour faciliter le diagnostic
        BQ_ERROR = f"{type(exc).__name__}: {str(exc)[:300]}"
        return False


def with_metadata(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute libellé, niveau, unité et sens de lecture (mode local)."""
    meta = pd.DataFrame.from_dict(
        INDICATORS,
        orient="index",
        columns=["indicator_label_fr", "education_level", "level_order", "unit", "higher_is_better"],
    )
    return df.merge(meta, left_on="indicator_code", right_index=True, how="inner")


def latest_values(df: pd.DataFrame, max_year: int) -> pd.DataFrame:
    """Dernière valeur disponible (≤ max_year) par pays et indicateur.

    Les données éducation sont lacunaires (enquêtes non annuelles) : on compare
    donc la valeur la plus récente de chaque pays, en affichant son année.
    """
    sub = df[df["year"] <= max_year].sort_values("year")
    return sub.groupby(["country_code", "indicator_code"], as_index=False).tail(1)


def fmt(value: float, unit: str) -> str:
    if unit == "%":
        return f"{value:.1f} %"
    if unit == "indice":
        return f"{value:.2f}"
    return f"{value:.1f}"


# -----------------------------------------------------------------------------
# En-tête
# -----------------------------------------------------------------------------
st.title("RDC Education Analytics")
st.markdown(
    """
    **Problématique** — Le système éducatif de la République Démocratique du Congo progresse-t-il
    aussi vite que celui de ses pairs africains ? Accès (scolarisation par niveau), achèvement,
    alphabétisation, encadrement (élèves par enseignant) et financement public.
    Source : *Banque mondiale — World Development Indicators / EdStats* (CC BY 4.0).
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
        where is_africa = true and is_aggregate = false
        order by country_name
        """
    )
elif local_df is not None:
    st.info(
        "BigQuery indisponible — affichage local à partir de `data/wb_education.parquet`. "
        "Pour la démo examen : Terraform + pipeline + dbt puis relancer le dashboard."
    )
    countries_df = (
        local_df[local_df["country_code"].isin(AFRICA_ISO)][["country_code", "country_name"]]
        .drop_duplicates("country_code")
        .sort_values("country_name")
    )
else:
    if BQ_ERROR:
        st.error(f"Connexion BigQuery impossible — {BQ_ERROR}")
    st.error(
        "Aucune source de données. Lancez d'abord l'ingestion "
        "(`python orchestration/scripts/ingest_wb_education.py --output data/wb_education.parquet`) "
        "ou le pipeline Cloud."
    )
    st.stop()

names = dict(zip(countries_df["country_code"], countries_df["country_name"]))
names.update(BENCHMARKS)
available = countries_df["country_code"].tolist()
default_selection = [c for c in PEER_DEFAULT if c in available] or available[:5]

# -----------------------------------------------------------------------------
# Filtres
# -----------------------------------------------------------------------------
col_f1, col_f2, col_f3, col_f4 = st.columns([3, 2, 2, 2])
with col_f1:
    selected = st.multiselect(
        "Pays (Afrique)",
        options=available,
        default=default_selection,
        format_func=lambda c: f"{c} — {names.get(c, c)}",
    )
with col_f2:
    year_min, year_max = st.slider("Période", 1990, 2024, (2000, 2024))
with col_f3:
    focus = st.selectbox(
        "Pays focus",
        options=selected or [FOCUS],
        index=(selected or [FOCUS]).index(FOCUS) if FOCUS in (selected or [FOCUS]) else 0,
        format_func=lambda c: names.get(c, c),
    )
with col_f4:
    show_bench = st.checkbox("Références : Afrique subsaharienne et Monde", value=True)

if not selected:
    st.warning("Sélectionnez au moins un pays.")
    st.stop()

# Les références sont toujours chargées : elles servent aussi aux écarts des KPIs
codes = list(dict.fromkeys(selected + list(BENCHMARKS)))

if use_bq:
    codes_sql = ", ".join(f"'{c}'" for c in codes)
    data = run_query(
        f"""
        select
          country_code, year, indicator_code, indicator_label_fr,
          education_level, level_order, unit, higher_is_better, value
        from {fq('fact_education_indicator')}
        where country_code in ({codes_sql})
          and year between {year_min} and {year_max}
          and indicator_code != 'SP.POP.TOTL'
        """
    )
else:
    data = local_df[
        local_df["country_code"].isin(codes) & local_df["year"].between(year_min, year_max)
    ][["country_code", "year", "indicator_code", "value"]]
    data = with_metadata(data)

data["country_name"] = data["country_code"].map(names).fillna(data["country_code"])
latest = latest_values(data, year_max)

# -----------------------------------------------------------------------------
# KPIs du pays focus (dernière valeur disponible, écart à l'Afrique subsaharienne)
# -----------------------------------------------------------------------------
st.subheader(f"Indicateurs clés — {names.get(focus, focus)}")
kpi_cols = st.columns(len(KPI_CODES))
for col, code in zip(kpi_cols, KPI_CODES):
    label, _, _, unit, higher_is_better = INDICATORS[code]
    row = latest[(latest["country_code"] == focus) & (latest["indicator_code"] == code)]
    ref = latest[(latest["country_code"] == "SSF") & (latest["indicator_code"] == code)]
    if row.empty:
        col.metric(KPI_SHORT[code], "N/A")
        col.caption("Aucune donnée sur la période")
        continue
    value, year = float(row["value"].iloc[0]), int(row["year"].iloc[0])
    delta = None
    if not ref.empty and focus != "SSF":
        gap = value - float(ref["value"].iloc[0])
        delta = f"{gap:+.1f} vs Afr. subsah."
    col.metric(
        KPI_SHORT[code],
        fmt(value, unit),
        delta=delta,
        delta_color="normal" if higher_is_better else "inverse",
        help=f"{label} — dernière valeur publiée sur la période choisie (les enquêtes ne sont pas annuelles).",
    )
    col.caption(f"Donnée {year}")

st.divider()

# -----------------------------------------------------------------------------
# Tuile 1 — évolution temporelle
# -----------------------------------------------------------------------------
st.subheader("1. Évolution temporelle")
indicator_options = [c for c in INDICATORS if c in set(data["indicator_code"])]
chosen = st.selectbox(
    "Indicateur",
    options=indicator_options,
    index=indicator_options.index("SE.PRM.CMPT.ZS") if "SE.PRM.CMPT.ZS" in indicator_options else 0,
    format_func=lambda c: INDICATORS[c][0],
)
series_codes = selected + (list(BENCHMARKS) if show_bench else [])
series = data[(data["indicator_code"] == chosen) & data["country_code"].isin(series_codes)].sort_values("year")
fig_time = px.line(
    series,
    x="year",
    y="value",
    color="country_name",
    markers=True,
    labels={"year": "Année", "value": INDICATORS[chosen][0], "country_name": "Pays"},
    title=f"{INDICATORS[chosen][0]} — {names.get(focus, focus)} vs pairs africains",
)
fig_time.update_traces(connectgaps=True)
# Références (Afrique subsaharienne, Monde) en pointillés ; pays focus en trait épais
for trace in fig_time.data:
    if trace.name in BENCHMARKS.values():
        trace.line.dash = "dot"
    if trace.name == names.get(focus):
        trace.line.width = 4
fig_time.update_layout(legend_title_text="Pays", hovermode="x unified")
st.plotly_chart(fig_time, width="stretch")
st.caption(
    "Lecture métier : les points marquent les années réellement publiées ; les segments relient "
    "des enquêtes parfois espacées de plusieurs années. En RDC, la gratuité de l'enseignement "
    "primaire (2019) se lit dans la hausse de la scolarisation et du nombre d'élèves par enseignant."
)

# -----------------------------------------------------------------------------
# Tuile 2 — distribution catégorielle par niveau d'enseignement
# -----------------------------------------------------------------------------
st.subheader("2. Distribution catégorielle — scolarisation par niveau d'enseignement")
ref_year = st.slider("Année de référence (dernière donnée disponible jusqu'à)", year_min, year_max, year_max)
levels = latest_values(data[data["indicator_code"].isin(ENROLLMENT_BY_LEVEL)], ref_year)
levels = levels[levels["country_code"].isin(series_codes)].sort_values(["level_order", "country_name"])
if levels.empty:
    st.warning("Aucune donnée de scolarisation sur cette période.")
else:
    levels["annee"] = levels["year"].astype(int).astype(str)
    fig_cat = px.bar(
        levels,
        x="education_level",
        y="value",
        color="country_name",
        barmode="group",
        hover_data={"annee": True, "education_level": False},
        labels={
            "education_level": "Niveau d'enseignement",
            "value": "Taux brut de scolarisation (%)",
            "country_name": "Pays",
            "annee": "Année",
        },
        title=f"Taux brut de scolarisation par niveau — dernière valeur ≤ {ref_year}",
    )
    fig_cat.add_hline(y=100, line_dash="dot", line_color="grey", annotation_text="100 %")
    st.plotly_chart(fig_cat, width="stretch")
    st.caption(
        "Un taux brut supérieur à 100 % traduit des élèves plus âgés que l'âge officiel "
        "(redoublements, rattrapage). L'entonnoir préprimaire → supérieur montre où les élèves décrochent."
    )

# -----------------------------------------------------------------------------
# Tuile 3 — classement sur l'indicateur choisi
# -----------------------------------------------------------------------------
st.subheader("3. Classement — dernière valeur disponible")
rank = latest[(latest["indicator_code"] == chosen) & latest["country_code"].isin(series_codes)].copy()
if rank.empty:
    st.warning("Aucune valeur pour cet indicateur.")
else:
    higher_is_better = INDICATORS[chosen][4]
    rank = rank.sort_values("value", ascending=higher_is_better)
    rank["groupe"] = rank["country_code"].map(
        lambda c: "Pays focus" if c == focus else ("Référence" if c in BENCHMARKS else "Pairs")
    )
    rank["etiquette"] = rank.apply(lambda r: f"{fmt(r['value'], r['unit'])} ({int(r['year'])})", axis=1)
    fig_rank = px.bar(
        rank,
        x="value",
        y="country_name",
        orientation="h",
        color="groupe",
        text="etiquette",
        color_discrete_map={"Pays focus": "#0B5FA5", "Pairs": "#9DB9D5", "Référence": "#F2A541"},
        labels={"value": INDICATORS[chosen][0], "country_name": "", "groupe": ""},
        title=f"{INDICATORS[chosen][0]} — {'plus haut = mieux' if higher_is_better else 'plus bas = mieux'}",
    )
    fig_rank.update_traces(textposition="outside", cliponaxis=False)
    # Meilleur pays en haut, quel que soit le groupe de couleur
    fig_rank.update_yaxes(categoryorder="total ascending" if higher_is_better else "total descending")
    st.plotly_chart(fig_rank, width="stretch")

with st.expander("Données détaillées (format long)"):
    st.dataframe(
        data[["country_code", "country_name", "year", "indicator_code", "indicator_label_fr", "value"]]
        .sort_values(["country_code", "indicator_code", "year"]),
        width="stretch",
    )
