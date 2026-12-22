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
    cluster_by=['country_code', 'indicator_code']
  )
}}

/*
  Fait en format long (pays × indicateur × année) : alimente les visualisations
  catégorielles (niveau d'enseignement, thème) et les séries temporelles.
  Partition year + cluster country_code / indicator_code, alignés sur les filtres
  du dashboard (pays + indicateur + fenêtre d'années).
*/

select
    s.edu_sk,
    s.country_code,
    c.country_name,
    s.year,
    s.indicator_code,
    i.indicator_label_fr,
    i.theme,
    i.education_level,
    i.level_order,
    i.unit,
    i.higher_is_better,
    s.value,
    c.region,
    c.income_group,
    c.is_aggregate,
    c.is_africa,
    c.is_rdc,
    c.is_peer_group,
    c.is_benchmark
from {{ ref('stg_wb_education') }} s
inner join {{ ref('dim_indicator') }} i
    on s.indicator_code = i.indicator_code
inner join {{ ref('dim_country') }} c
    on s.country_code = c.country_code
where s.year >= {{ var('year_start') }}
