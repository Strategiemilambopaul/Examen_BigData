{{ config(materialized='table') }}

-- Une ligne par pays ou agrégat (dernier nom / métadonnées connus)
with base as (
    select
        country_code,
        any_value(country_name) as country_name,
        any_value(region) as region,
        any_value(income_group) as income_group,
        logical_or(is_aggregate) as is_aggregate
    from {{ ref('stg_wb_education') }}
    group by country_code
)

select
    country_code,
    country_name,
    coalesce(region, 'Agrégat') as region,
    coalesce(income_group, 'Agrégat') as income_group,
    is_aggregate,
    country_code in (
        {% for code in var('africa_iso_codes') %}
        '{{ code }}'{% if not loop.last %},{% endif %}
        {% endfor %}
    ) as is_africa,
    country_code = '{{ var("focus_iso") }}' as is_rdc,
    country_code in (
        {% for code in var('peer_iso_codes') %}
        '{{ code }}'{% if not loop.last %},{% endif %}
        {% endfor %}
    ) as is_peer_group,
    country_code in (
        {% for code in var('benchmark_codes') %}
        '{{ code }}'{% if not loop.last %},{% endif %}
        {% endfor %}
    ) as is_benchmark
from base
