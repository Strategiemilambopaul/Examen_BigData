# Configuration Kestra (KV Store)

Télécharger d'abord les plugins 1.1 (voir `kestra-plugins/README.md`), puis :

```bash
docker compose up -d
```

Ouvrir http://localhost:8080  
Login : `admin@kestra.io` / `Admin1234!`

Créer les clés KV suivantes dans le namespace `rdc.education` :

| Clé | Valeur |
|-----|--------|
| `GCP_PROJECT_ID` | `project-0b3bad03-dba0-4bba-ac3` |
| `GCP_DATASET_RAW` | `rdc_education_raw` |
| `GCP_DATASET_DBT` | `rdc_education_dbt` |
| `GCP_LOCATION` | `EU` |
| `GCP_CREDS` | Contenu JSON complet du compte de service |

Importer les flows depuis `orchestration/flows/` puis exécuter `03_pipeline_e2e`.

> Alternative sans Kestra : `python orchestration/scripts/run_local_pipeline.py --step all`
