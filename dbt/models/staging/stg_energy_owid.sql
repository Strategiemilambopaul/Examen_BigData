{{ config(materialized='view') }}

with source as (
    select * from {{ source('raw', 'owid_energy') }}
),

renamed as (
    select
        cast(country as string) as country_name,
        cast(year as int64) as year,
        nullif(trim(cast(iso_code as string)), '') as country_code,
        cast(population as float64) as population,
        cast(electricity_demand as float64) as electricity_demand_twh,
        cast(electricity_generation as float64) as electricity_generation_twh,
        cast(per_capita_electricity as float64) as electricity_per_capita_kwh,
        cast(primary_energy_consumption as float64) as primary_energy_consumption_twh,
        cast(greenhouse_gas_emissions as float64) as greenhouse_gas_emissions,
        cast(carbon_intensity_elec as float64) as carbon_intensity_elec,
        cast(fossil_electricity as float64) as fossil_electricity_twh,
        cast(fossil_share_elec as float64) as fossil_share_elec_pct,
        cast(renewables_electricity as float64) as renewables_electricity_twh,
        cast(renewables_share_elec as float64) as renewables_share_elec_pct,
        cast(low_carbon_electricity as float64) as low_carbon_electricity_twh,
        cast(low_carbon_share_elec as float64) as low_carbon_share_elec_pct,
        cast(coal_electricity as float64) as coal_electricity_twh,
        cast(coal_share_elec as float64) as coal_share_elec_pct,
        cast(gas_electricity as float64) as gas_electricity_twh,
        cast(gas_share_elec as float64) as gas_share_elec_pct,
        cast(oil_electricity as float64) as oil_electricity_twh,
        cast(oil_share_elec as float64) as oil_share_elec_pct,
        cast(hydro_electricity as float64) as hydro_electricity_twh,
        cast(hydro_share_elec as float64) as hydro_share_elec_pct,
        cast(nuclear_electricity as float64) as nuclear_electricity_twh,
        cast(nuclear_share_elec as float64) as nuclear_share_elec_pct,
        cast(solar_electricity as float64) as solar_electricity_twh,
        cast(solar_share_elec as float64) as solar_share_elec_pct,
        cast(wind_electricity as float64) as wind_electricity_twh,
        cast(wind_share_elec as float64) as wind_share_elec_pct,
        cast(biofuel_electricity as float64) as biofuel_electricity_twh,
        cast(biofuel_share_elec as float64) as biofuel_share_elec_pct,
        cast(other_renewable_electricity as float64) as other_renewable_electricity_twh,
        cast(other_renewables_share_elec as float64) as other_renewables_share_elec_pct,
        {{ dbt_utils.generate_surrogate_key(['country', 'year', 'iso_code']) }} as energy_sk
    from source
    where year is not null
      and country is not null
)

select * from renamed
