"""配布元のページとファイルの取得で使う共通の関数。"""

import time
from urllib.request import Request

import pyarrow as pa

from shared.fetch import fetch, request

USER_AGENT = "queria-dataset-env (+https://queria.io/)"
# 続けて取得するときの間隔（秒）
INTERVAL = 1


def get(url: str) -> bytes:
    time.sleep(INTERVAL)
    return fetch(url, user_agent=USER_AGENT)


def version(url: str) -> str:
    """ファイルの ETag。差し替えられると変わる。"""
    time.sleep(INTERVAL)
    head = Request(url, method="HEAD", headers={"User-Agent": USER_AGENT})
    etag = request(head, lambda response: response.headers["ETag"])
    if not etag:
        raise ValueError(f"ETag が無い: {url}")
    return etag


def fiscal_year(era: str) -> int:
    """H13・R06 のような和暦の年度を西暦にする。"""
    return {"H": 1988, "R": 2018}[era[0].upper()] + int(era[1:])


def with_url(table: pa.Table, url: str) -> pa.Table:
    """行ごとに取得元の URL を付ける。"""
    return table.append_column("取得元", pa.array([url] * len(table), pa.string()))
