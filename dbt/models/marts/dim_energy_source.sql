{{ config(materialized='table') }}

select * from unnest([
    struct('coal' as energy_source, 'Fossil' as source_family, 'Charbon' as source_label_fr),
    struct('gas', 'Fossil', 'Gaz naturel'),
    struct('oil', 'Fossil', 'Pétrole'),
    struct('hydro', 'Renewable', 'Hydroélectricité'),
    struct('nuclear', 'Low-carbon', 'Nucléaire'),
    struct('solar', 'Renewable', 'Solaire'),
    struct('wind', 'Renewable', 'Éolien'),
    struct('biofuel', 'Renewable', 'Biocarburants'),
    struct('other_renewable', 'Renewable', 'Autres renouvelables')
]) as sources
