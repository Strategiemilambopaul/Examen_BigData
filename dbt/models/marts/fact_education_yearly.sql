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
  Fait annuel large (pays × année) : un KPI par colonne.
  Partitionnement RANGE sur year : le dashboard filtre une fenêtre temporelle
  (ex. 2000-2024) → prune des partitions.
  Clustering country_code + is_rdc : les comparaisons RDC vs pairs lisent
  principalement ces clés → moins d'octets scannés.
*/

{% set kpis = {
    'SE.PRE.ENRR': 'preprimary_gross_enrollment_pct',
    'SE.PRM.ENRR': 'primary_gross_enrollment_pct',
    'SE.SEC.ENRR': 'secondary_gross_enrollment_pct',
    'SE.TER.ENRR': 'tertiary_gross_enrollment_pct',
    'SE.PRM.NENR': 'primary_net_enrollment_pct',
    'SE.PRM.UNER.ZS': 'out_of_school_primary_pct',
    'SE.PRM.CMPT.ZS': 'primary_completion_pct',
    'SE.SEC.CMPT.LO.ZS': 'lower_secondary_completion_pct',
    'SE.ADT.LITR.ZS': 'adult_literacy_pct',
    'SE.ADT.1524.LT.ZS': 'youth_literacy_pct',
    'SE.PRM.ENRL.TC.ZS': 'pupil_teacher_ratio_primary',
    'SE.XPD.TOTL.GD.ZS': 'education_spending_gdp_pct',
    'SE.XPD.TOTL.GB.ZS': 'education_spending_budget_pct',
    'SE.ENR.PRIM.FM.ZS': 'gender_parity_primary',
    'SE.ENR.SECO.FM.ZS': 'gender_parity_secondary',
    'SP.POP.TOTL': 'population',
} %}

with pivoted as (
    select
        country_code,
        year,
        {% for code, col in kpis.items() %}
        max(case when indicator_code = '{{ code }}' then value end) as {{ col }}{% if not loop.last %},{% endif %}
        {% endfor %}
    from {{ ref('stg_wb_education') }}
    where year >= {{ var('year_start') }}
    group by country_code, year
)

select
    {{ dbt_utils.generate_surrogate_key(['p.country_code', 'p.year']) }} as country_year_sk,
    p.country_code,
    c.country_name,
    p.year,
    {% for col in kpis.values() %}
    p.{{ col }},
    {% endfor %}
    c.region,
    c.income_group,
    c.is_aggregate,
    c.is_africa,
    c.is_rdc,
    c.is_peer_group,
    c.is_benchmark
from pivoted p
inner join {{ ref('dim_country') }} c
    on p.country_code = c.country_code
