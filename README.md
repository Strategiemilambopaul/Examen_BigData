# RDC Energy Analytics

**Capstone — Big Data Analytics, Université Protestante au Congo (UPC) 2026**  
**Titulaire :** Professeur Mukenze N.J.

Plateforme de données *end-to-end* (Modern Data Stack) pour analyser la **transition énergétique de la République Démocratique du Congo** face à ses pairs africains.

> Jeu de données : [Our World in Data – Energy](https://github.com/owid/energy-data)  
> **Hors NYC Taxi** (conformité règle d'exclusion formelle).

---

## 1. Problématique métier

La RDC dispose d'un potentiel hydroélectrique majeur, mais l'accès et la capacité de production restent des enjeux stratégiques pour le développement économique (industrie, mines, urbanisation).

**Questions analytiques :**

1. Comment évolue la **production électrique** de la RDC depuis 2000 face aux pairs (Angola, Zambie, Rwanda, Kenya, Nigeria, Afrique du Sud…) ?
2. Quelle est la structure du **mix électrique** (hydro, fossile, solaire…) ?
3. Quelle trajectoire des **émissions GES** / intensité carbone associée ?

**KPIs :** production (TWh), part renouvelables / hydro / fossiles (%), émissions GES, intensité carbone.

> Note : le fichier OWID actuel n'expose plus `electricity_access`. Le proxy d'accès utilisé dans ce Capstone est la **production électrique** et l'**électricité par habitant** (`per_capita_electricity`).

---

## 2. Architecture

Voir le détail dans [`docs/architecture.md`](docs/architecture.md).

```text
OWID CSV → Kestra / pipeline local → GCS (Parquet bronze)
        → BigQuery raw (partition + cluster)
        → dbt (staging → dims → facts + tests)
        → Streamlit (2+ tuiles)
```

Infrastructure Cloud provisionnée via **Terraform** (GCS + 2 datasets BigQuery).

---

## 3. Stack technologique

| Couche | Outil |
|--------|--------|
| IaC | Terraform (GCP) |
| Conteneurs / orchestration | Docker Compose + Kestra |
| Data Lake | Google Cloud Storage (Parquet) |
| Data Warehouse | Google BigQuery |
| Transformations | dbt (+ dbt_utils) |
| Dashboard | Streamlit + Plotly |

---

## 4. Prérequis

- Docker Desktop
- Terraform >= 1.5
- Python 3.11+
- Compte GCP + clé JSON du compte de service
- `dbt-bigquery`

**Projet GCP de référence :** `project-0b3bad03-dba0-4bba-ac3`  
**Compte de service :** `bigdata-examen-elie@project-0b3bad03-dba0-4bba-ac3.iam.gserviceaccount.com`

Rôles recommandés pour le SA : *Storage Admin*, *BigQuery Admin* (ou Data Editor + Job User).

---

## 5. Installation (reproductibilité)

### 5.1 Cloner et configurer les secrets

```bash
git clone <URL_DU_REPO> capstone-rdc-energy-analytics
cd capstone-rdc-energy-analytics

cp .env.example .env
# Éditer .env si besoin

# Placer la clé JSON du SA (NE JAMAIS la committer)
mkdir -p keys
# copier votre fichier → keys/sa-bigdata.json
# Nom d'origine typique : project-0b3bad03-dba0-4bba-ac3.json

cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Vérifier le chemin credentials dans terraform.tfvars

cp dbt/profiles.yml.example dbt/profiles.yml
# Ajuster keyfile si nécessaire
```

### 5.2 Environnement Python

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux / macOS
# source .venv/bin/activate

pip install -r orchestration/scripts/requirements.txt
pip install -r dashboard/requirements.txt
pip install "dbt-bigquery>=1.7,<1.10"
pip install python-dotenv
```

### 5.3 Provisionner le Cloud (Terraform)

```bash
cd terraform
terraform init
terraform plan
terraform apply
cd ..
```

Ressources créées :

- Bucket GCS `rdc-energy-datalake-elie`
- Dataset BQ `rdc_energy_raw`
- Dataset BQ `rdc_energy_dbt`

### 5.4 Ingestion + transformations

**Option A — pipeline local (recommandé pour la démo / clone vierge) :**

```bash
python orchestration/scripts/run_local_pipeline.py --step all
```

**Option B — Kestra :**

```bash
# 1. Télécharger les plugins 1.1 : voir kestra-plugins/README.md
docker build -t rdc-energy-ingest:1.0 -f orchestration/docker/ingest.Dockerfile orchestration/docker
docker compose up -d
# UI : http://localhost:8080  (admin@kestra.io / Admin1234!)
# 2. Configurer les KV : voir config/kestra_setup.md
# 3. Importer orchestration/flows/*.yaml
# 4. Déposer les fichiers dbt dans le namespace rdc.energy
# 5. Exécuter 03_pipeline_e2e
```

L'image `kestra/kestra:v1.1-no-plugins` est utilisée pour limiter le téléchargement.
Les plugins GCP / dbt / Python **doivent** être épinglés en 1.1.x (`LATEST` pointe vers des plugins 2.x incompatibles).

### 5.5 Dashboard

```bash
streamlit run dashboard/app.py
```

Ouvrir http://localhost:8501

---

## 6. Optimisation Data Warehouse (justification notation)

| Table | Partition | Clustering | Pourquoi |
|-------|-----------|------------|----------|
| `rdc_energy_raw.owid_energy` | `RANGE(year)` | `iso_code`, `country` | Chargements / scans filtrés par année et pays |
| `fact_energy_yearly` | `RANGE(year)` | `country_code`, `is_rdc` | Dashboard temporel RDC vs pairs |
| `fact_electricity_mix` | `RANGE(year)` | `country_code`, `energy_source` | Tuile catégorielle mix |

---

## 7. Modèles dbt

```text
staging/stg_energy_owid
marts/dim_country
marts/dim_date
marts/dim_energy_source
marts/fact_energy_yearly
marts/fact_electricity_mix
tests/assert_rdc_has_recent_data
```

Tests : `unique`, `not_null`, `relationships`, `accepted_values` + test custom RDC.

```bash
cd dbt
dbt deps --profiles-dir .
dbt build --profiles-dir .
```

---

## 8. Dashboard — tuiles

1. **Temporelle** : courbe de production électrique (TWh) RDC vs pairs.
2. **Catégorielle** : barres du mix électrique par source pour le pays focus.

Filtres : pays africains, période, année du mix.

---

## 9. Arborescence

```text
├── terraform/
├── orchestration/flows/      # DAGs Kestra
├── orchestration/docker/     # image ingest pandas/pyarrow
├── orchestration/scripts/   # ingest + load + pipeline local
├── dbt/
├── dashboard/
├── docs/
├── config/
├── keys/                    # sa-bigdata.json (gitignored)
├── docker-compose.yml
├── Makefile
├── .env.example
└── README.md
```

---

## 10. Makefile

Sur un shell Make disponible :

```bash
make terraform-apply
make pipeline
make dashboard
make up          # Kestra
```

Sinon, utiliser les commandes Python / Terraform / Docker listées ci-dessus.

---

## 11. Intégrité académique

Code original pour le Capstone UPC 2026. Dataset public OWID Energy attribué.  
Aucun secret versionné. Aucune réutilisation du dataset NYC Taxi.

---

## 12. Auteurs

Étudiant(e) Master Big Data Analytics — UPC FASI 2026  
Projet Cloud : `project-0b3bad03-dba0-4bba-ac3`
