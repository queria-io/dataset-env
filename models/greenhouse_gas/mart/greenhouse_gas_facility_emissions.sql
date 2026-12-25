{{ config(alias='facility_emissions') }}

select
    fiscal_year, emitter_code, legal_entity_number, company_name, facility_name, industry, prefecture, city_and_county,
    emissions_tco2, url, source_url
from {{ ref('stg_greenhouse_gas_search_results') }}
where emitter_category = '事業所'
order by fiscal_year, prefecture, city_and_county, emitter_code, facility_name
