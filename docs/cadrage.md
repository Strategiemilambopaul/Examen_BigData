# Fiche de cadrage — Semaine 1 (Jours 1-2)

## Problème
Analyser la transition énergétique de la RDC (`COD`) comparée à ses pairs africains,
afin d'éclairer les politiques d'accès à l'électricité et de mix énergétique.

## Dataset
- Nom : Our World in Data – Energy
- URL : https://github.com/owid/energy-data
- Volume : ~23 000 lignes (pays × année), 30+ indicateurs
- Hors NYC Taxi (règle d'exclusion formelle)
- Dimension temporelle : `year`
- Dimensions catégorielles : pays, sources d'énergie
- KPIs : production électrique (TWh), parts renouvelable / hydro / fossile, émissions GES

## Architecture
Voir `docs/architecture.md`.

## Mode
Batch orchestré (Kestra) + exécution locale reproductible (`run_local_pipeline.py`).
