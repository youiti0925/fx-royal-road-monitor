# 手順CX-2b の列の受け渡し(BQ・BM 用。実験・観測専用。勝ち負けは計算していない)

- ファイル: `research_pdca/v7_scenes/tables/step_cx2b_cols.csv.gz`(1 行目は # の注。`pd.read_csv(..., comment="#", dtype=str, keep_default_na=False)`)
- 鍵: `id`(重複なし)。相手は `tables/step_cy_trades.csv.gz` の `id`
- 行数: 2,799(step_cy_trades と同じ id の集まり)。欠けた行 0、下の列の空欄 0
- 最後の列(使うのはこれ):
  - `K25_fix`(2 回目の直し)。○249・×167・対象外2383
  - `K02_fix`。○2440・分からない359
  - `K03_fix`。○2735・×64
- 前の答え(比べるだけ): `K25_pair`(元)、`K25_fix1`(1 回目の直し。使わない)、`K02_old`、`K03_old`
- 足した 55 行(step_cm_trades に無い id): 値あり。K02 ○48・分からない7 / K03 ○54・×1 / K25 ○4・×2・対象外49
- 三角 106 行(形 = c): 値あり。K02 ○89・分からない17 / K03 ○106 / K25 ○106(×は 1 つも無いので、この列は三角の中では差が出ない)
- 作り方: `code/step_cx2b.py`(k25 / news / merge)。step_cy_trades は書き換えていない
