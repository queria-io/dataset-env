{# 集計結果資料の Excel（2006〜2020 年度）の、事業者別の排出量。「*」は公表されていない値 #}

select
    cast(_unit as integer) as fiscal_year,
    "区分" as emitter_category,
    lpad("特定排出者コード", 9, '0') as emitter_code,
    "特定排出者名" as company_name,
    {%- for column, label in {
        'energy_co2': 'エネルギー起源CO2',
        'non_energy_co2': '非エネルギー起源CO2',
        'non_energy_co2_from_waste_use': '非エネルギー起源CO2（廃棄物の原燃料使用）',
        'ch4': 'CH4',
        'n2o': 'N2O',
        'hfc': 'HFC',
        'pfc': 'PFC',
        'sf6': 'SF6',
        'nf3': 'NF3',
        'energy_co2_before_allocation': 'エネルギー起源CO2（発電所等配分前）',
        'total': '合計',
        'adjusted': '調整後温室効果ガス排出量',
    }.items() %}
    try_cast("{{ label }}" as double) as {{ column }},
    {%- endfor %}
    "取得元" as source_url
from {{ ref('raw_greenhouse_gas_workbooks') }}
