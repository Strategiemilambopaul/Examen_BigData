{{ config(materialized='table') }}

-- Référentiel des indicateurs : thème, niveau d'enseignement, unité, sens de lecture
select * from unnest([
    struct('SE.PRE.ENRR' as indicator_code, 'Scolarisation préprimaire (% brut)' as indicator_label_fr,
           'Accès' as theme, 'Préprimaire' as education_level, '%' as unit, true as higher_is_better, 1 as level_order),
    struct('SE.PRM.ENRR', 'Scolarisation primaire (% brut)', 'Accès', 'Primaire', '%', true, 2),
    struct('SE.SEC.ENRR', 'Scolarisation secondaire (% brut)', 'Accès', 'Secondaire', '%', true, 3),
    struct('SE.TER.ENRR', 'Scolarisation supérieure (% brut)', 'Accès', 'Supérieur', '%', true, 4),
    struct('SE.PRM.NENR', 'Scolarisation primaire (% net)', 'Accès', 'Primaire', '%', true, 2),
    struct('SE.PRM.UNER.ZS', 'Enfants non scolarisés (% âge primaire)', 'Accès', 'Primaire', '%', false, 2),
    struct('SE.PRM.CMPT.ZS', "Taux d'achèvement du primaire (%)", 'Achèvement', 'Primaire', '%', true, 2),
    struct('SE.SEC.CMPT.LO.ZS', "Taux d'achèvement du secondaire inférieur (%)", 'Achèvement', 'Secondaire', '%', true, 3),
    struct('SE.ADT.LITR.ZS', 'Alphabétisation des adultes 15+ (%)', 'Alphabétisation', 'Tous niveaux', '%', true, 5),
    struct('SE.ADT.1524.LT.ZS', 'Alphabétisation des jeunes 15-24 (%)', 'Alphabétisation', 'Tous niveaux', '%', true, 5),
    struct('SE.PRM.ENRL.TC.ZS', 'Élèves par enseignant (primaire)', 'Ressources', 'Primaire', 'élèves', false, 2),
    struct('SE.XPD.TOTL.GD.ZS', "Dépenses publiques d'éducation (% PIB)", 'Financement', 'Tous niveaux', '%', true, 5),
    struct('SE.XPD.TOTL.GB.ZS', "Dépenses d'éducation (% dépenses publiques)", 'Financement', 'Tous niveaux', '%', true, 5),
    struct('SE.ENR.PRIM.FM.ZS', 'Indice de parité filles/garçons (primaire)', 'Équité', 'Primaire', 'indice', true, 2),
    struct('SE.ENR.SECO.FM.ZS', 'Indice de parité filles/garçons (secondaire)', 'Équité', 'Secondaire', 'indice', true, 3),
    struct('SP.POP.TOTL', 'Population totale', 'Contexte', 'Tous niveaux', 'personnes', true, 5)
]) as indicators
