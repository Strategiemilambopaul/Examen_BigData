# Architecture — RDC Education Analytics

## Vue d'ensemble

Plateforme de données end-to-end (Modern Data Stack) pour analyser le système éducatif
de la RDC (`COD`) face à ses pairs africains, à partir des indicateurs ouverts de la
**Banque mondiale (World Development Indicators / EdStats)**.

```mermaid
flowchart LR
  src[API_Banque_mondiale] --> kestra[Kestra_ou_pipeline_local]
  kestra -->|Parquet_bronze| gcs[GCS_DataLake]
  kestra -->|load_raw| bqRaw[BigQuery_rdc_education_raw]
  bqRaw --> dbt[dbt_staging_marts]
  dbt --> bqMarts[BigQuery_rdc_education_dbt]
  bqMarts --> dash[Streamlit_Dashboard]
  tf[Terraform] --> gcs
  tf --> bqRaw
  tf --> bqMarts
```

## Couches logiques (conforme guide UPC)

| Couche | Technologie | Rôle |
|--------|-------------|------|
| 1. IaC & environnement | Terraform + Docker Compose | Provisionne GCS/BQ ; démarre Kestra |
| 2. Ingestion & orchestration | Kestra (batch) + scripts Python | DAG idempotent API → Parquet → GCS → BQ |
| 3. Data Lake | GCS (Parquet) | Bronze `bronze/education/wb_education.parquet` |
| 4. Data Warehouse | BigQuery | Raw partitionné/clusterisé + marts dbt |
| 5. Analytics Engineering | dbt | Star schema + 38 tests qualité |
| 6. BI | Streamlit | KPIs + tuile temporelle + tuiles catégorielles |

## Optimisation BigQuery (justification)

- **Partitionnement `RANGE` sur `year`** : les analyses filtrent toujours une fenêtre
  temporelle → prune des partitions, réduction du volume scanné (coût + latence).
- **Clustering sur `country_code` (+ `indicator_code` / `is_rdc`)** : les requêtes
  dashboard filtrent la RDC, ses pairs et un indicateur → lecture localisée des blocs.

## Modèle dimensionnel

- `dim_country` — pays et agrégats (région, revenu, flags Afrique / RDC / pairs / référence)
- `dim_date` — années, décennies, période OMD / ODD 4
- `dim_indicator` — indicateurs (thème, niveau d'enseignement, unité, sens de lecture)
- `fact_education_yearly` — un KPI par colonne (pays × année)
- `fact_education_indicator` — format long (pays × indicateur × année)

## Sécurité

- Aucun secret dans Git (`.env`, `keys/*.json`, `terraform.tfvars` exclus)
- Authentification GCP via compte de service dédié
