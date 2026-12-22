<div align="center">

# 🎓 RDC Education Analytics

### Plateforme de données *end-to-end* pour l'analyse du système éducatif de la République Démocratique du Congo

**Université Protestante au Congo (UPC) — Faculté des Sciences Informatiques (FASI)**
Capstone Big Data & Data Engineering — Examen pratique de fin de semestre 2026
Titulaire du cours : **Professeur Mukenze N.J.**

---

**Étude menée par**

| Membre | Promotion |
|--------|-----------|
| **Paul STRATEGIE** | M1 Data Science & IA |
| **Ivette KANKU** | M1 Data Science & IA |
| **David OWETESHE** | M1 Data Science & IA |

---

![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?logo=terraform&logoColor=white)
![Docker](https://img.shields.io/badge/Conteneurs-Docker_Compose-2496ED?logo=docker&logoColor=white)
![Kestra](https://img.shields.io/badge/Orchestration-Kestra-6B1FD3)
![GCS](https://img.shields.io/badge/Data_Lake-GCS_Parquet-4285F4?logo=googlecloud&logoColor=white)
![BigQuery](https://img.shields.io/badge/DWH-BigQuery-669DF6?logo=googlebigquery&logoColor=white)
![dbt](https://img.shields.io/badge/Transform-dbt-FF694B?logo=dbt&logoColor=white)
![Streamlit](https://img.shields.io/badge/BI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![CI](https://img.shields.io/badge/CI-GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

### 📊 [Accéder au dashboard en ligne](https://examenbigdata-nedu8nv5ins9xt59vkpcq6.streamlit.app/)

</div>

---

## 📑 Sommaire

1. [Résumé exécutif](#1-résumé-exécutif)
2. [Problématique métier et KPIs](#2-problématique-métier-et-kpis)
3. [Jeu de données](#3-jeu-de-données)
4. [Architecture technique](#4-architecture-technique)
5. [Choix technologiques et justifications](#5-choix-technologiques-et-justifications)
6. [Détail des couches](#6-détail-des-couches)
7. [Modélisation dimensionnelle (dbt)](#7-modélisation-dimensionnelle-dbt)
8. [Optimisation du Data Warehouse](#8-optimisation-du-data-warehouse)
9. [Qualité des données](#9-qualité-des-données)
10. [Dashboard décisionnel](#10-dashboard-décisionnel)
11. [Guide de reproduction pas à pas](#11-guide-de-reproduction-pas-à-pas)
12. [Automatisation (Makefile) et CI/CD](#12-automatisation-makefile-et-cicd)
13. [Sécurité et hygiène des secrets](#13-sécurité-et-hygiène-des-secrets)
14. [Arborescence du dépôt](#14-arborescence-du-dépôt)
15. [Correspondance avec la grille d'évaluation](#15-correspondance-avec-la-grille-dévaluation)
16. [Limites et perspectives](#16-limites-et-perspectives)
17. [Intégrité académique et attributions](#17-intégrité-académique-et-attributions)

---

## 1. Résumé exécutif

La RDC compte plus de 100 millions d'habitants, dont près de la moitié a moins de 15 ans. Depuis la rentrée 2019, la **gratuité de l'enseignement primaire public** a fait entrer des millions d'enfants supplémentaires à l'école. Reste à savoir si l'achèvement, l'encadrement et le financement suivent.

Ce projet construit une **plateforme de données de production, conforme à la Modern Data Stack**. Elle interroge automatiquement l'**API ouverte de la Banque mondiale** (16 indicateurs éducation, 1990-2024, tous les pays), stocke les données dans un **Data Lake GCS (Parquet)**, les charge dans un **Data Warehouse BigQuery partitionné et clusterisé**, les modélise en **schéma en étoile avec dbt** (38 tests qualité automatisés), puis les restitue dans un **dashboard Streamlit interactif**. Le dashboard compare la RDC à ses pairs africains et à deux références : l'Afrique subsaharienne et le monde.

Toute l'infrastructure est décrite en code (**Terraform**) et conteneurisée (**Docker Compose + Kestra**), et elle se reproduit depuis un clone vierge.

**Principaux constats (dernières données publiées) :**

| Indicateur | RDC | Afrique subsaharienne | Monde |
|------------|:---:|:---:|:---:|
| Taux d'achèvement du primaire | **75,7 %** (2023) — contre 32,7 % en 1999 | 69,0 % | 88,1 % |
| Scolarisation primaire (taux brut) | **116,2 %** (2024) | 96,6 % | 102,0 % |
| Scolarisation préprimaire (taux brut) | **6,9 %** (2020) | 28,1 % | 60,9 % |
| Scolarisation supérieure (taux brut) | **6,4 %** (2020) | 9,6 % | 43,8 % |
| Élèves par enseignant (primaire) | **39,3** (2024) — contre 30,9 en 2018 | 39,2 | 23,0 |
| Dépenses publiques d'éducation | **2,7 % du PIB** (2022) | 3,3 % | 3,6 % |

L'accès au primaire a fortement progressé, mais le préprimaire et le supérieur restent très en retard. Après la gratuité, le nombre d'élèves par enseignant est passé de 30,9 (2018) à 42,1 (2020) : le recrutement d'enseignants n'a pas suivi l'afflux d'élèves.

---

## 2. Problématique métier et KPIs

### 2.1 Problématique

> **Le système éducatif de la RDC progresse-t-il aussi vite que celui de ses pairs africains, et où se situent les goulots d'étranglement : l'accès, l'achèvement, l'encadrement ou le financement ?**

### 2.2 Questions analytiques

| # | Question | Visualisation associée |
|---|----------|------------------------|
| Q1 | Comment évoluent l'**achèvement du primaire**, la **scolarisation** et l'**encadrement** de la RDC face à l'Angola, la Zambie, le Rwanda, le Kenya, le Nigeria et l'Afrique du Sud ? | Tuile temporelle |
| Q2 | À quel **niveau d'enseignement** (préprimaire, primaire, secondaire, supérieur) les élèves décrochent-ils ? | Tuile catégorielle |
| Q3 | Où se classe la RDC parmi ses pairs, et quel écart la sépare de la moyenne subsaharienne ? | Classement + KPIs |

### 2.3 KPIs cibles

| KPI | Unité | Code Banque mondiale |
|-----|-------|----------------------|
| Taux d'achèvement du primaire | % | `SE.PRM.CMPT.ZS` |
| Taux brut de scolarisation (préprimaire, primaire, secondaire, supérieur) | % | `SE.PRE.ENRR`, `SE.PRM.ENRR`, `SE.SEC.ENRR`, `SE.TER.ENRR` |
| Alphabétisation des adultes (15 ans et plus) | % | `SE.ADT.LITR.ZS` |
| Élèves par enseignant (primaire) | élèves | `SE.PRM.ENRL.TC.ZS` |
| Dépenses publiques d'éducation | % du PIB | `SE.XPD.TOTL.GD.ZS` |
| Indice de parité filles/garçons (primaire, secondaire) | indice | `SE.ENR.PRIM.FM.ZS`, `SE.ENR.SECO.FM.ZS` |

> **Note méthodologique :** les statistiques éducatives proviennent d'enquêtes et de recensements scolaires **non annuels**. Les séries comportent donc des années manquantes. Le dashboard compare la **dernière valeur publiée** de chaque pays et affiche toujours son année.

---

## 3. Jeu de données

| Caractéristique | Valeur |
|-----------------|--------|
| **Nom** | Banque mondiale — World Development Indicators / EdStats (données de l'Institut de statistique de l'UNESCO) |
| **Source** | API publique <https://api.worldbank.org/v2> (sans clé, licence CC BY 4.0) |
| **Format source** | JSON (API REST paginée) |
| **Volume** | 85 541 observations (pays × indicateur × année), 16 indicateurs, 261 pays et agrégats |
| **Dimension temporelle** | `year` (1990 à 2024) |
| **Dimensions catégorielles** | pays (ISO3), région, groupe de revenu, indicateur, thème, niveau d'enseignement |
| **Variables quantitatives** | taux de scolarisation et d'achèvement, alphabétisation, élèves par enseignant, dépenses, parité, population |
| **Périmètre analysé** | tous les pays dans le warehouse ; dashboard centré sur les 39 pays africains du référentiel (`africa_iso_codes` dans `dbt_project.yml`), focus sur `COD` (RDC), références `SSF` (Afrique subsaharienne) et `WLD` (Monde) |

✅ **Conformité à la règle d'exclusion :** le projet **n'utilise pas** le jeu de données NYC TLC Taxi.

✅ **Pourquoi ce dataset ?** Il croise une dimension temporelle de 35 ans, plusieurs axes catégoriels (pays, région, revenu, niveau d'enseignement, thème) et 16 mesures quantitatives, ce qui en fait un support idéal pour une modélisation multidimensionnelle. Il correspond aussi à un **cas d'usage stratégique pour la RDC (éducation)**. L'API publique permet enfin une ingestion entièrement automatisée et rejouable.

---

## 4. Architecture technique

### 4.1 Schéma global

```mermaid
flowchart LR
    subgraph SRC["🌍 Source"]
        WB["API Banque mondiale<br/>JSON (16 indicateurs)"]
    end

    subgraph IAC["🏗️ Couche 1 — IaC & Environnement"]
        TF["Terraform"]
        DC["Docker Compose<br/>Kestra + Postgres"]
    end

    subgraph ORCH["⚙️ Couche 2 — Ingestion & Orchestration"]
        K1["Flow 01<br/>ingest_wb_education"]
        K2["Flow 02<br/>dbt_transform"]
        K3["Flow 03<br/>pipeline_e2e"]
    end

    subgraph LAKE["🪣 Couche 3 — Data Lake (Bronze)"]
        GCS["GCS<br/>bronze/education/*.parquet"]
    end

    subgraph DWH["🏛️ Couche 4 — Data Warehouse"]
        RAW["BigQuery<br/>rdc_education_raw.wb_education<br/>partition year · cluster country_code"]
        MARTS["BigQuery<br/>rdc_education_dbt<br/>faits + dimensions"]
    end

    subgraph AE["🧱 Couche 5 — Analytics Engineering"]
        DBT["dbt<br/>staging → marts<br/>+ tests"]
    end

    subgraph BI["📊 Couche 6 — Restitution"]
        ST["Streamlit<br/>Dashboard"]
    end

    WB --> K1
    K3 --> K1
    K3 --> K2
    K1 -->|Parquet| GCS
    GCS -->|LoadFromGcs| RAW
    K2 --> DBT
    RAW --> DBT
    DBT --> MARTS
    MARTS --> ST
    TF -.provisionne.-> GCS
    TF -.provisionne.-> RAW
    TF -.provisionne.-> MARTS
    DC -.héberge.-> ORCH
```

### 4.2 Flux de données

```text
API Banque mondiale (JSON) ──► Python (pandas/pyarrow) ──► Parquet ──► GCS (Bronze)
                                                                 │
                                                                 ▼
             BigQuery rdc_education_raw.wb_education  (RANGE partition year, cluster country_code/indicator_code)
                                                                 │
                                                                 ▼  dbt
                stg_wb_education ──► dim_country · dim_date · dim_indicator
                                 ──► fact_education_yearly · fact_education_indicator   (Silver / Gold)
                                                      │
                                                      ▼
                                          Dashboard Streamlit (Plotly)
```

Pour plus de détails, voir [`docs/architecture.md`](docs/architecture.md), [`docs/cadrage.md`](docs/cadrage.md) et [`docs/lineage.md`](docs/lineage.md).

---

## 5. Choix technologiques et justifications

| Couche | Outil retenu | Alternatives envisagées | Justification |
|--------|--------------|-------------------------|---------------|
| IaC | **Terraform** (provider `google`) | Console GCP, gcloud CLI | Déclaratif, versionné, reproductible, avec un `destroy` propre. C'est le standard du marché. |
| Conteneurisation | **Docker Compose** | Installation native | Environnement identique sur toutes les machines, démarrage en une commande. |
| Orchestration | **Kestra** | Airflow, Mage | DAGs en YAML déclaratif, UI intégrée, retries natifs, plugins GCP et dbt prêts à l'emploi, plus léger qu'Airflow. |
| Mode d'ingestion | **Batch** | Streaming (Kafka) | Les statistiques éducatives sont publiées une à deux fois par an : le streaming n'apporterait aucune valeur métier. |
| Data Lake | **Google Cloud Storage + Parquet** | S3, JSON brut | Format colonnaire compressé (0,8 Mo pour 85 541 lignes), schéma typé, lecture native par BigQuery. |
| Data Warehouse | **BigQuery** | Snowflake | Serverless, sans administration, partitionnement et clustering natifs, offre gratuite généreuse. |
| Transformations | **dbt** (+ `dbt_utils`) | SQL ad hoc, Spark | SQL modulaire, tests intégrés, documentation et lignage générés automatiquement. |
| BI | **Streamlit + Plotly** | Looker Studio, Metabase | Dashboard en code (versionné dans Git), filtres interactifs, déployable sur Streamlit Cloud. |
| CI/CD | **GitHub Actions** | — | Validation automatique de la structure du projet dbt (`dbt parse`) à chaque push. |

---

## 6. Détail des couches

### Couche 1 — Infrastructure as Code & environnement

| Fichier | Rôle |
|---------|------|
| [`terraform/main.tf`](terraform/main.tf) | Bucket GCS (versioning + règle de cycle de vie) et deux datasets BigQuery (`raw`, `dbt`) |
| [`terraform/variables.tf`](terraform/variables.tf) | Paramètres (projet, région, noms des ressources) |
| [`terraform/outputs.tf`](terraform/outputs.tf) | Noms des ressources créées |
| [`docker-compose.yml`](docker-compose.yml) | Kestra (`v1.1-no-plugins`) + PostgreSQL (backend Kestra) |
| [`orchestration/docker/ingest.Dockerfile`](orchestration/docker/ingest.Dockerfile) | Image d'ingestion `rdc-education-ingest:1.0` (pandas, pyarrow) |

### Couche 2 — Ingestion & orchestration (Kestra)

| Flow | Description | Planification |
|------|-------------|---------------|
| [`01_ingest_wb_education`](orchestration/flows/01_ingest_wb_education.yaml) | Appels API Banque mondiale (relances avec backoff) → Parquet → upload GCS → `LoadFromGcs` → table raw partitionnée | Trigger défini (tous les jours à 06h00), désactivé par défaut |
| [`02_dbt_transform`](orchestration/flows/02_dbt_transform.yaml) | `dbt deps` + `dbt build` (run + tests) dans un conteneur | À la demande / via le flow 03 |
| [`03_pipeline_e2e`](orchestration/flows/03_pipeline_e2e.yaml) | Orchestration de bout en bout : sous-flows 01 → 02 | Trigger défini (chaque lundi à 07h00), désactivé par défaut |

> **Planification :** les triggers `Schedule` sont déclarés dans les flows avec `disabled: true`, pour ne pas consommer de ressources GCP en dehors des démonstrations. Les flows se lancent à la demande depuis l'interface Kestra (**Execute**). Pour activer la planification, passer `disabled` à `false` dans le flow concerné.

**Robustesse :**
- **Idempotence :** chaque exécution écrase l'objet GCS et recharge BigQuery en `WRITE_TRUNCATE`. Relancer le pipeline donne toujours le même état final, sans doublons.
- **Retries :** les tâches d'ingestion et dbt ont une politique de `retry` configurée, et chaque appel à l'API Banque mondiale est relancé jusqu'à 6 fois avec un délai croissant (l'API est parfois lente).
- **Alternative sans Docker :** [`run_local_pipeline.py`](orchestration/scripts/run_local_pipeline.py) exécute exactement la même chaîne (`--step ingest | dbt | all`).

### Couche 3 — Data Lake (Bronze)

- Bucket : `rdc-education-datalake-elie`
- Objet : `bronze/education/wb_education.parquet` (format long : pays × indicateur × année)
- Format : **Apache Parquet** (colonnaire, compressé, typé)

### Couche 4 — Data Warehouse

- `rdc_education_raw` : données brutes chargées depuis GCS (couche Bronze dans le DWH)
- `rdc_education_dbt` : vue de staging (Silver) et tables de faits et de dimensions (Gold)

### Couche 5 — Analytics Engineering

Voir les sections [7](#7-modélisation-dimensionnelle-dbt) et [9](#9-qualité-des-données).

### Couche 6 — Restitution

Voir la section [10](#10-dashboard-décisionnel).

---

## 7. Modélisation dimensionnelle (dbt)

### 7.1 Schéma en étoile

```mermaid
erDiagram
    DIM_COUNTRY ||--o{ FACT_EDUCATION_YEARLY : "country_code"
    DIM_DATE ||--o{ FACT_EDUCATION_YEARLY : "year"
    DIM_COUNTRY ||--o{ FACT_EDUCATION_INDICATOR : "country_code"
    DIM_DATE ||--o{ FACT_EDUCATION_INDICATOR : "year"
    DIM_INDICATOR ||--o{ FACT_EDUCATION_INDICATOR : "indicator_code"

    DIM_COUNTRY {
        string country_code PK
        string country_name
        string region
        string income_group
        bool is_aggregate
        bool is_africa
        bool is_rdc
        bool is_peer_group
        bool is_benchmark
    }
    DIM_DATE {
        int date_year PK
        string year_label
        string decade_bucket
        string policy_period
    }
    DIM_INDICATOR {
        string indicator_code PK
        string indicator_label_fr
        string theme
        string education_level
        string unit
        bool higher_is_better
    }
    FACT_EDUCATION_YEARLY {
        string country_year_sk PK
        string country_code FK
        int year FK
        float primary_completion_pct
        float primary_gross_enrollment_pct
        float secondary_gross_enrollment_pct
        float adult_literacy_pct
        float pupil_teacher_ratio_primary
        float education_spending_gdp_pct
        bool is_rdc
    }
    FACT_EDUCATION_INDICATOR {
        string edu_sk PK
        string country_code FK
        int year FK
        string indicator_code FK
        float value
    }
```

### 7.2 Modèles

| Couche | Modèle | Matérialisation | Lignes | Description |
|--------|--------|-----------------|-------:|-------------|
| Staging | `stg_wb_education` | view | — | Typage, nettoyage et clé de substitution (grain pays × indicateur × année) |
| Marts | `dim_country` | table | 261 | Pays et agrégats Banque mondiale : région, groupe de revenu, indicateurs Afrique / RDC / pairs / référence |
| Marts | `dim_date` | table | 35 | Années, décennies et période de politique éducative (OMD 2000-2015, ODD 4 2016-2030) |
| Marts | `dim_indicator` | table | 16 | Référentiel des indicateurs : thème (Accès, Achèvement, Alphabétisation, Ressources, Financement, Équité, Contexte), niveau d'enseignement, unité, sens de lecture |
| Marts | `fact_education_yearly` | table partitionnée | 9 135 | Un KPI par colonne (format large, pays × année, depuis 1990) |
| Marts | `fact_education_indicator` | table partitionnée | 85 541 | Indicateurs au format long (pays × indicateur × année), enrichis des dimensions |

### 7.3 Lignage

```text
source: rdc_education_raw.wb_education
              │
              ▼
       stg_wb_education
              │
   ┌──────────┼──────────┬───────────────┐
   ▼          ▼          ▼               │
dim_country dim_date dim_indicator       │
   │          │          │               │
   └──────────┴──────────┴───────────────┤
                                         ▼
              fact_education_yearly · fact_education_indicator
```

Pour générer le graphe de lignage interactif :

```bash
cd dbt
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

---

## 8. Optimisation du Data Warehouse

| Table | Partitionnement | Clustering | Justification |
|-------|-----------------|------------|---------------|
| `rdc_education_raw.wb_education` | `RANGE_BUCKET(year)` | `country_code`, `indicator_code` | Les requêtes de staging filtrent par période, par pays et par indicateur. |
| `fact_education_yearly` | `RANGE_BUCKET(year)` | `country_code`, `is_rdc` | Les analyses filtrent une fenêtre d'années et la comparaison RDC vs pairs. |
| `fact_education_indicator` | `RANGE_BUCKET(year)` | `country_code`, `indicator_code` | Le dashboard lit une liste de pays, une fenêtre d'années et un ou plusieurs indicateurs. |

**Pourquoi c'est efficace :**
- **Partitionnement par entier (`year`)** : la dimension temporelle du dataset est annuelle, donc le partitionnement par plage d'entiers est plus adapté qu'un partitionnement par date. Un filtre `WHERE year BETWEEN …` élimine les partitions hors période (*partition pruning*), ce qui réduit les octets scannés, donc le coût et la latence.
- **Clustering** : les colonnes de clustering suivent l'ordre des filtres du dashboard (pays d'abord, puis indicateur ou RDC). BigQuery ne lit que les blocs concernés.
- **Mesure :** la requête de démonstration ([`inspect_cloud.py query`](orchestration/scripts/inspect_cloud.py)) sur la RDC de 2015 à 2024 ne scanne que **82 Ko**.

---

## 9. Qualité des données

Les tests sont déclarés dans [`dbt/models/staging/schema.yml`](dbt/models/staging/schema.yml) et [`dbt/models/marts/schema.yml`](dbt/models/marts/schema.yml), et s'exécutent avec `dbt build` ou `dbt test`.

| Type de test | Appliqué sur |
|--------------|--------------|
| `unique` | clés de dimension (`country_code`, `date_year`, `indicator_code`) et clés de substitution (`edu_sk`, `country_year_sk`) |
| `not_null` | clés primaires, clés étrangères, valeurs des indicateurs |
| `relationships` | faits → `dim_country`, `dim_date`, `dim_indicator` (intégrité référentielle) |
| `accepted_values` | `theme` (7 thèmes), `education_level` (5 niveaux), `policy_period` (3 périodes) |
| Test personnalisé | [`assert_rdc_has_recent_data`](dbt/tests/assert_rdc_has_recent_data.sql) : la RDC doit avoir des données depuis 2015 |
| Test personnalisé | [`assert_indicator_values_in_range`](dbt/tests/assert_indicator_values_in_range.sql) : aucune valeur négative ni taux aberrant (> 300 %) |

**Résultat de `dbt build` :** 6 modèles et 32 tests de données, soit **38 nœuds en `PASS`, 0 erreur**.

---

## 10. Dashboard décisionnel

Code source : [`dashboard/app.py`](dashboard/app.py) (Streamlit + Plotly).

| Élément | Type | Question métier |
|-------|------|-----------------|
| **KPIs du pays focus** | Indicateurs clés + mini-courbes | Achèvement du primaire, scolarisation secondaire, alphabétisation, élèves par enseignant, dépenses / PIB : dernière valeur, écart à l'Afrique subsaharienne et tendance |
| **Onglet Synthèse** | Tableau de bord | Sur les 15 indicateurs, le pays focus fait-il mieux ou moins bien que l'Afrique subsaharienne, le Monde et la médiane des pairs ? |
| **Onglet Évolution** | Temporelle (courbes) | Comment l'indicateur choisi évolue-t-il pour la RDC, ses pairs et les références ? (repère : gratuité du primaire, 2019) |
| **Onglet Niveaux d'enseignement** | Catégorielle (barres groupées) | À quel niveau (préprimaire → supérieur) les élèves décrochent-ils ? Ratios de passage primaire → secondaire → supérieur |
| **Onglet Classement et carte** | Catégorielle (barres horizontales) + carte | Où se classe la RDC parmi ses pairs, et parmi les 39 pays africains du référentiel ? |
| **Onglet Données** | Couverture + export | Quelles années sont réellement publiées par indicateur ? Export CSV des données filtrées |

**Filtres interactifs (barre latérale) :** pays africains comparés, pays focus, période (curseur d'années), affichage des références (Afrique subsaharienne, Monde) ; dans les onglets, indicateur et année de référence. Chaque pays garde la même couleur dans tous les graphiques.

**Source de données :** les marts dbt dans BigQuery, avec un repli automatique sur le Parquet local (`data/wb_education.parquet`) si BigQuery n'est pas joignable.

**Dashboard en ligne :** <https://examenbigdata-nedu8nv5ins9xt59vkpcq6.streamlit.app/>

**Lancement local :**

```bash
make dashboard
# ou
streamlit run dashboard/app.py
```

Ouvrir ensuite <http://localhost:8501>.

### 10.1 Déploiement public sur Streamlit Community Cloud

Le dashboard lit ses identifiants BigQuery de deux façons :

- **en local**, depuis `GOOGLE_APPLICATION_CREDENTIALS` (`.env` → `keys/sa-bigdata.json`) ;
- **sur Streamlit Cloud**, depuis `st.secrets["gcp_service_account"]`. La clé n'est jamais dans le dépôt.

**Étapes :**

1. Générer le bloc de secrets à partir de la clé du compte de service :
   ```bash
   python dashboard/make_secrets.py keys/sa-bigdata.json
   ```
   Le script écrit `.streamlit/secrets.toml`, qui est **ignoré par Git**. Le modèle sans secret est [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example).
2. Aller sur <https://share.streamlit.io>, se connecter avec GitHub, puis cliquer sur **Create app**.
3. Renseigner : dépôt `Strategiemilambopaul/Examen_BigData`, branche `main`, fichier principal `dashboard/app.py`.
4. Dans **Advanced settings → Secrets**, coller le contenu de `.streamlit/secrets.toml`, puis cliquer sur **Deploy**.

Les dépendances sont lues dans [`dashboard/requirements.txt`](dashboard/requirements.txt), et le thème dans [`.streamlit/config.toml`](.streamlit/config.toml).

> 🔐 Bonne pratique : pour l'application publique, utilisez un compte de service **en lecture seule** (*BigQuery Data Viewer* + *BigQuery Job User*) plutôt que le compte d'administration du pipeline.

---

## 11. Guide de reproduction pas à pas

### 11.1 Prérequis

| Outil | Version | Rôle |
|-------|---------|------|
| Git | — | Cloner le dépôt |
| Python | ≥ 3.11 | Ingestion, dbt, dashboard |
| Terraform | ≥ 1.5 | Provisionnement GCP |
| Docker Desktop | récent | Kestra (option B) |
| GNU Make | optionnel | Raccourcis du `Makefile` |
| Compte GCP | — | Projet avec facturation ou offre gratuite |

**Compte de service GCP** avec les rôles : *Storage Admin*, *BigQuery Data Editor* et *BigQuery Job User* (ou *BigQuery Admin*).
Télécharger sa clé JSON. **Elle ne doit jamais être commitée.**

### 11.2 Étape 1 — Cloner le dépôt

```bash
git clone https://github.com/Strategiemilambopaul/Examen_BigData.git
cd Examen_BigData
```

### 11.3 Étape 2 — Configurer l'environnement et les secrets

```bash
# Variables d'environnement
cp .env.example .env

# Clé du compte de service (hors Git)
#   → copier votre fichier JSON vers keys/sa-bigdata.json

# Terraform
cp terraform/terraform.tfvars.example terraform/terraform.tfvars

# Profil dbt
cp dbt/profiles.yml.example dbt/profiles.yml
```

> ⚠️ **Si vous utilisez votre propre projet GCP**, adaptez `GCP_PROJECT_ID` et `GCP_BUCKET_NAME` dans `.env`, ainsi que `project` et `gcs_bucket_name` dans `terraform/terraform.tfvars`. Les noms de bucket GCS sont **uniques au niveau mondial**.

### 11.4 Étape 3 — Installer l'environnement Python

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 11.5 Étape 4 — Provisionner le Cloud avec Terraform

```bash
cd terraform
terraform init
terraform plan
terraform apply
cd ..
```

Ressources créées :

| Ressource | Nom |
|-----------|-----|
| Bucket GCS | `rdc-education-datalake-elie` |
| Dataset BigQuery (raw) | `rdc_education_raw` |
| Dataset BigQuery (marts) | `rdc_education_dbt` |

### 11.6 Étape 5 — Exécuter le pipeline

**Option A : pipeline local (le plus simple pour un test sur clone vierge)**

```bash
python orchestration/scripts/run_local_pipeline.py --step all
```

Cette commande interroge l'API Banque mondiale, convertit les données en Parquet, les envoie sur GCS, les charge dans BigQuery, puis lance `dbt build`.

**Option B : orchestration Kestra (mode production)**

```bash
# 1. Préparer les plugins Kestra 1.1.x → voir kestra-plugins/README.md
# 2. Construire l'image d'ingestion et démarrer Kestra
docker build -t rdc-education-ingest:1.0 -f orchestration/docker/ingest.Dockerfile orchestration/docker
docker compose up -d
```

1. Ouvrir l'UI Kestra : <http://localhost:8080> (identifiants définis dans `docker-compose.yml`)
2. Configurer les KV Store (projet, bucket, clé GCP) → [`config/kestra_setup.md`](config/kestra_setup.md)
3. Importer les flows de `orchestration/flows/`
4. Déposer les fichiers dbt dans le namespace `rdc.education`
5. Exécuter le flow **`03_pipeline_e2e`**

> Les plugins GCP, dbt et Python doivent être épinglés en **1.1.x** : `LATEST` pointe vers des plugins 2.x incompatibles avec l'image `kestra/kestra:v1.1-no-plugins`.

### 11.7 Étape 6 — Vérifier les transformations dbt

```bash
cd dbt
dbt deps --profiles-dir .
dbt build --profiles-dir .      # run + tests
cd ..
```

Résultat attendu : tous les modèles en `SUCCESS` et tous les tests en `PASS`.

### 11.8 Étape 7 — Lancer le dashboard

```bash
streamlit run dashboard/app.py
```

→ <http://localhost:8501>

La version en ligne est accessible ici : <https://examenbigdata-nedu8nv5ins9xt59vkpcq6.streamlit.app/> (déployée sur Streamlit Community Cloud, voir [§10.1](#101-déploiement-public-sur-streamlit-community-cloud)).

### 11.9 Nettoyage

```bash
docker compose down
cd terraform && terraform destroy
```

---

## 12. Automatisation (Makefile) et CI/CD

### Makefile

| Commande | Action |
|----------|--------|
| `make help` | Liste des commandes |
| `make up` / `make down` | Construit l'image d'ingestion, démarre ou arrête Kestra |
| `make terraform-init` | `terraform init` |
| `make terraform-apply` | Provisionne GCS et BigQuery |
| `make terraform-destroy` | Détruit l'infrastructure |
| `make ingest` | API Banque mondiale → Parquet → GCS → BigQuery raw |
| `make dbt-deps` / `make dbt-build` / `make dbt-test` | Cycle dbt |
| `make pipeline` | Pipeline complet (ingestion + dbt) |
| `make dashboard` | Lance Streamlit |
| `make clean` | Supprime les artefacts locaux |

> Le `Makefile` utilise PowerShell comme shell (environnement Windows). Sur Linux ou macOS, exécutez directement les commandes de la section 11.

### CI/CD — GitHub Actions

Le workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se déclenche à chaque *push* et *pull request*. Il installe `dbt-bigquery`, résout les dépendances (`dbt deps`) et valide le projet (`dbt parse`). Un modèle cassé (SQL Jinja invalide, référence inexistante, YAML incorrect) est donc détecté avant la fusion. La CI ne se connecte pas à BigQuery : les 38 tests de données s'exécutent avec `dbt build`, lancé par Kestra (flow 02) ou en local.

---

## 13. Sécurité et hygiène des secrets

- ✅ **Aucun secret versionné** : `.env`, `keys/*.json`, `terraform.tfvars`, `dbt/profiles.yml` et `*.tfstate` sont exclus par [`.gitignore`](.gitignore).
- ✅ **Modèles sans secrets** fournis : `.env.example`, `terraform.tfvars.example`, `profiles.yml.example`, `.streamlit/secrets.toml.example`.
- ✅ **Dashboard en ligne** : la clé est injectée par les *Secrets* de Streamlit Cloud, jamais par le dépôt (`.streamlit/secrets.toml` est ignoré par Git).
- ✅ **Compte de service dédié** au projet, avec des rôles limités au stockage et à BigQuery.
- ✅ Les identifiants Kestra fournis sont les **valeurs par défaut d'un environnement local de démonstration**, non exposé sur Internet.

---

## 14. Arborescence du dépôt

```text
.
├── .github/workflows/
│   └── ci.yml                     # CI : validation dbt
├── config/
│   ├── africa_iso_codes.txt       # Périmètre des pays analysés
│   └── kestra_setup.md            # Configuration KV Store Kestra
├── dbt/
│   ├── models/
│   │   ├── staging/               # sources.yml, stg_wb_education, tests
│   │   └── marts/                 # dim_*, fact_*, tests
│   ├── tests/                     # Tests SQL personnalisés
│   ├── macros/
│   ├── dbt_project.yml
│   ├── packages.yml
│   └── profiles.yml.example
├── orchestration/
│   ├── flows/                     # DAGs Kestra (01, 02, 03)
│   ├── docker/                    # Image d'ingestion
│   └── scripts/                   # Ingestion, chargement BQ, pipeline local, inspection Cloud
├── terraform/                     # main.tf, variables.tf, outputs.tf
├── dashboard/                     # Application Streamlit + générateur de secrets
├── .streamlit/                    # config.toml + secrets.toml.example
├── docs/                          # Cadrage, architecture, lignage
├── kestra-plugins/                # Instructions plugins Kestra 1.1.x
├── keys/                          # Clé SA (ignorée par Git)
├── .env.example                   # Modèle de variables (sans secrets)
├── .gitignore
├── docker-compose.yml             # Kestra + PostgreSQL
├── Makefile                       # Automatisation
├── requirements.txt               # Dépendances Python
└── README.md
```

---

## 15. Correspondance avec la grille d'évaluation

| Critère | Points | Où le trouver dans le projet |
|---------|:------:|------------------------------|
| 1. Problématique & dataset | 2 | [§2](#2-problématique-métier-et-kpis), [§3](#3-jeu-de-données), [`docs/cadrage.md`](docs/cadrage.md) |
| 2. Cloud & IaC | 3 | [`terraform/`](terraform/), GCS et BigQuery entièrement provisionnés par Terraform |
| 3. Ingestion & orchestration | 4 | [`orchestration/flows/`](orchestration/flows/) : DAG Kestra de bout en bout, idempotent (`WRITE_TRUNCATE`), avec retries et planification |
| 4. Data Warehouse & optimisation | 3 | [§8](#8-optimisation-du-data-warehouse) : partitionnement **et** clustering justifiés |
| 5. dbt & qualité | 3 | [`dbt/`](dbt/) : schéma en étoile et tests `unique`, `not_null`, `relationships`, `accepted_values` et personnalisés |
| 6. Dashboard BI | 2 | [`dashboard/app.py`](dashboard/app.py) : tuile temporelle, tuile catégorielle et filtres ; [dashboard en ligne](https://examenbigdata-nedu8nv5ins9xt59vkpcq6.streamlit.app/) |
| 7. Reproductibilité | 3 | [§11](#11-guide-de-reproduction-pas-à-pas), `.env.example`, `Makefile`, hygiène des secrets |
| **Bonus** | +2 | CI GitHub Actions + `Makefile` automatisant le cycle de vie |

---

## 16. Limites et perspectives

**Limites**
- Les statistiques éducatives sont **lacunaires** : enquêtes non annuelles, publication avec un à trois ans de retard. Les comparaisons se font donc sur la dernière valeur publiée.
- Les taux **bruts** de scolarisation peuvent dépasser 100 % (élèves hors âge officiel) : ils mesurent l'effort d'accueil, pas la scolarisation de chaque enfant.
- Les données nationales masquent les **inégalités entre provinces**, très fortes en RDC (Kinshasa contre l'Est du pays).

**Perspectives**
- Ajouter les données **par sexe** et **par milieu** (urbain / rural) de l'Institut de statistique de l'UNESCO.
- Croiser avec les **acquis d'apprentissage** (PASEC, pauvreté des apprentissages de la Banque mondiale).
- Construire un modèle de **projection avec BigQuery ML** (`ARIMA_PLUS`) pour estimer l'atteinte de l'ODD 4 en 2030.
- Étendre la CI : tests `pytest` des scripts d'ingestion et `dbt build` sur un dataset de CI.

---

## 17. Intégrité académique et attributions

- Le code de ce dépôt a été écrit par les membres du groupe dans le cadre du Capstone UPC 2026.
- **Données :** Banque mondiale, *World Development Indicators* et *EdStats* (indicateurs éducation issus de l'Institut de statistique de l'UNESCO), licence **CC BY 4.0**, <https://data.worldbank.org>.
- **Outils open source :** Terraform, Kestra, dbt (`dbt_utils`), Streamlit, Plotly, pandas, pyarrow.
- Aucune réutilisation du jeu de données NYC Taxi.

---

<div align="center">

**RDC Education Analytics** — Capstone Big Data & Data Engineering
Paul STRATEGIE · Ivette KANKU · David OWETESHE — M1 Data Science & IA
Université Protestante au Congo — 2026

</div>
