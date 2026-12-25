{{ config(alias='facilities') }}

select * from {{ ref('stg_prtr_facilities') }}
order by fiscal_year, prefecture, city_and_county, report_number
