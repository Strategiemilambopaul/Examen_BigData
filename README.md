<div align="center">

# ⚡ RDC Energy Analytics

### Plateforme de données *end-to-end* pour l'analyse de la transition énergétique de la République Démocratique du Congo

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

La RDC possède l'un des plus grands potentiels hydroélectriques du monde (site d'Inga), mais sa production d'électricité et son mix énergétique restent des freins pour l'industrie, le secteur minier et l'urbanisation.

Ce projet construit une **plateforme de données de production, conforme à la Modern Data Stack**. Elle ingère automatiquement le jeu de données ouvert *Our World in Data – Energy*, le stocke dans un **Data Lake GCS (Parquet)**, le charge dans un **Data Warehouse BigQuery partitionné et clusterisé**, le modélise en **schéma en étoile avec dbt** (tests qualité automatisés), puis le restitue dans un **dashboard Streamlit interactif**. Le dashboard compare la RDC à ses pairs africains.

Toute l'infrastructure est décrite en code (**Terraform**) et conteneurisée (**Docker Compose + Kestra**), et elle se reproduit depuis un clone vierge.

---

## 2. Problématique métier et KPIs

### 2.1 Problématique

> **Comment la production et le mix électrique de la RDC ont-ils évolué depuis 2000, comparés à ceux de ses pairs africains, et quelle trajectoire carbone en découle ?**

### 2.2 Questions analytiques

| # | Question | Visualisation associée |
|---|----------|------------------------|
| Q1 | Comment évolue la **production électrique** de la RDC face à l'Angola, la Zambie, le Rwanda, le Kenya, le Nigeria et l'Afrique du Sud ? | Tuile temporelle |
| Q2 | Quelle est la structure du **mix électrique** (hydro, fossile, solaire, éolien…) ? | Tuile catégorielle |
| Q3 | Quelle est la trajectoire des **émissions de GES** et de l'**intensité carbone** ? | Indicateurs KPI |

### 2.3 KPIs cibles

| KPI | Unité | Source OWID |
|-----|-------|-------------|
| Production électrique | TWh | `electricity_generation` |
| Électricité par habitant | kWh/hab. | `per_capita_electricity` |
| Part des renouvelables | % | `renewables_share_elec` |
| Part de l'hydroélectricité | % | `hydro_share_elec` |
| Part des fossiles | % | `fossil_share_elec` |
| Émissions de GES (secteur électrique) | MtCO₂e | `greenhouse_gas_emissions` |
| Intensité carbone | gCO₂/kWh | `carbon_intensity_elec` |

> **Note méthodologique :** la version actuelle du fichier OWID ne publie plus l'indicateur `electricity_access`. Nous mesurons donc l'accès par deux proxys : la **production électrique totale** et l'**électricité par habitant**.

---

## 3. Jeu de données

| Caractéristique | Valeur |
|-----------------|--------|
| **Nom** | Our World in Data – Energy |
| **Source** | <https://github.com/owid/energy-data> (licence CC BY 4.0) |
| **Format source** | CSV |
| **Volume** | ~23 000 lignes (pays × année), 130+ colonnes |
| **Dimension temporelle** | `year` (de 1900 à aujourd'hui) |
| **Dimensions catégorielles** | pays (ISO3), continent, source d'énergie |
| **Variables quantitatives** | production, consommation, parts du mix, émissions, intensité carbone |
| **Périmètre analysé** | tous les pays dans le warehouse ; dashboard centré sur 20 pays africains, focus sur `COD` (RDC) |

✅ **Conformité à la règle d'exclusion :** le projet **n'utilise pas** le jeu de données NYC TLC Taxi.

✅ **Pourquoi ce dataset ?** Il croise une dimension temporelle longue, plusieurs axes catégoriels (pays, source) et des dizaines de mesures quantitatives, ce qui en fait un support idéal pour une modélisation multidimensionnelle. Il correspond aussi à un **cas d'usage stratégique RDC (secteur énergie)** cité dans le guide.

---

## 4. Architecture technique

### 4.1 Schéma global

```mermaid
flowchart LR
    subgraph SRC["🌍 Source"]
        OWID["OWID Energy<br/>CSV (GitHub)"]
    end

    subgraph IAC["🏗️ Couche 1 — IaC & Environnement"]
        TF["Terraform"]
        DC["Docker Compose<br/>Kestra + Postgres"]
    end

    subgraph ORCH["⚙️ Couche 2 — Ingestion & Orchestration"]
        K1["Flow 01<br/>ingest_owid_energy"]
        K2["Flow 02<br/>dbt_transform"]
        K3["Flow 03<br/>pipeline_e2e"]
    end

    subgraph LAKE["🪣 Couche 3 — Data Lake (Bronze)"]
        GCS["GCS<br/>bronze/energy/*.parquet"]
    end

    subgraph DWH["🏛️ Couche 4 — Data Warehouse"]
        RAW["BigQuery<br/>rdc_energy_raw.owid_energy<br/>partition year · cluster iso_code"]
        MARTS["BigQuery<br/>rdc_energy_dbt<br/>faits + dimensions"]
    end

    subgraph AE["🧱 Couche 5 — Analytics Engineering"]
        DBT["dbt<br/>staging → marts<br/>+ tests"]
    end

    subgraph BI["📊 Couche 6 — Restitution"]
        ST["Streamlit<br/>Dashboard"]
    end

    OWID --> K1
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
OWID CSV ──► Python (pandas/pyarrow) ──► Parquet ──► GCS (Bronze)
                                                      │
                                                      ▼
                         BigQuery rdc_energy_raw.owid_energy  (RANGE partition year, cluster iso_code/country)
                                                      │
                                                      ▼  dbt
                    stg_energy_owid ──► dim_country · dim_date · dim_energy_source
                                    ──► fact_energy_yearly · fact_electricity_mix   (Silver / Gold)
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
| Mode d'ingestion | **Batch** | Streaming (Kafka) | Les données OWID sont publiées par mises à jour périodiques : le streaming n'apporterait aucune valeur métier. |
| Data Lake | **Google Cloud Storage + Parquet** | S3, CSV brut | Format colonnaire compressé (≈ 5 à 10× plus petit que le CSV), schéma typé, lecture native par BigQuery. |
| Data Warehouse | **BigQuery** | Snowflake | Serverless, sans administration, partitionnement et clustering natifs, offre gratuite généreuse. |
| Transformations | **dbt** (+ `dbt_utils`) | SQL ad hoc, Spark | SQL modulaire, tests intégrés, documentation et lignage générés automatiquement. |
| BI | **Streamlit + Plotly** | Looker Studio, Metabase | Dashboard en code (versionné dans Git), filtres interactifs, déployable sur Streamlit Cloud. |
| CI/CD | **GitHub Actions** | — | Validation automatique du projet dbt à chaque push. |

---

## 6. Détail des couches

### Couche 1 — Infrastructure as Code & environnement

| Fichier | Rôle |
|---------|------|
| [`terraform/main.tf`](terraform/main.tf) | Bucket GCS (versioning + règle de cycle de vie) et deux datasets BigQuery (`raw`, `dbt`) |
| [`terraform/variables.tf`](terraform/variables.tf) | Paramètres (projet, région, noms des ressources) |
| [`terraform/outputs.tf`](terraform/outputs.tf) | Noms des ressources créées |
| [`docker-compose.yml`](docker-compose.yml) | Kestra (`v1.1-no-plugins`) + PostgreSQL (backend Kestra) |
| [`orchestration/docker/ingest.Dockerfile`](orchestration/docker/ingest.Dockerfile) | Image d'ingestion `rdc-energy-ingest:1.0` (pandas, pyarrow) |

### Couche 2 — Ingestion & orchestration (Kestra)

| Flow | Description | Planification |
|------|-------------|---------------|
| [`01_ingest_owid_energy`](orchestration/flows/01_ingest_owid_energy.yaml) | Téléchargement CSV → Parquet → upload GCS → `LoadFromGcs` → table raw partitionnée | Tous les jours à 06h00 |
| [`02_dbt_transform`](orchestration/flows/02_dbt_transform.yaml) | `dbt deps` + `dbt build` (run + tests) dans un conteneur | À la demande / via le flow 03 |
| [`03_pipeline_e2e`](orchestration/flows/03_pipeline_e2e.yaml) | Orchestration de bout en bout : sous-flows 01 → 02 | Chaque lundi à 07h00 |

**Robustesse :**
- **Idempotence :** chaque exécution écrase l'objet GCS et recharge BigQuery en `WRITE_TRUNCATE`. Relancer le pipeline donne toujours le même état final, sans doublons.
- **Retries :** les tâches d'ingestion et dbt ont une politique de `retry` configurée.
- **Alternative sans Docker :** [`run_local_pipeline.py`](orchestration/scripts/run_local_pipeline.py) exécute exactement la même chaîne (`--step ingest | dbt | all`).

### Couche 3 — Data Lake (Bronze)

- Bucket : `rdc-energy-datalake-elie`
- Objet : `bronze/energy/owid_energy.parquet`
- Format : **Apache Parquet** (colonnaire, compressé, typé)

### Couche 4 — Data Warehouse

- `rdc_energy_raw` : données brutes chargées depuis GCS (couche Bronze dans le DWH)
- `rdc_energy_dbt` : vues de staging (Silver) et tables de faits et de dimensions (Gold)

### Couche 5 — Analytics Engineering

Voir les sections [7](#7-modélisation-dimensionnelle-dbt) et [9](#9-qualité-des-données).

### Couche 6 — Restitution

Voir la section [10](#10-dashboard-décisionnel).

---

## 7. Modélisation dimensionnelle (dbt)

### 7.1 Schéma en étoile

```mermaid
erDiagram
    DIM_COUNTRY ||--o{ FACT_ENERGY_YEARLY : "country_code"
    DIM_DATE ||--o{ FACT_ENERGY_YEARLY : "year"
    DIM_COUNTRY ||--o{ FACT_ELECTRICITY_MIX : "country_code"
    DIM_DATE ||--o{ FACT_ELECTRICITY_MIX : "year"
    DIM_ENERGY_SOURCE ||--o{ FACT_ELECTRICITY_MIX : "energy_source"

    DIM_COUNTRY {
        string country_code PK
        string country_name
        bool is_africa
        bool is_rdc
        bool is_peer_group
    }
    DIM_DATE {
        int date_year PK
        string decade_bucket
        string year_label
    }
    DIM_ENERGY_SOURCE {
        string energy_source PK
        string source_family
        string source_label_fr
    }
    FACT_ENERGY_YEARLY {
        string energy_sk PK
        string country_code FK
        int year FK
        float electricity_generation_twh
        float electricity_per_capita_kwh
        float renewables_share_elec_pct
        float hydro_share_elec_pct
        float greenhouse_gas_emissions
        float carbon_intensity_elec
        bool is_rdc
    }
    FACT_ELECTRICITY_MIX {
        string mix_sk PK
        string country_code FK
        int year FK
        string energy_source FK
        float generation_twh
        float share_elec_pct
    }
```

### 7.2 Modèles

| Couche | Modèle | Matérialisation | Description |
|--------|--------|-----------------|-------------|
| Staging | `stg_energy_owid` | view | Nettoyage, renommage et typage des indicateurs (grain pays × année) |
| Marts | `dim_country` | table | Pays ISO3, indicateurs RDC et pairs |
| Marts | `dim_date` | table | Années et décennies |
| Marts | `dim_energy_source` | table | Sources d'énergie et famille (fossile, renouvelable, bas carbone) |
| Marts | `fact_energy_yearly` | table partitionnée | KPIs annuels par pays (depuis 1990) |
| Marts | `fact_electricity_mix` | table partitionnée | Mix électrique au format long (pays × année × source, depuis 1990) |

### 7.3 Lignage

```text
source: rdc_energy_raw.owid_energy
              │
              ▼
       stg_energy_owid
              │
   ┌──────────┼──────────┬──────────────────┬──────────────────────┐
   ▼          ▼          ▼                  ▼                      ▼
dim_country dim_date dim_energy_source fact_energy_yearly  fact_electricity_mix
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
| `rdc_energy_raw.owid_energy` | `RANGE_BUCKET(year)` | `iso_code`, `country` | Les chargements et les requêtes de staging filtrent par période et par pays. |
| `fact_energy_yearly` | `RANGE_BUCKET(year)` | `country_code`, `is_rdc` | La tuile temporelle filtre toujours une fenêtre d'années et la comparaison RDC vs pairs. |
| `fact_electricity_mix` | `RANGE_BUCKET(year)` | `country_code`, `energy_source` | La tuile catégorielle lit une année, un pays focus et les sources du mix. |

**Pourquoi c'est efficace :**
- **Partitionnement par entier (`year`)** : la dimension temporelle du dataset est annuelle, donc le partitionnement par plage d'entiers est plus adapté qu'un partitionnement par date. Un filtre `WHERE year BETWEEN …` élimine les partitions hors période (*partition pruning*), ce qui réduit les octets scannés, donc le coût et la latence.
- **Clustering** : les colonnes de clustering suivent l'ordre des filtres du dashboard (pays d'abord, puis RDC ou source). BigQuery ne lit que les blocs concernés.

---

## 9. Qualité des données

Les tests sont déclarés dans [`dbt/models/staging/schema.yml`](dbt/models/staging/schema.yml) et [`dbt/models/marts/schema.yml`](dbt/models/marts/schema.yml), et s'exécutent avec `dbt build` ou `dbt test`.

| Type de test | Appliqué sur |
|--------------|--------------|
| `unique` | clés de dimension (`country_code`, `date_year`, `energy_source`) et clés de substitution des faits (`energy_sk`, `mix_sk`) |
| `not_null` | clés primaires, clés étrangères, colonnes essentielles |
| `relationships` | faits → `dim_country`, `dim_date`, `dim_energy_source` (intégrité référentielle) |
| `accepted_values` | `source_family` (Fossil, Renewable, Low-carbon) |
| Test personnalisé | [`assert_rdc_has_recent_data`](dbt/tests/assert_rdc_has_recent_data.sql) : vérifie que la RDC a des données récentes |

---

## 10. Dashboard décisionnel

Code source : [`dashboard/app.py`](dashboard/app.py) (Streamlit + Plotly).

| Tuile | Type | Question métier |
|-------|------|-----------------|
| **1. Évolution de la production électrique** | Temporelle (courbes) | Comment la production de la RDC évolue-t-elle face à ses pairs ? |
| **2. Mix électrique par source** | Catégorielle (barres) | Quelle est la part de l'hydro, des fossiles et des renouvelables dans le mix du pays focus ? |

**Filtres interactifs :** sélection des pays africains comparés, période (curseur d'années), pays focus et année du mix.

**Source de données :** les marts dbt dans BigQuery, avec un repli automatique sur le Parquet local (`data/owid_energy.parquet`) si BigQuery n'est pas joignable.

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
| Bucket GCS | `rdc-energy-datalake-elie` |
| Dataset BigQuery (raw) | `rdc_energy_raw` |
| Dataset BigQuery (marts) | `rdc_energy_dbt` |

### 11.6 Étape 5 — Exécuter le pipeline

**Option A : pipeline local (le plus simple pour un test sur clone vierge)**

```bash
python orchestration/scripts/run_local_pipeline.py --step all
```

Cette commande télécharge les données, les convertit en Parquet, les envoie sur GCS, les charge dans BigQuery, puis lance `dbt build`.

**Option B : orchestration Kestra (mode production)**

```bash
# 1. Préparer les plugins Kestra 1.1.x → voir kestra-plugins/README.md
# 2. Construire l'image d'ingestion et démarrer Kestra
docker build -t rdc-energy-ingest:1.0 -f orchestration/docker/ingest.Dockerfile orchestration/docker
docker compose up -d
```

1. Ouvrir l'UI Kestra : <http://localhost:8080> (identifiants définis dans `docker-compose.yml`)
2. Configurer les KV Store (projet, bucket, clé GCP) → [`config/kestra_setup.md`](config/kestra_setup.md)
3. Importer les flows de `orchestration/flows/`
4. Déposer les fichiers dbt dans le namespace `rdc.energy`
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
| `make ingest` | OWID → Parquet → GCS → BigQuery raw |
| `make dbt-deps` / `make dbt-build` / `make dbt-test` | Cycle dbt |
| `make pipeline` | Pipeline complet (ingestion + dbt) |
| `make dashboard` | Lance Streamlit |
| `make clean` | Supprime les artefacts locaux |

> Le `Makefile` utilise PowerShell comme shell (environnement Windows). Sur Linux ou macOS, exécutez directement les commandes de la section 11.

### CI/CD — GitHub Actions

Le workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) se déclenche à chaque *push* et *pull request*. Il installe `dbt-bigquery`, résout les dépendances (`dbt deps`) et valide le projet (`dbt parse`). Un modèle cassé est donc détecté avant la fusion.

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
│   │   ├── staging/               # sources.yml, stg_energy_owid, tests
│   │   └── marts/                 # dim_*, fact_*, tests
│   ├── tests/                     # Tests SQL personnalisés
│   ├── macros/
│   ├── dbt_project.yml
│   ├── packages.yml
│   └── profiles.yml.example
├── orchestration/
│   ├── flows/                     # DAGs Kestra (01, 02, 03)
│   ├── docker/                    # Image d'ingestion
│   └── scripts/                   # Ingestion, chargement BQ, pipeline local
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
- Les données OWID sont **annuelles** : il n'y a pas d'analyse infra-annuelle possible.
- L'indicateur d'accès à l'électricité (`electricity_access`) n'est plus publié. Nous utilisons des proxys.
- La couverture des petites sources (solaire, éolien) est incomplète pour certains pays africains avant 2010.

**Perspectives**
- Ajouter des données d'accès à l'électricité de la **Banque mondiale (WDI)** pour mesurer le taux d'électrification.
- Construire un modèle de **prévision de la production avec BigQuery ML** (`ARIMA_PLUS`).
- Étendre la CI : tests `pytest` des scripts d'ingestion et `dbt build` sur un dataset de CI.

---

## 17. Intégrité académique et attributions

- Le code de ce dépôt a été écrit par les membres du groupe dans le cadre du Capstone UPC 2026.
- **Données :** *Our World in Data – Energy*, Hannah Ritchie, Pablo Rosado, Max Roser, licence **CC BY 4.0**, <https://github.com/owid/energy-data>.
- **Outils open source :** Terraform, Kestra, dbt (`dbt_utils`), Streamlit, Plotly, pandas, pyarrow.
- Aucune réutilisation du jeu de données NYC Taxi.

---

<div align="center">

**RDC Energy Analytics** — Capstone Big Data & Data Engineering
Paul STRATEGIE · Ivette KANKU · David OWETESHE — M1 Data Science & IA
Université Protestante au Congo — 2026

</div>
