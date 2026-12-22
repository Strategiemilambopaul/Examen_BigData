{{ config(materialized='view') }}

with source as (
    select * from {{ source('raw', 'wb_education') }}
),

typed as (
    select
        cast(country_code as string) as country_code,
        cast(country_name as string) as country_name,
        nullif(trim(cast(region as string)), '') as region,
        nullif(trim(cast(income_group as string)), '') as income_group,
        cast(is_aggregate as bool) as is_aggregate,
        cast(indicator_code as string) as indicator_code,
        cast(indicator_name as string) as indicator_name,
        cast(year as int64) as year,
        cast(value as float64) as value,
        {{ dbt_utils.generate_surrogate_key(['country_code', 'indicator_code', 'year']) }} as edu_sk
    from source
    where year is not null
      and country_code is not null
      and value is not null
)

select * from typed
