-- Contrôle de plausibilité : aucune valeur négative, et les taux en %
-- restent sous 300 (un taux brut de scolarisation peut dépasser 100 %
-- à cause des redoublements, mais pas dans ces proportions).
select country_code, indicator_code, year, value
from {{ ref('fact_education_indicator') }}
where value < 0
   or (unit = '%' and value > 300)
