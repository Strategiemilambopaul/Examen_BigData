# Lineage dbt (à générer après `dbt docs generate`)

```text
source: raw.owid_energy
        │
        ▼
stg_energy_owid
        │
        ├── dim_country
        ├── dim_date
        ├── dim_energy_source
        ├── fact_energy_yearly      (partition year, cluster country_code / is_rdc)
        └── fact_electricity_mix    (partition year, cluster country_code / energy_source)
```

Commandes :

```bash
cd dbt
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```
