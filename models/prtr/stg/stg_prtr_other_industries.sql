{# 他業種。主たる業種のほかに業種がある届出だけ、業種ごとに 1 行 #}

select
    "整理番号" as report_number,
    cast(_unit as integer) as fiscal_year,
    "業種コード" as industry_code,
    "業種名" as industry,
    "取得元" as source_url
from {{ ref('raw_prtr_other_industries') }}
