{{ config(materialized='table') }}

with base as (
    select distinct
        country_code,
        country_name
    from {{ ref('stg_energy_owid') }}
    where country_code is not null
),

enriched as (
    select
        country_code,
        country_name,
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
        ) as is_peer_group
    from base
)

select * from enriched
