# RDC Energy Analytics

**Capstone — Big Data Analytics, Université Protestante au Congo (UPC) 2026**
**Titulaire :** Professeur Mukenze N.J.

Plateforme de données end-to-end pour analyser la transition énergétique de la République Démocratique du Congo face à ses pairs africains.

> Jeu de données : Our World in Data – Energy
> Hors NYC Taxi (conformité règle d'exclusion formelle).

## 1. Problématique métier

La RDC dispose d'un potentiel hydroélectrique majeur, mais l'accès et la capacité de production restent des enjeux stratégiques.

**Questions analytiques :**

1. Comment évolue la production électrique de la RDC depuis 2000 face aux pairs africains ?
2. Quelle est la structure du mix électrique (hydro, fossile, solaire…) ?
3. Quelle trajectoire des émissions GES / intensité carbone associée ?

**KPIs :** production (TWh), part renouvelables / hydro / fossiles (%), émissions GES, intensité carbone.

## 2. Architecture

Voir `docs/architecture.md` et `docs/cadrage.md`.

Les couches suivantes seront ajoutées ensuite : Terraform, ingestion, dbt, dashboard.