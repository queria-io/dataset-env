{{ config(alias='facility_industries') }}

select report_number, fiscal_year, industry_code, industry, true as is_main, source_url
from {{ ref('stg_prtr_facilities') }}

union all

select report_number, fiscal_year, industry_code, industry, false as is_main, source_url
from {{ ref('stg_prtr_other_industries') }}

order by fiscal_year, report_number, is_main desc, industry_code
