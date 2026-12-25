{# 公表制度ウェブサイトの検索結果の CSV（2021 年度から）。事業者別と事業所別の行がある #}

select
    cast(split_part(_unit, ' ', 1) as integer) as fiscal_year,
    "区分" as emitter_category,
    if(regexp_full_match("法人番号", '[0-9]{13}'), "法人番号", null) as legal_entity_number,
    "特定排出者コード" as emitter_code,
    -- 事業所の行の名称は「事業者名 事業所名」。事業所名はページの URL の office にもある
    if("区分" = '事業所', split_part("ページ", '&office=', 2), null) as facility_name,
    if("区分" = '事業所', left("事業者・事業所名", -len(facility_name) - 1), "事業者・事業所名") as company_name,
    "業種" as industry,
    regexp_extract("所在地", '^.{2,3}?[都道府県]') as prefecture,
    substr("所在地", len(prefecture) + 1) as city_and_county,
    cast("温室効果ガス算定排出量(tCO2)" as double) as emissions_tco2,
    if("区分" = '事業所', split_part("ページ", '&office=', 1) || '&office=' || url_encode(facility_name), "ページ") as url,
    "取得元" as source_url
from {{ ref('raw_greenhouse_gas_search_results') }}
