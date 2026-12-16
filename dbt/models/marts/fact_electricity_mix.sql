{{
  config(
    materialized='table',
    partition_by={
      "field": "year",
      "data_type": "int64",
      "range": {
        "start": 1960,
        "end": 2035,
        "interval": 1
      }
    },
    cluster_by=['country_code', 'energy_source']
  )
}}

/*
  Fait dénormalisé (long format) pour les visualisations catégorielles
  du mix électrique. Partition year + cluster country_code / energy_source
  alignés sur les filtres Streamlit (pays + source).
*/

with base as (
    select * from {{ ref('stg_energy_owid') }}
    where country_code is not null
      and year >= 1990
),

unpivoted as (
    select country_code, country_name, year, 'coal' as energy_source,
           coal_electricity_twh as generation_twh, coal_share_elec_pct as share_elec_pct
    from base
    union all
    select country_code, country_name, year, 'gas',
           gas_electricity_twh, gas_share_elec_pct from base
    union all
    select country_code, country_name, year, 'oil',
           oil_electricity_twh, oil_share_elec_pct from base
    union all
    select country_code, country_name, year, 'hydro',
           hydro_electricity_twh, hydro_share_elec_pct from base
    union all
    select country_code, country_name, year, 'nuclear',
           nuclear_electricity_twh, nuclear_share_elec_pct from base
    union all
    select country_code, country_name, year, 'solar',
           solar_electricity_twh, solar_share_elec_pct from base
    union all
    select country_code, country_name, year, 'wind',
           wind_electricity_twh, wind_share_elec_pct from base
    union all
    select country_code, country_name, year, 'biofuel',
           biofuel_electricity_twh, biofuel_share_elec_pct from base
    union all
    select country_code, country_name, year, 'other_renewable',
           other_renewable_electricity_twh, other_renewables_share_elec_pct from base
)

select
    {{ dbt_utils.generate_surrogate_key(['u.country_code', 'u.year', 'u.energy_source']) }} as mix_sk,
    u.country_code,
    u.country_name,
    u.year,
    u.energy_source,
    d.source_family,
    d.source_label_fr,
    u.generation_twh,
    u.share_elec_pct,
    c.is_africa,
    c.is_rdc,
    c.is_peer_group
from unpivoted u
inner join {{ ref('dim_energy_source') }} d
    on u.energy_source = d.energy_source
left join {{ ref('dim_country') }} c
    on u.country_code = c.country_code
where u.generation_twh is not null
   or u.share_elec_pct is not null
