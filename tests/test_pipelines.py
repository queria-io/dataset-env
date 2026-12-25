import io
import zipfile

import pytest

from pipelines import greenhouse_gas, prtr
from pipelines.files import fiscal_year


def archive(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as target:
        for name, content in files.items():
            target.writestr(name, content)
    return buffer.getvalue()


def test_fiscal_year():
    assert [fiscal_year(era) for era in ("H13", "h30", "R01", "r06")] == [2001, 2018, 2019, 2024]


def test_search_result():
    header = ",".join(greenhouse_gas.SEARCH_COLUMNS)
    row = "1234567890123,000000001,A社 本社工場,事業所,鉄鋼業,東京都千代田区,10,https://example.com"
    content = archive({"a/result.csv": f"\ufeff{header}\r\n{row}\r\n".encode(), "readme.csv": "説明".encode("utf-8-sig")})
    assert greenhouse_gas.parse_search_result(content).to_pylist()[0]["所在地"] == "東京都千代田区"
    with pytest.raises(ValueError):
        greenhouse_gas.parse_search_result(archive({"a/result.csv": header.encode()}))


@pytest.mark.parametrize(
    ("label", "name"),
    [
        ("非ｴﾈﾙｷﾞｰ\n起源CO2", "非エネルギー起源CO2"),
        ("非ｴﾈﾙｷﾞｰ起源CO2\n(廃棄物の原燃料使用(注１))", "非エネルギー起源CO2（廃棄物の原燃料使用）"),
        ("＜参考＞\nｴﾈﾙｷﾞｰ起源CO2\n(発電所等配分前)", "エネルギー起源CO2（発電所等配分前）"),
        ("調整前温室効果ガス排出量(注３)", "合計"),
        ("排出量\n合計", "合計"),
        ("関連情報提出の有無", None),
    ],
)
def test_column_name(label, name):
    assert greenhouse_gas.column_name(label) == name


def test_sheet_without_first_label():
    rows = [
        ["（４）事業者別排出量", "", "", "", ""],
        ["排出\n年度", "特定排出\n者コード", "特定排出者名", "温室効果ガス算定排出量（単位：tCO2）", "合計(tCO2)"],
        ["", "", "", "", "調整前温室効果ガス排出量(注３)"],
        [2018.0, 10634275.0, "A社", 10.0, 12.5],
        ["", "", "", "", ""],
    ]
    assert greenhouse_gas.parse_sheet(rows, "特定事業所排出者") == [
        {"区分": "特定事業所排出者", "特定排出者コード": "10634275", "特定排出者名": "A社", "エネルギー起源CO2": "10", "合計": "12.5"}
    ]


def test_urls():
    assert list(greenhouse_gas.search_urls('<option value="2021">2021<option value="2020">')) == ["2021 corporate", "2021 office"]
    assert greenhouse_gas.workbook_urls('<a href="files/result/h30/result-a_H30_20231027.xlsx">') == {
        "2018": "https://policies.env.go.jp/earth/ghg-santeikohyo/files/result/h30/result-a_H30_20231027.xlsx"
    }
    assert prtr.data_urls('<a href="https://typo.example/chemi/prtr/kaiji/data/H17PRTRdata.zip">') == {
        "2005": "https://www.env.go.jp/chemi/prtr/kaiji/data/H17PRTRdata.zip"
    }


def test_prtr_member():
    content = archive({"H19/本紙_2007把握.txt": "値".encode("cp932"), "H19/本紙_タイトル（旧様式）.txt": b"x"})
    assert prtr.read_member(content, "本紙") == "値"


def test_prtr_representative_is_dropped():
    _, layouts = prtr.FILES["本紙"]
    old = prtr.parse(",".join(f'"{i}"' for i in range(22)) + "\r\n", layouts)
    new = prtr.parse(",".join(f'"{i}"' for i in range(23)) + "\r\n", layouts)
    assert prtr.REPRESENTATIVE not in new.column_names and old.column_names == new.column_names
    assert old["事業所：事業者の法人番号"].to_pylist() == [None] and old["届出物質数"].to_pylist() == ["21"]
    assert new["事業所：事業者の法人番号"].to_pylist() == ["11"] and new["届出物質数"].to_pylist() == ["22"]
    with pytest.raises(ValueError):
        prtr.parse('"1","2"\r\n', layouts)
