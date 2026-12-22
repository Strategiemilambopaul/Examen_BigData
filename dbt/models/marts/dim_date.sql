{{ config(materialized='table') }}

select distinct
    year as date_year,
    cast(year as string) as year_label,
    case
        when year < 2000 then '1990s'
        when year between 2000 and 2009 then '2000s'
        when year between 2010 and 2019 then '2010s'
        else '2020s'
    end as decade_bucket,
    -- Repères de politique éducative : OMD (2000-2015) puis ODD 4 (2016-2030)
    case
        when year < 2000 then 'Avant OMD'
        when year <= 2015 then 'OMD (2000-2015)'
        else 'ODD 4 (2016-2030)'
    end as policy_period
from {{ ref('stg_wb_education') }}
where year between {{ var('year_start') }} and 2030
