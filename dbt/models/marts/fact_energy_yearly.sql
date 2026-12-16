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
    cluster_by=['country_code', 'is_rdc']
  )
}}

/*
  Partitionnement RANGE sur year : les dashboards filtrent presque toujours
  une fenêtre temporelle (ex. 2000–2023) → prune des partitions.
  Clustering sur country_code + is_rdc : les comparaisons RDC vs pairs
  scannent principalement ces clés → moins de bytes lus sur BigQuery.
*/

select
    s.energy_sk,
    s.country_code,
    s.country_name,
    s.year,
    s.population,
    s.electricity_generation_twh,
    s.electricity_demand_twh,
    s.electricity_per_capita_kwh,
    s.primary_energy_consumption_twh,
    s.greenhouse_gas_emissions,
    s.carbon_intensity_elec,
    s.fossil_share_elec_pct,
    s.renewables_share_elec_pct,
    s.low_carbon_share_elec_pct,
    s.hydro_share_elec_pct,
    s.fossil_electricity_twh,
    s.renewables_electricity_twh,
    s.hydro_electricity_twh,
    coalesce(c.is_africa, false) as is_africa,
    coalesce(c.is_rdc, false) as is_rdc,
    coalesce(c.is_peer_group, false) as is_peer_group
from {{ ref('stg_energy_owid') }} s
left join {{ ref('dim_country') }} c
    on s.country_code = c.country_code
where s.country_code is not null
  and s.year >= 1990
