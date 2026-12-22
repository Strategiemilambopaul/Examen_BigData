# Fiche de cadrage — Semaine 1 (Jours 1-2)

## Problème
Le système éducatif de la RDC (`COD`) progresse-t-il aussi vite que celui de ses pairs
africains ? Identifier les goulots d'étranglement (accès, achèvement, encadrement,
financement) pour éclairer la politique éducative, notamment depuis la gratuité de
l'enseignement primaire (2019).

## Dataset
- Nom : Banque mondiale — World Development Indicators / EdStats
- URL : https://api.worldbank.org/v2 (API publique, licence CC BY 4.0)
- Volume : 85 541 observations (pays × indicateur × année), 16 indicateurs, 261 pays et agrégats
- Hors NYC Taxi (règle d'exclusion formelle)
- Dimension temporelle : `year` (1990-2024)
- Dimensions catégorielles : pays, région, groupe de revenu, indicateur, niveau d'enseignement
- KPIs : achèvement du primaire, scolarisation par niveau, alphabétisation,
  élèves par enseignant, dépenses publiques d'éducation, parité filles/garçons

## Architecture
Voir `docs/architecture.md`.

## Mode
Batch orchestré (Kestra) + exécution locale reproductible (`run_local_pipeline.py`).
