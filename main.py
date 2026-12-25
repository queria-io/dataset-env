"""環境省のデータパイプライン。

1. greenhouse_gas・prtr: 変わった年度のファイルを取得し、_source の表の行を入れ替える
2. plans: 行政事業レビューが挙げる計画・通知等の PDF を取得し、ページごとの本文の Parquet にする
3. dbt: dbt ビルド
"""

import logging

from dbt.cli.main import dbtRunner

from pipelines import greenhouse_gas, plans, prtr, white_papers
from shared.ingest import working_catalog

# dbt を読み込むとルートロガーが先に設定されるので、force で上書きする
logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)
logger = logging.getLogger("pipelines")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"], ["docs", "generate"]):
        if not dbt.invoke(command).success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def main():
    logger.info("1/3: greenhouse_gas・prtr")
    with working_catalog("env") as con:
        greenhouse_gas.load(con)
        prtr.load(con)
    logger.info("2/3: plans (行政事業レビューが挙げる計画・通知等)")
    plans.download_plans()
    plans.build_plans_parquet()
    logger.info("white_papers (白書)")
    white_papers.download_white_papers()
    logger.info("3/3: dbt build")
    dbt_build()


if __name__ == "__main__":
    main()
