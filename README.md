# 環境省

環境省が公表するデータと資料を収録した Queria のデータセット（`queria/env`）です。

## 温室効果ガス排出量（greenhouse_gas）

[温室効果ガス排出量算定・報告・公表制度](https://policies.env.go.jp/earth/ghg-santeikohyo/)で、排出量の多い事業者が国に報告した値です。

| テーブル | 内容 |
| --- | --- |
| `greenhouse_gas.company_emissions` | 事業者別の排出量（2006 年度から） |
| `greenhouse_gas.company_emissions_by_gas` | 事業者別・ガスの種類別の排出量（2006〜2020 年度） |
| `greenhouse_gas.facility_emissions` | 事業所別の排出量（2021 年度から） |

- 1 つの事業者が複数の区分（特定事業所排出者・特定荷主など）で報告していると、区分ごとに行があります。合計するときは `emitter_category` で絞ってください
- 法人番号は 2023 年度からほぼ全部の行にあります。前の年度には `emitter_code` で結んで付けられます

## 化学物質の排出量・移動量（prtr）

[PRTR 制度](https://www.env.go.jp/chemi/prtr/risk0.html)で事業所が届け出た値です（2001 年度から）。

| テーブル | 内容 |
| --- | --- |
| `prtr.facilities` | 届出をした事業所。名前・所在地・業種・従業員数 |
| `prtr.releases_and_transfers` | 物質ごとの排出量（大気・水域・土壌・埋立）と移動量（下水道・事業所の外） |
| `prtr.facility_industries` | 事業所の業種。主たる業種と、ほかの業種 |

- 3 つのテーブルは `report_number` で結べます。番号は年度ごとに変わります
- 単位はダイオキシン類が mg-TEQ、ほかの物質が kg です
- 届出者の代表者の氏名は収録していません

```sql
-- 2024 年度に大気への排出量が多い事業所
SELECT f.company_name, f.facility_name, f.prefecture, sum(r.release_to_air) AS kg
FROM env.prtr.releases_and_transfers AS r
JOIN env.prtr.facilities AS f USING (report_number)
WHERE r.fiscal_year = 2024 AND r.unit = 'kg'
GROUP BY ALL
ORDER BY kg DESC
LIMIT 10
```

## 白書（white_papers）

2021 年（令和3年版）からの環境白書・循環型社会白書・生物多様性白書の PDF を収録しています。

| テーブル | 内容 |
| --- | --- |
| `white_papers.documents` | 1 行が 1 つの PDF の URL。白書の名前・年版・題名・原本 |
| `white_papers.pages` | 1 行が 1 ページの文字起こし |

- PDF の原本をアセットとして保存しています（`asset_sha256`）。図表には環境省以外の著作物が含まれることがあります
- 文字の入っていないページは、国立国会図書館の [NDLOCR-Lite](https://github.com/ndl-lab/ndlocr-lite)（CC BY 4.0）で読んでいます（`transcription` が `ocr`）
- 府省のサイトに PDF が載っている年版だけを収録しています。国立国会図書館のアーカイブに移った年版は含みません
- 取り込みは dataset-shared の `white_papers.py` で行います。1 秒に 1 回の頻度で、新しい年版から取得します

## 計画・通知等（plans）


[行政事業レビュー見える化サイト](https://rssystem.go.jp)のレビューシート（政策・施策、法令等、2024 年度から）が「関係する計画・通知等」に挙げる URL のうち、環境省のサイト（www.env.go.jp）の PDF を取得し、ページごとの本文にしています。

| テーブル | 内容 |
| --- | --- |
| `plans.documents` | 1 行が 1 つの計画・通知等の PDF の URL。名前・sha256・ページ数・取得日時 |
| `plans.pages` | 1 行が 1 ページ。PDF から取り出して NFKC で正規化した本文 |

- 文字コードの対応表が無いフォントの文字は、Adobe-Japan1 の CID とみなして文字に戻しています（`cid_repaired_chars`）
- ほかのサイトの文書と HTML のページは入っていません。シートの URL のうち、取得できなかったもの（リンク切れなど）と開けない PDF も入っていません
- 全文検索の索引は持っていません。`plans.pages` の `text` を検索してください
- 取得と Parquet 化は dataset-shared の `review_plans.py` で行います。PDF は 1 秒に 1 回の頻度で取得します

## 出典と利用条件

- 行政事業レビュー見える化サイト（https://rssystem.go.jp）のレビューシートの URL を使っています
- 各データと資料は環境省のウェブサイト（https://www.env.go.jp/）のコンテンツで、[公共データ利用規約（第 1.0 版）](https://www.env.go.jp/mail.html)に従います。使うときは出典と加工したことを書いてください
- 図表には環境省以外の著作物が含まれることがあります。計画・通知等は本文の文字だけを持ち、PDF の原本は保存していません

## ビルド

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 初回のみ。更新は git -C shared pull
uv sync
bash scripts/build.sh
```

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
