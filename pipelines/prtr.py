"""PRTR（化学物質排出移動量届出制度）の、個別事業所のデータ。

年度ごとの ZIP に、事業所（本紙）・物質ごとの排出量と移動量（別紙）・従たる業種（他業種）の
テキストが入っている。見出しの行は無く、列の順は同じ ZIP の「はじめに」に書かれている。
届出者の代表者の氏名は取り込まない。
"""

import csv
import io
import re
import zipfile
from functools import cache
from pathlib import Path

import pyarrow as pa

from pipelines.files import fiscal_year, get, version, with_url
from shared.ingest import ingest, write_batches

PAGE = "https://www.env.go.jp/chemi/prtr/kaiji/index.html"
DATA = "https://www.env.go.jp/chemi/prtr/kaiji/data/"

REPRESENTATIVE = "届出者：代表者の氏名"
LEGAL_ENTITY_NUMBER = "事業所：事業者の法人番号"
FACILITY = [
    "整理番号", "排出年度", "届出先", "提出先", "届出者：氏名又は名称", REPRESENTATIVE,
    "届出者：郵便番号", "届出者：都道府県", "届出者：市区町村", "届出者：町域名",
    "事業所：事業者の名称", LEGAL_ENTITY_NUMBER, "事業所：前回の届出における事業者の名称",
    "事業所：事業所の名称", "事業所：前回の届出における事業所の名称",
    "事業所：郵便番号", "事業所：都道府県", "事業所：市区町村", "事業所：町域名",
    "従業員の数", "主たる業種：業種名", "主たる業種：業種コード", "届出物質数",
]  # fmt: skip
LANDFILL = ["埋立処分：安定型", "埋立処分：管理型", "埋立処分：遮断型"]
RELEASE = [
    "整理番号", "別紙番号", "物質の名称", "物質の管理番号", "単位",
    "排出量：大気", "排出量：公共用水域", "排出先の河川、湖沼、海域等の名称", "排出量：土壌", "排出量：埋立処分", *LANDFILL,
    "移動量：下水道", "下水道終末処理施設の名称", "移動量：事業所の外",
]  # fmt: skip
# 2009 年度までは、下水道終末処理施設の名称と、廃棄物の処理方法・種類の列が無い
OLD_RELEASE = [name for name in RELEASE if name != "下水道終末処理施設の名称"]
WASTE = [
    *(f"廃棄物の処理方法：{name}" for name in (
        "脱水・乾燥", "焼却・溶融", "油水分離", "中和", "破砕・圧縮", "最終処分", "その他",
    )),
    *(f"廃棄物の種類：{name}" for name in (
        "燃え殻", "汚泥", "廃油", "廃酸", "廃アルカリ", "廃プラスチック類", "紙くず", "木くず", "繊維くず",
        "動植物性残さ", "動物系固形不要物", "ゴムくず", "金属くず", "ガラスくず・コンクリートくず・陶磁器くず",
        "鉱さい", "がれき類", "ばいじん", "その他",
    )),
]  # fmt: skip

# ファイルの名前の始まり → 元表の名前と、列の数ごとの列名
FILES = {
    "本紙": ("prtr_facilities", [FACILITY, [name for name in FACILITY if name != LEGAL_ENTITY_NUMBER]]),
    "別紙": ("prtr_releases", [RELEASE + WASTE, OLD_RELEASE]),
    "他業種": ("prtr_other_industries", [["整理番号", "業種名", "業種コード"]]),
}


def parse(text: str, layouts: list[list[str]]) -> pa.Table:
    """列の数が合う列名を付けて表にする。値は文字列のまま。"""
    rows = list(csv.reader(io.StringIO(text, newline="")))
    names = next((names for names in layouts if len(names) == len(rows[0])), None)
    if names is None:
        raise ValueError(f"列の数が想定と違う: {len(rows[0])}")
    columns = dict(zip(names, zip(*rows, strict=True), strict=True))
    return pa.table({name: pa.array(columns.get(name) or [None] * len(rows), pa.string()) for name in layouts[0] if name != REPRESENTATIVE})


def read_member(content: bytes, kind: str) -> str:
    """kind で始まるデータのファイルの中身。見出しだけのファイル（タイトル）は除く。"""
    pattern = re.compile(rf"(.*/)?{kind}(_\d{{4}}把握)?\.txt")
    with zipfile.ZipFile(io.BytesIO(content), metadata_encoding="cp932") as archive:
        found = [name for name in archive.namelist() if pattern.fullmatch(name)]
        if len(found) != 1:
            raise ValueError(f"{kind} のファイルが 1 つに決まらない: {found}")
        return archive.read(found[0]).decode("cp932")


def data_urls(html: str) -> dict[str, str]:
    """ページのリンクから、年度 → ZIP の URL を返す。ホスト名に誤記のあるリンクがあるので、ファイル名だけを読む。"""
    eras = re.findall(r'href="[^"]*/([HR]\d{2})PRTRdata\.zip"', html)
    if not eras:
        raise ValueError("個別事業所のデータのリンクが無い")
    return {str(fiscal_year(era)): f"{DATA}{era}PRTRdata.zip" for era in eras}


def load(con) -> None:
    urls = data_urls(get(PAGE).decode())
    versions = {year: version(url) for year, url in urls.items()}
    # 元表 3 つを同じ ZIP から作るので、取得した中身（全年度で 100MB ほど）を持っておく
    content = cache(get)

    for kind, (name, layouts) in FILES.items():

        def fetch_unit(year: str, out: Path, kind=kind, layouts=layouts) -> None:
            table = parse(read_member(content(urls[year]), kind), layouts)
            write_batches([with_url(table, urls[year])], out)

        ingest(f"env._source.{name}", versions, fetch_unit, con=con)
