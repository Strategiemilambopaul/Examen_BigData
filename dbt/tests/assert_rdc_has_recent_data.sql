-- La RDC (COD) doit apparaître dans les faits récents (>= 2010)
-- sinon le dashboard focus RDC n'a pas de sens métier.
-- BigQuery exige une clause FROM : on s'appuie sur dim_country.
select country_code
from {{ ref('dim_country') }}
where country_code = 'COD'
  and not exists (
      select 1
      from {{ ref('fact_energy_yearly') }}
      where country_code = 'COD'
        and year >= 2010
  )
