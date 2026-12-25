{{ config(alias='company_emissions_by_gas') }}

select fiscal_year, emitter_category, emitter_code, company_name, gas, emissions_tco2, source_url
from (
    unpivot {{ ref('stg_greenhouse_gas_workbooks') }}
    on
        energy_co2 as 'エネルギー起源CO2',
        non_energy_co2 as '非エネルギー起源CO2',
        non_energy_co2_from_waste_use as '非エネルギー起源CO2（廃棄物の原燃料使用）',
        ch4 as 'CH4',
        n2o as 'N2O',
        hfc as 'HFC',
        pfc as 'PFC',
        sf6 as 'SF6',
        nf3 as 'NF3'
    into name gas value emissions_tco2
)
order by fiscal_year, emitter_category, emitter_code
