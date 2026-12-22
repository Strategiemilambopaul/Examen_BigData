"""
RDC Education Analytics — Dashboard décisionnel (Streamlit)
Capstone UPC 2026 — Big Data Analytics

Onglets (grille examen : au moins une tuile temporelle et une catégorielle) :
0. Synthèse — tableau de bord du pays focus face aux références, sur tous les indicateurs
1. Évolution temporelle — un indicateur éducation, RDC vs pairs et références
2. Distribution catégorielle — scolarisation par niveau d'enseignement
3. Classement et carte — position du pays focus parmi les pairs et en Afrique
4. Données — couverture des séries et export CSV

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

st.set_page_config(page_title="RDC Education Analytics", page_icon="🎓", layout="wide")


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
# Couleurs : chaque pays garde sa couleur, quel que soit le graphique
# -----------------------------------------------------------------------------
FOCUS_COLOR = "#257de0"
PEER_PALETTE = ["#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OVERFLOW_COLOR = "#b5b5b5"
BENCH_COLORS = {"SSF": "#5f5f5f", "WLD": "#9a9a9a"}
MAP_SCALE = ["#d6e6f8", "#7fb2ea", "#257de0", "#0b3d7a"]  # séquentiel, une seule teinte
REFORM_YEAR = 2019  # gratuité de l'enseignement primaire en RDC


def color_map(selected: list[str], focus: str, names: dict) -> dict[str, str]:
    """Couleur par nom de pays : focus en bleu, pairs dans un ordre fixe, références en gris."""
    peers = [c for c in selected if c != focus and c not in BENCHMARKS]
    mapping = {names.get(focus, focus): FOCUS_COLOR}
    for i, code in enumerate(peers):
        mapping[names.get(code, code)] = PEER_PALETTE[i] if i < len(PEER_PALETTE) else OVERFLOW_COLOR
    for code, label in BENCHMARKS.items():
        mapping[label] = BENCH_COLORS[code]
    return mapping


def style_figure(fig, height: int = 440):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title_text=""),
        font=dict(size=13),
        plot_bgcolor="white",
    )
    fig.update_xaxes(showgrid=False, linecolor="#d0d0d0")
    fig.update_yaxes(gridcolor="#eeeeee", zeroline=False)
    return fig


def status(value: float, ref: float, higher_is_better: bool) -> str:
    better = value >= ref if higher_is_better else value <= ref
    return "🟢 Au-dessus" if better else "🔴 En dessous"


# -----------------------------------------------------------------------------
# Source de données
# -----------------------------------------------------------------------------
use_bq = bigquery_ready()
local_df = load_local_parquet()

if use_bq:
    source_label = "BigQuery (marts dbt)"
    countries_df = run_query(
        f"""
        select country_code, country_name
        from {fq('dim_country')}
        where is_africa = true and is_aggregate = false
        order by country_name
        """
    )
elif local_df is not None:
    source_label = "Parquet local (repli)"
    countries_df = (
        local_df[local_df["country_code"].isin(AFRICA_ISO)][["country_code", "country_name"]]
        .drop_duplicates("country_code")
        .sort_values("country_name")
    )
else:
    st.title("RDC Education Analytics")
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
# Filtres (barre latérale)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.header("Filtres")
    selected = st.multiselect(
        "Pays africains comparés",
        options=available,
        default=default_selection,
        format_func=lambda c: f"{names.get(c, c)} ({c})",
        help="Au-delà de 8 pays, les pays supplémentaires sont affichés en gris.",
    )
    focus_options = selected or [FOCUS]
    focus = st.selectbox(
        "Pays focus",
        options=focus_options,
        index=focus_options.index(FOCUS) if FOCUS in focus_options else 0,
        format_func=lambda c: names.get(c, c),
    )
    year_min, year_max = st.slider("Période", 1990, 2024, (2000, 2024))
    show_bench = st.toggle("Afficher Afrique subsaharienne et Monde", value=True)

    st.divider()
    if use_bq:
        st.success(f"Source : {source_label}", icon="✅")
    else:
        st.info(f"Source : {source_label}", icon="💾")
        if BQ_ERROR:
            with st.expander("Pourquoi pas BigQuery ?"):
                st.caption(BQ_ERROR)
    st.caption(
        "Banque mondiale — World Development Indicators / EdStats (CC BY 4.0). "
        "Les enquêtes éducation ne sont pas annuelles : chaque valeur affiche son année."
    )

# -----------------------------------------------------------------------------
# En-tête
# -----------------------------------------------------------------------------
st.title("🎓 RDC Education Analytics")
st.markdown(
    "Le système éducatif de la **République Démocratique du Congo** progresse-t-il aussi vite que "
    "celui de ses pairs africains ? Accès, achèvement, alphabétisation, encadrement et financement."
)

if not selected:
    st.warning("Sélectionnez au moins un pays dans la barre latérale.")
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
series_codes = selected + (list(BENCHMARKS) if show_bench else [])
colors = color_map(selected, focus, names)
focus_name = names.get(focus, focus)

# -----------------------------------------------------------------------------
# KPIs du pays focus (dernière valeur, écart à l'Afrique subsaharienne, tendance)
# -----------------------------------------------------------------------------
st.subheader(f"Indicateurs clés — {focus_name}")
kpi_cols = st.columns(len(KPI_CODES))
for col, code in zip(kpi_cols, KPI_CODES):
    label, _, _, unit, higher_is_better = INDICATORS[code]
    hist = data[(data["country_code"] == focus) & (data["indicator_code"] == code)].sort_values("year")
    ref = latest[(latest["country_code"] == "SSF") & (latest["indicator_code"] == code)]
    with col.container(border=True):
        if hist.empty:
            st.metric(KPI_SHORT[code], "N/A", help=label)
            st.caption("Aucune donnée sur la période")
            continue
        value, year = float(hist["value"].iloc[-1]), int(hist["year"].iloc[-1])
        delta = None
        if not ref.empty and focus != "SSF":
            delta = f"{value - float(ref['value'].iloc[0]):+.1f} vs Afr. subsah."
        st.metric(
            KPI_SHORT[code],
            fmt(value, unit),
            delta=delta,
            delta_color="normal" if higher_is_better else "inverse",
            help=f"{label} — dernière valeur publiée sur la période (les enquêtes ne sont pas annuelles).",
            chart_data=hist["value"].round(2).tolist() if len(hist) > 1 else None,
            chart_type="line",
        )
        st.caption(f"Donnée {year} · {len(hist)} année(s) publiée(s)")

tab_synth, tab_time, tab_levels, tab_rank, tab_data = st.tabs(
    ["📋 Synthèse", "📈 Évolution", "🏫 Niveaux d'enseignement", "🏆 Classement et carte", "🗂️ Données"]
)

# -----------------------------------------------------------------------------
# Onglet 0 — synthèse : pays focus vs références sur tous les indicateurs
# -----------------------------------------------------------------------------
with tab_synth:
    st.markdown(
        f"**{focus_name}** face à l'Afrique subsaharienne, au Monde et à la médiane des pays "
        f"sélectionnés — dernière valeur publiée jusqu'en {year_max}."
    )
    peers_only = [c for c in selected if c != focus]
    rows = []
    for code, (label, _, _, unit, hib) in INDICATORS.items():
        cell = latest[latest["indicator_code"] == code].set_index("country_code")
        if focus not in cell.index:
            continue
        v = float(cell.loc[focus, "value"])
        ssf = float(cell.loc["SSF", "value"]) if "SSF" in cell.index else None
        wld = float(cell.loc["WLD", "value"]) if "WLD" in cell.index else None
        peer_vals = cell.loc[cell.index.intersection(peers_only), "value"]
        rows.append(
            {
                "Indicateur": label,
                "Année": int(cell.loc[focus, "year"]),
                focus_name: v,
                "Afr. subsah.": ssf,
                "Monde": wld,
                "Médiane pairs": float(peer_vals.median()) if len(peer_vals) else None,
                "Écart vs Afr. subsah.": (v - ssf) if ssf is not None else None,
                "Position": status(v, ssf, hib) if ssf is not None else "—",
                "Sens": "↑ plus haut = mieux" if hib else "↓ plus bas = mieux",
            }
        )
    if not rows:
        st.warning("Aucune donnée pour le pays focus sur cette période.")
    else:
        synth = pd.DataFrame(rows)
        n_above = int(synth["Position"].str.startswith("🟢").sum())
        n_rated = int((synth["Position"] != "—").sum())
        st.metric(
            "Indicateurs où le pays focus fait mieux que l'Afrique subsaharienne",
            f"{n_above} / {n_rated}",
        )
        num = st.column_config.NumberColumn(format="%.1f")
        st.dataframe(
            synth,
            hide_index=True,
            width="stretch",
            column_config={
                "Année": st.column_config.NumberColumn(format="%d"),
                focus_name: num,
                "Afr. subsah.": num,
                "Monde": num,
                "Médiane pairs": num,
                "Écart vs Afr. subsah.": st.column_config.NumberColumn(format="%+.1f"),
            },
        )
        st.caption(
            "La colonne Position tient compte du sens de lecture : pour les élèves par enseignant "
            "ou les enfants non scolarisés, une valeur plus basse est meilleure."
        )

# -----------------------------------------------------------------------------
# Onglet 1 — évolution temporelle
# -----------------------------------------------------------------------------
indicator_options = [c for c in INDICATORS if c in set(data["indicator_code"])]
with tab_time:
    chosen = st.selectbox(
        "Indicateur",
        options=indicator_options,
        index=indicator_options.index("SE.PRM.CMPT.ZS") if "SE.PRM.CMPT.ZS" in indicator_options else 0,
        format_func=lambda c: INDICATORS[c][0],
        key="indicator",
    )
    series = data[(data["indicator_code"] == chosen) & data["country_code"].isin(series_codes)].sort_values("year")
    if series.empty:
        st.warning("Aucune donnée pour cet indicateur sur la période.")
    else:
        fig_time = px.line(
            series,
            x="year",
            y="value",
            color="country_name",
            color_discrete_map=colors,
            markers=True,
            labels={"year": "Année", "value": INDICATORS[chosen][0], "country_name": "Pays"},
            title=f"{INDICATORS[chosen][0]} — {focus_name} vs pairs africains",
        )
        fig_time.update_traces(connectgaps=True, line=dict(width=2), marker=dict(size=8))
        # Références en pointillés ; pays focus en trait épais, dessiné au premier plan
        for trace in fig_time.data:
            if trace.name in BENCHMARKS.values():
                trace.line.dash = "dot"
            if trace.name == focus_name:
                trace.line.width = 4
        fig_time.data = tuple(sorted(fig_time.data, key=lambda t: t.name == focus_name))
        if focus == FOCUS and year_min <= REFORM_YEAR <= year_max:
            fig_time.add_vline(x=REFORM_YEAR, line_dash="dash", line_color="#999999")
            fig_time.add_annotation(
                x=REFORM_YEAR, y=1, yref="paper", text="Gratuité du primaire (2019)",
                showarrow=False, xanchor="left", xshift=6, font=dict(color="#666666", size=12),
            )
        fig_time.update_layout(hovermode="x unified")
        st.plotly_chart(style_figure(fig_time, 480), width="stretch")

        # Variation du pays focus sur la période
        fs = series[series["country_code"] == focus]
        if len(fs) >= 2:
            first, last = fs.iloc[0], fs.iloc[-1]
            change = float(last["value"]) - float(first["value"])
            unit = INDICATORS[chosen][3]
            st.info(
                f"**{focus_name}** : {fmt(first['value'], unit)} en {int(first['year'])} → "
                f"{fmt(last['value'], unit)} en {int(last['year'])} ({change:+.1f})."
            )
    st.caption(
        "Les points marquent les années réellement publiées ; les segments relient des enquêtes "
        "parfois espacées de plusieurs années. En RDC, la gratuité de l'enseignement primaire (2019) "
        "se lit dans la hausse de la scolarisation et du nombre d'élèves par enseignant."
    )

# -----------------------------------------------------------------------------
# Onglet 2 — distribution catégorielle par niveau d'enseignement
# -----------------------------------------------------------------------------
with tab_levels:
    ref_year = st.slider(
        "Année de référence (dernière donnée disponible jusqu'à)", year_min, year_max, year_max
    )
    levels = latest_values(data[data["indicator_code"].isin(ENROLLMENT_BY_LEVEL)], ref_year)
    levels = levels[levels["country_code"].isin(series_codes)].sort_values(["level_order", "country_name"])
    if levels.empty:
        st.warning("Aucune donnée de scolarisation sur cette période.")
    else:
        levels["annee"] = levels["year"].astype(int).astype(str)
        country_order = [names.get(c, c) for c in series_codes]
        fig_cat = px.bar(
            levels,
            x="education_level",
            y="value",
            color="country_name",
            color_discrete_map=colors,
            category_orders={
                "education_level": ["Préprimaire", "Primaire", "Secondaire", "Supérieur"],
                "country_name": country_order,
            },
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
        fig_cat.update_layout(bargap=0.2, bargroupgap=0.08)
        fig_cat.add_hline(y=100, line_dash="dot", line_color="grey", annotation_text="100 %")
        st.plotly_chart(style_figure(fig_cat, 480), width="stretch")
        st.caption(
            "Un taux brut supérieur à 100 % traduit des élèves plus âgés que l'âge officiel "
            "(redoublements, rattrapage). L'entonnoir préprimaire → supérieur montre où les élèves décrochent."
        )

        # Taux de passage d'un niveau au suivant pour le pays focus
        fl = levels[levels["country_code"] == focus].set_index("education_level")["value"]
        steps = [("Primaire", "Secondaire"), ("Secondaire", "Supérieur")]
        cols = st.columns(len(steps))
        for col, (a, b) in zip(cols, steps):
            if a in fl.index and b in fl.index and fl[a] > 0:
                col.metric(
                    f"{focus_name} : ratio {b.lower()} / {a.lower()}",
                    f"{fl[b] / fl[a] * 100:.0f} %",
                    help="Taux brut du niveau supérieur rapporté à celui du niveau inférieur : "
                    "approximation de la rétention d'un niveau à l'autre.",
                )

# -----------------------------------------------------------------------------
# Onglet 3 — classement et carte
# -----------------------------------------------------------------------------
with tab_rank:
    chosen_rank = st.selectbox(
        "Indicateur",
        options=indicator_options,
        index=indicator_options.index(chosen) if chosen in indicator_options else 0,
        format_func=lambda c: INDICATORS[c][0],
        key="indicator_rank",
    )
    label, _, _, unit, higher_is_better = INDICATORS[chosen_rank]
    col_rank, col_map = st.columns([1, 1])

    with col_rank:
        rank = latest[(latest["indicator_code"] == chosen_rank) & latest["country_code"].isin(series_codes)].copy()
        if rank.empty:
            st.warning("Aucune valeur pour cet indicateur.")
        else:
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
                color_discrete_map={"Pays focus": FOCUS_COLOR, "Pairs": "#a9c6e8", "Référence": "#8a8a8a"},
                labels={"value": label, "country_name": "", "groupe": ""},
                title=f"Classement — {'plus haut = mieux' if higher_is_better else 'plus bas = mieux'}",
            )
            fig_rank.update_traces(textposition="outside", cliponaxis=False)
            # Meilleur pays en haut, quel que soit le groupe de couleur
            fig_rank.update_yaxes(categoryorder="total ascending" if higher_is_better else "total descending")
            fig_rank.update_xaxes(range=[0, rank["value"].max() * 1.3])
            st.plotly_chart(style_figure(fig_rank, max(360, 45 * len(rank) + 100)), width="stretch")

            ranked = rank[~rank["country_code"].isin(BENCHMARKS)].sort_values("value", ascending=not higher_is_better)
            if focus in set(ranked["country_code"]):
                pos = ranked["country_code"].tolist().index(focus) + 1
                st.caption(f"**{focus_name}** se classe **{pos}ᵉ sur {len(ranked)}** pays sélectionnés.")

    with col_map:
        # Carte : tous les pays africains, pas seulement la sélection
        if use_bq:
            africa = run_query(
                f"""
                select country_code, country_name, year, value
                from {fq('fact_education_indicator')}
                where is_africa = true and is_aggregate = false
                  and indicator_code = '{chosen_rank}'
                  and year between {year_min} and {year_max}
                """
            )
        else:
            africa = local_df[
                local_df["country_code"].isin(AFRICA_ISO)
                & (local_df["indicator_code"] == chosen_rank)
                & local_df["year"].between(year_min, year_max)
            ][["country_code", "country_name", "year", "value"]]
        africa = africa.sort_values("year").groupby("country_code", as_index=False).tail(1)
        if africa.empty:
            st.warning("Aucune donnée africaine pour cet indicateur.")
        else:
            africa["year"] = africa["year"].astype(int)
            fig_map = px.choropleth(
                africa,
                locations="country_code",
                color="value",
                hover_name="country_name",
                hover_data={"country_code": False, "year": True, "value": ":.1f"},
                color_continuous_scale=MAP_SCALE if higher_is_better else MAP_SCALE[::-1],
                scope="africa",
                labels={"value": unit, "year": "Année"},
                title=f"Afrique — dernière valeur ≤ {year_max}",
            )
            focus_row = africa[africa["country_code"] == focus]
            if not focus_row.empty:
                fig_map.add_scattergeo(
                    locations=[focus], text=[focus_name], mode="text",
                    textfont=dict(size=13, color="#191919"), showlegend=False, hoverinfo="skip",
                )
            fig_map.update_geos(
                showframe=False, showcoastlines=False, bgcolor="rgba(0,0,0,0)",
                showland=True, landcolor="#e6e6e6", showcountries=True, countrycolor="white",
            )
            fig_map.update_layout(height=520, margin=dict(l=0, r=0, t=60, b=0))
            st.plotly_chart(fig_map, width="stretch")
            st.caption(
                f"Couleur plus foncée = meilleure situation ; gris = aucune donnée. {len(africa)} pays africains ont publié "
                "au moins une valeur sur la période."
            )

# -----------------------------------------------------------------------------
# Onglet 4 — données : couverture et export
# -----------------------------------------------------------------------------
with tab_data:
    st.markdown(f"**Couverture des séries — {focus_name}** (années publiées par indicateur)")
    cov = data[data["country_code"] == focus]
    if cov.empty:
        st.warning("Aucune donnée pour le pays focus.")
    else:
        grid = (
            cov.assign(publie=1)
            .pivot_table(index="indicator_label_fr", columns="year", values="publie", aggfunc="max")
            .reindex(columns=range(year_min, year_max + 1))
        )
        fig_cov = px.imshow(
            grid.notna().astype(int),
            color_continuous_scale=[[0, "#f1f1f1"], [1, FOCUS_COLOR]],
            aspect="auto",
            labels={"x": "Année", "y": "", "color": "Publié"},
        )
        fig_cov.update_traces(xgap=2, ygap=2, hovertemplate="%{y}<br>%{x} : %{z}<extra></extra>")
        fig_cov.update_layout(coloraxis_showscale=False, height=40 * len(grid) + 80, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_cov, width="stretch")
        st.caption("Case bleue = valeur publiée par la Banque mondiale cette année-là.")

    detail = data[["country_code", "country_name", "year", "indicator_code", "indicator_label_fr", "value"]].sort_values(
        ["country_code", "indicator_code", "year"]
    )
    st.download_button(
        "⬇️ Télécharger les données filtrées (CSV)",
        detail.to_csv(index=False).encode("utf-8"),
        file_name=f"rdc_education_{year_min}_{year_max}.csv",
        mime="text/csv",
    )
    st.dataframe(detail, hide_index=True, width="stretch")
