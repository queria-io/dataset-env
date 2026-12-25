"""温室効果ガス排出量算定・報告・公表制度の、事業者別・事業所別の排出量。

- 2021 年度から: 公表制度ウェブサイトの検索結果の CSV（事業者別と事業所別）
- 2006〜2020 年度: 集計結果資料の Excel（事業者別、ガスの種類別）

元表は配布元の列名のまま、値は文字列で持つ。
"""

import csv
import io
import re
import unicodedata
import zipfile
from pathlib import Path

import pyarrow as pa
from python_calamine import CalamineWorkbook

from pipelines.files import fiscal_year, get, version, with_url
from shared.ingest import ingest, write_batches

SEARCH = "https://eegs.env.go.jp/ghg-santeikohyo-result/search"
RESULTS = "https://policies.env.go.jp/earth/ghg-santeikohyo/"
# 検索ページの年度の選択肢には、CSV が空の 2020 年度より前も並ぶ
FIRST_SEARCH_YEAR = 2021
SEARCH_COLUMNS = [
    "法人番号", "特定排出者コード", "事業者・事業所名", "区分", "業種", "所在地",
    "温室効果ガス算定排出量(tCO2)", "ページ",
]  # fmt: skip

# Excel のシートの番号 → 特定排出者の区分。412 は 411 の列「発電所等配分前」と同じ値なので読まない
SHEETS = {
    "411": "特定事業所排出者",
    "421": "特定貨物輸送事業者",
    "422": "特定旅客輸送事業者",
    "423": "特定航空輸送事業者",
    "424": "特定荷主",
}
CODE, NAME = "特定排出者コード", "特定排出者名"
ENERGY, TOTAL = "エネルギー起源CO2", "合計"
BEFORE_ALLOCATION, ADJUSTED = "エネルギー起源CO2（発電所等配分前）", "調整後温室効果ガス排出量"
EMISSIONS = [
    ENERGY, "非エネルギー起源CO2", "非エネルギー起源CO2（廃棄物の原燃料使用）",
    "CH4", "N2O", "HFC", "PFC", "SF6", "NF3", BEFORE_ALLOCATION, TOTAL, ADJUSTED,
]  # fmt: skip


def parse_search_result(content: bytes) -> pa.Table:
    """ZIP の中の検索結果の CSV を表にする。"""
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        files = [archive.read(name).decode("utf-8-sig") for name in archive.namelist() if name.endswith(".csv")]
    tables = [rows for rows in (list(csv.reader(io.StringIO(text, newline=""))) for text in files) if rows[0] == SEARCH_COLUMNS]
    if len(tables) != 1 or len(tables[0]) < 2:
        raise ValueError("検索結果の CSV が無いか、列が変わった")
    return pa.table([pa.array(column, pa.string()) for column in zip(*tables[0][1:], strict=True)], names=SEARCH_COLUMNS)


def column_name(label: str) -> str | None:
    """Excel の見出しを年度によらない列名にする。排出量でない列は None。"""
    text = re.sub(r"\s|\(注\d\)", "", unicodedata.normalize("NFKC", label))
    if "参考" in text:
        return BEFORE_ALLOCATION
    if text.startswith("非エネルギー起源CO2"):
        return EMISSIONS[2] if "廃棄物" in text else EMISSIONS[1]
    if text.startswith("調整後"):
        return ADJUSTED
    if text.startswith(("排出量合計", "調整前")):
        return TOTAL
    if text.startswith(ENERGY):
        return ENERGY
    return text if text in EMISSIONS else None


def _text(value) -> str | None:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip() or None


def parse_sheet(rows: list[list], category: str) -> list[dict]:
    """事業者別のシートを行にする。見出しは「排出年度」で始まる行と、その次の行の 2 段。"""
    header = next(i for i, row in enumerate(rows) if re.sub(r"\s", "", str(row[0])) == "排出年度")
    labels = [str(lower or upper) for upper, lower in zip(rows[header], rows[header + 1], strict=True)]
    names = [column_name(label) for label in labels]
    # 値の 1 列目はどの年度もエネルギー起源 CO2。下の段の見出しが空の年度がある
    names[3] = ENERGY
    found = [name for name in names if name]
    if len(set(found)) != len(found) or (category == SHEETS["411"]) != (TOTAL in found):
        raise ValueError(f"{category} の見出しが想定と違う: {labels}")
    return [
        {"区分": category, CODE: _text(row[1]), NAME: _text(row[2])}
        | {name: _text(value) for name, value in zip(names, row, strict=True) if name}
        for row in rows[header + 2 :]
        if row[1] != "" and row[2] != ""
    ]


def parse_workbook(content: bytes) -> pa.Table:
    book = CalamineWorkbook.from_filelike(io.BytesIO(content))
    sheets = {name.split("_")[0]: name for name in book.sheet_names}
    rows = [
        row
        for number, category in SHEETS.items()
        for row in parse_sheet(book.get_sheet_by_name(sheets[number]).to_python(), category)
    ]
    return pa.table({name: pa.array([row.get(name) for row in rows], pa.string()) for name in ["区分", CODE, NAME, *EMISSIONS]})


def search_urls(html: str) -> dict[str, str]:
    """検索ページの年度の選択肢から、「年度 単位」→ CSV の URL を返す。"""
    years = [int(year) for year in re.findall(r'<option value="(\d{4})"', html)]
    urls = {
        f"{year} {kind}": f"{SEARCH}/download?repYear={year}&emitterType={kind}"
        for year in sorted(set(years))
        if year >= FIRST_SEARCH_YEAR
        for kind in ("corporate", "office")
    }
    if not urls:
        raise ValueError("検索ページに年度の選択肢が無い")
    return urls


def workbook_urls(html: str) -> dict[str, str]:
    """集計結果のページのリンクから、年度 → Excel の URL を返す。"""
    links = re.findall(r'href="(files/result/([hr]\d{2})/result-a[^"]*\.xlsx?)"', html)
    if len({era for _, era in links}) != len(links) or not links:
        raise ValueError(f"集計結果資料のリンクが想定と違う: {links}")
    return {str(fiscal_year(era)): RESULTS + path for path, era in links}


def load(con) -> None:
    searches = search_urls(get(SEARCH).decode())
    workbooks = workbook_urls(get(f"{RESULTS}result.html").decode())

    def fetch_search(unit: str, out: Path) -> None:
        write_batches([with_url(parse_search_result(get(searches[unit])), searches[unit])], out)

    def fetch_workbook(unit: str, out: Path) -> None:
        write_batches([with_url(parse_workbook(get(workbooks[unit])), workbooks[unit])], out)

    # 検索結果の CSV は更新の日時が分からないので、毎回取得する
    ingest("env._source.greenhouse_gas_search_results", dict.fromkeys(searches), fetch_search, con=con)
    ingest(
        "env._source.greenhouse_gas_workbooks",
        {year: version(url) for year, url in workbooks.items()},
        fetch_workbook,
        con=con,
    )
