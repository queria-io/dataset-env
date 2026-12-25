{{ config(alias='releases_and_transfers') }}

select * from {{ ref('stg_prtr_releases') }}
order by fiscal_year, substance_number, report_number
