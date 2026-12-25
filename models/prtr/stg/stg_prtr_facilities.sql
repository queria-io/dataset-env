{# 本紙。1 行が 1 つの事業所の 1 年度の届出 #}

select
    "整理番号" as report_number,
    cast("排出年度" as integer) as fiscal_year,
    nullif("事業所：事業者の法人番号", '') as legal_entity_number,
    "事業所：事業者の名称" as company_name,
    nullif("事業所：前回の届出における事業者の名称", '') as previous_company_name,
    nullif("事業所：事業所の名称", '') as facility_name,
    nullif("事業所：前回の届出における事業所の名称", '') as previous_facility_name,
    "事業所：郵便番号" as postal_code,
    "事業所：都道府県" as prefecture,
    "事業所：市区町村" as city_and_county,
    "事業所：町域名" as street_address,
    "主たる業種：業種コード" as industry_code,
    "主たる業種：業種名" as industry,
    cast("従業員の数" as integer) as employee_count,
    cast("届出物質数" as integer) as substance_count,
    "届出者：氏名又は名称" as reporter_name,
    "届出者：郵便番号" as reporter_postal_code,
    "届出者：都道府県" as reporter_prefecture,
    "届出者：市区町村" as reporter_city_and_county,
    "届出者：町域名" as reporter_street_address,
    "届出先" as competent_minister,
    "提出先" as submitted_to,
    "取得元" as source_url
from {{ ref('raw_prtr_facilities') }}
