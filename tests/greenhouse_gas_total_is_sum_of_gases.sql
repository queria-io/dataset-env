-- 特定事業所排出者の排出量は、ガスの種類別の値の合計と一致する。公表されていない値のある 2006 年度は除く
with by_gas as (
    select fiscal_year, sum(emissions_tco2) as total
    from {{ ref('greenhouse_gas_company_emissions_by_gas') }}
    where emitter_category = '特定事業所排出者'
    group by fiscal_year
)

select fiscal_year, by_gas.total, sum(company.emissions_tco2) as company_total
from {{ ref('greenhouse_gas_company_emissions') }} as company
join by_gas using (fiscal_year)
where company.emitter_category = '特定事業所排出者' and fiscal_year > 2006
group by fiscal_year, by_gas.total
having abs(by_gas.total - company_total) > 1
