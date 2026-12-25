{{ config(alias='company_emissions') }}

select
    fiscal_year, emitter_category, emitter_code, legal_entity_number, company_name, industry, prefecture, city_and_county,
    emissions_tco2,
    null::double as adjusted_emissions_tco2,
    null::double as energy_co2_before_allocation_tco2,
    url, source_url
from {{ ref('stg_greenhouse_gas_search_results') }}
where emitter_category <> '事業所'

union all by name

-- 輸送の事業者と荷主が報告するのは、エネルギー起源 CO2 だけ
select
    fiscal_year, emitter_category, emitter_code, company_name,
    if(emitter_category = '特定事業所排出者', total, energy_co2) as emissions_tco2,
    adjusted as adjusted_emissions_tco2,
    energy_co2_before_allocation as energy_co2_before_allocation_tco2,
    source_url
from {{ ref('stg_greenhouse_gas_workbooks') }}

order by fiscal_year, emitter_category, emitter_code
