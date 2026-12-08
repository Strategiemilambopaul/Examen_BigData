# Architecture — RDC Energy Analytics

## Vue d'ensemble

Plateforme de données end-to-end (Modern Data Stack) pour analyser la transition
énergétique de la RDC (`COD`) et de ses pairs africains, à partir du jeu de données
ouvert **Our World in Data – Energy**.

```mermaid
flowchart LR
  src[OWID_Energy_CSV] --> kestra[Kestra_ou_pipeline_local]
  kestra -->|Parquet_bronze| gcs[GCS_DataLake]
  kestra -->|load_raw| bqRaw[BigQuery_rdc_energy_raw]
  bqRaw --> dbt[dbt_staging_marts]
  dbt --> bqMarts[BigQuery_rdc_energy_dbt]
  bqMarts --> dash[Streamlit_Dashboard]
  tf[Terraform] --> gcs
  tf --> bqRaw
  tf --> bqMarts
```

## Couches logiques (conforme guide UPC)

| Couche | Technologie | Rôle |
|--------|-------------|------|
| 1. IaC & environnement | Terraform + Docker Compose | Provisionne GCS/BQ ; démarre Kestra |
| 2. Ingestion & orchestration | Kestra (batch) + scripts Python | DAG idempotent download → Parquet → GCS → BQ |
| 3. Data Lake | GCS (Parquet) | Bronze `bronze/energy/owid_energy.parquet` |
| 4. Data Warehouse | BigQuery | Raw partitionné/clusterisé + marts dbt |
| 5. Analytics Engineering | dbt | Star schema + tests qualité |
| 6. BI | Streamlit | ≥ 2 tuiles (temporelle + catégorielle) |

## Optimisation BigQuery (justification)

- **Partitionnement `RANGE` sur `year`** : les analyses filtrent toujours une fenêtre
  temporelle → prune des partitions, réduction du volume scanné (coût + latence).
- **Clustering sur `country_code` (+ `energy_source` / `is_rdc`)** : les requêtes
  dashboard filtrent RDC et pairs → lecture localisée des blocks clusterisés.

## Modèle dimensionnel

- `dim_country` — pays ISO3, flags Afrique / RDC / pairs
- `dim_date` — années + décennies
- `dim_energy_source` — sources (charbon, gaz, hydro, solaire…)
- `fact_energy_yearly` — KPIs annuels (production, mix agrégé, GES)
- `fact_electricity_mix` — mix long format (pays × année × source)

## Sécurité

- Aucun secret dans Git (`.env`, `keys/*.json`, `terraform.tfvars` exclus)
- Authentification GCP via compte de service dédié
