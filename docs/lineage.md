# Lineage dbt (à générer après `dbt docs generate`)

```text
source: raw.wb_education
        │
        ▼
stg_wb_education
        │
        ├── dim_country
        ├── dim_date
        ├── dim_indicator
        ├── fact_education_yearly      (partition year, cluster country_code / is_rdc)
        └── fact_education_indicator   (partition year, cluster country_code / indicator_code)
```

Commandes :

```bash
cd dbt
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```
