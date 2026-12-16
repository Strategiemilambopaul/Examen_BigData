{{ config(materialized='table') }}

select distinct
    year as date_year,
    cast(year as string) as year_label,
    case
        when year < 1990 then 'pre_1990'
        when year between 1990 and 1999 then '1990s'
        when year between 2000 and 2009 then '2000s'
        when year between 2010 and 2019 then '2010s'
        else '2020s'
    end as decade_bucket
from {{ ref('stg_energy_owid') }}
where year between 1960 and 2030
