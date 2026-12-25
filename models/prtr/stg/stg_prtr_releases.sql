{# 別紙。1 行が 1 つの届出の 1 物質。該当する（1）・該当しない（2）の列は、該当する名前の配列にまとめる #}

select
    "整理番号" as report_number,
    cast(_unit as integer) as fiscal_year,
    cast("別紙番号" as integer) as sheet_number,
    "物質の管理番号" as substance_number,
    "物質の名称" as substance_name,
    case "単位" when '1' then 'kg' when '2' then 'mg-TEQ' end as unit,
    cast(nullif("排出量：大気", '') as double) as release_to_air,
    cast(nullif("排出量：公共用水域", '') as double) as release_to_water,
    cast(nullif("排出量：土壌", '') as double) as release_to_soil,
    cast(nullif("排出量：埋立処分", '') as double) as release_to_landfill,
    cast(nullif("移動量：下水道", '') as double) as transfer_to_sewerage,
    cast(nullif("移動量：事業所の外", '') as double) as transfer_off_site,
    nullif("排出先の河川、湖沼、海域等の名称", '') as receiving_water,
    {{ checked_labels('埋立処分', ['安定型', '管理型', '遮断型']) }} as landfill_types,
    nullif("下水道終末処理施設の名称", '') as sewage_treatment_plant,
    if("廃棄物の処理方法：その他" is null, null, {{ checked_labels('廃棄物の処理方法', [
        '脱水・乾燥', '焼却・溶融', '油水分離', '中和', '破砕・圧縮', '最終処分', 'その他',
    ]) }}) as waste_treatment_methods,
    if("廃棄物の種類：その他" is null, null, {{ checked_labels('廃棄物の種類', [
        '燃え殻', '汚泥', '廃油', '廃酸', '廃アルカリ', '廃プラスチック類', '紙くず', '木くず', '繊維くず',
        '動植物性残さ', '動物系固形不要物', 'ゴムくず', '金属くず', 'ガラスくず・コンクリートくず・陶磁器くず',
        '鉱さい', 'がれき類', 'ばいじん', 'その他',
    ]) }}) as waste_types,
    "取得元" as source_url
from {{ ref('raw_prtr_releases') }}
