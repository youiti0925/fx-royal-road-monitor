# 第 2 周 実装計画（CYCLE2_PLAN）

- 作成日: 2026-12-23 / 対象ブランチ: `claude/initial-scaffold-setup-naMYM` / 起点コミット: `786f3e0`
- この文書は **拘束力のある機械的な計画**です。実装者は 1 段階ずつ、この文書に書いてある通りに作ります。
  書いていないことを足さない。書いてあることを省かない。迷ったら実装を止めて、迷った点を報告に書く。
- 文章は日本語、識別子（ファイル名・関数名・列名）は英語。
- **[C2決定]** = 設計書・補遺・過去アプリに根拠が無く、この計画が決めた値。理由は `docs/DECISIONS.md` の C2-xx。
- 出典の略記: 設計 = `docs/DESIGN_v2.md`、補遺 = `docs/DESIGN_v2_addendum.md`、C1 = `docs/CYCLE1_PLAN.md`、
  総括 = `docs/PRIOR_APPS_REVIEW.md`、T = `/home/user/youiti0925/test`（読むだけ）、K = `/home/user/youiti0925/kabu`（読むだけ）。
- すべての結果は **暫定**です（データは yfinance、bid/ask なし、コストは仮定、イベント表は owner 未確認）。

---

## 0. 全段階に共通の決まり

### 0.1 目的と教義（変えない）

owner の目的は「勝率が高い方法を見つけて地味にお金を増やす」。教義は第 1 周と同じ:

1. 技術要素は戦略ではなく **因子**。優位は **重なり** にある。トリガは汎用。
2. **行を消さない**（`dup_of`・`NO_ENTRY`・`UNEVALUABLE` も残す）。関門は列であって絞り込みではない。
3. 勝率は必ず **損益分岐の勝率・純期待値・件数・区間** と並べて出す。
4. ファンダメンタルと上位足が最上位の原則。
5. 計算はすべて因果的（足 k の判断は足 0..k だけを読む。ENTRY は次の足の始値）。
6. 損切りと利確が同じ足 = 損切り。コストは **仮定**。

### 0.2 絶対の決まり（破ったら作り直し）

1. **追加のみ**。既存モジュールの動作は変えない。変更してよい既存ファイルは §0.6 の表にあるものだけ。`docs/SPEC.md` は編集しない。
2. コードとテストは **ネットワークに触れない**。
3. 乱数は `np.random.default_rng(seed)` の決定的な seed だけ。出力に時刻・ホスト名・所要時間を入れない。
4. 証拠なしに「できた」と言わない。報告には実行したコマンドと出力の末尾をそのまま貼る。失敗・スキップは書く。
5. **結果を見てからパラメータ・閾値・仮説を変えない。** この文書の数値を変える必要が出たら、止めて報告する。
6. コミットは `git add <個別のパス>`（`-A` 禁止）。メッセージの最後の 2 行は指定の 2 行（オーケストレータの指示に従う）。ブランチを作らない。push しない。
7. テストの基準: `python3 -m pytest -p no:warnings 2>&1 | tail -1` が起点で `409 passed`（約 4.5 分。`-q` を付けない）。
   **この数は減らさない。** コミット `786f3e0` にあったテストファイルは弱めない・消さない（拡張は §0.6 にあるものだけ）。
8. `src/fx_monitor/{market,structure,research}` の新しいコード: 標準ライブラリ + numpy だけ。
   `pandas / scipy / requests / yfinance / urllib / hypothesis` を import しない。安全 lint の語（`.github/workflows/safety_lint.yml` の 4 本の正規表現）を
   識別子・コメント・文字列のどこにも書かない（`tests/test_safety_lint_c1.py` が `research/` 以下を再帰的に検査する）。
9. `/home/user/youiti0925/test` と `/home/user/youiti0925/kabu` の中には **何も書かない**。
10. `research_state/c1/` と第 1 周の事前登録（`research_state/c1/prereg/*.json`）は変えない。第 1 周のテストがバイト単位で比較している
    `research/exits.py` の `EXITS`、`research/factor_registry.py` の `REGISTRY`、`research/splits.py`、`research/analysis.py` の `plan_json`、
    `research/params.py` の値は **1 文字も変えない**。第 2 周の値はすべて新しいモジュールに置く。
11. **LOCKBOX（1 時間足の最後の 24 週）は第 2 周では開けない。** 読むコードの経路を作らない（§3.3）。

### 0.3 置き場所（新しいパッケージ）

| 置き場所 | 中身 | 段階 |
|---|---|---|
| `src/fx_monitor/market/event_coverage.py` | イベント表の範囲申告と合成 | 1 |
| `src/fx_monitor/research/c2/` | 第 2 周の研究コード（下の表） | 1〜3 |
| `src/fx_monitor/tools/research2_prereg.py` / `research2_build.py` / `research2_report.py` | 入口 | 1 / 3 / 3 |
| `src/fx_monitor/execution/` | 隔離した実行パッケージ（模擬のみ） | 4 |
| `scripts/crosscheck_legacy.py` | 旧アプリとの突き合わせ（`src/` の外） | 5 |
| `research_state/c2/prereg/` | 第 2 周の事前登録 | 1・2 |
| `research_state/c2/{p_m5,p_h1}/{discovery,validation}/` | 表と集計 | 3 |
| `docs/research/report_c2.md` | 報告 | 3 |
| `tests/research_c2/`、`tests/execution/`、`tests/scripts/` | テスト | 1〜5 |

`research/c2/` のモジュール:

| ファイル | 段階 | 役割 |
|---|---|---|
| `__init__.py` | 1 | 空（docstring だけ） |
| `provenance.py` | 1 | run_id・git_sha・schema_version・入力ハッシュ。読む側で強制 |
| `profiles.py` | 1 | `Profile`（P_M5 / P_H1）、区分、月・週・日のブロック、ストアと文脈の作り方 |
| `exits_c2.py` | 1 | プロファイル別の出口 |
| `stats_c2.py` | 1 | 2 種類のブロックの区間、MDE、候補の関門 |
| `baseline_c2.py` | 1 | 公平なランダム基準 |
| `triggers_c2.py` | 1（2 で拡張） | プロファイル対応のトリガ探し |
| `prereg_c2.py` | 1（2 で拡張） | 事前登録 JSON の生成とハッシュ |
| `lines.py` / `line_machine.py` | 2 | 斜め線の対象・プラセボ・状態機械 |
| `channels.py` | 2 | チャネル／収束 |
| `patterns_c2.py` | 2 | ダブル／トリプル／三尊とネックライン抜け |
| `divergence.py` | 2 | 両方向の RSI ダイバージェンス |
| `legacy_vote.py` | 2 | 4 指標の多数決（基準トリガ） |
| `params_c2.py` | 2 | 段階 2 の定数（事前登録する） |
| `factors_c2.py` / `registry_c2.py` | 2 | 第 2 周の因子の列と台帳 |
| `table_c2.py` | 3 | 表の作成 |
| `analysis_c2.py` | 3 | 仮説の検定・候補・検証 |
| `gate_effect.py` / `concentration.py` | 3 | 関門の効果の表／偏りの警告 |
| `report_c2.py` | 3 | 日本語の報告 |

### 0.4 段階と件数

| 段階 | 内容 | 新規 src | 新規 tests | 変更する既存ファイル | その他の新規 |
|---|---|---|---|---|---|
| 1 | 修理と配管 | 10 | 9 | 0 | `owner_inputs/event_coverage.json`、`research_state/c2/prereg/` 5 個 |
| 2 | 新しいトリガ対象と因子 | 9 | 9 | 3（`triggers_c2.py`、`prereg_c2.py`、`tests/research_c2/test_prereg_c2.py`: 段階 1 で作った物の拡張） | `research_state/c2/prereg/` 2 個 |
| 3 | 長期の設定・検定・報告 | 7 | 7 | 0 | `research_state/c2/p_*/…`、`docs/research/report_c2.md` |
| 4 | 実行パッケージ | 10 | 9（+ `__init__.py`） | 4（`safety_lint.yml`、`README.md`、`.env.example`、`pyproject.toml`）+ 追補 6 | — |
| 5 | 旧アプリとの突き合わせ | 1（`scripts/`） | 2 | 0 | `docs/research/crosscheck_legacy.md` |

各段階の終わりに **その段階のコミット**を作る。段階 1 と段階 2 は「コード」と「事前登録」を **別のコミット**にする（§1.9、§2.10）。

### 0.5 共通の完了コマンド（全段階の最後に実行して出力を報告に貼る）

```bash
cd /home/user/fx-royal-road-monitor
python3 -m pytest -p no:warnings 2>&1 | tail -1          # 件数は段階ごとの下限以上
git status --short                                       # 計画にないファイルが無いこと
python3 -m pytest -p no:warnings tests/test_safety_lint_c1.py 2>&1 | tail -1
! grep -rnE "^\s*(import|from)\s+(pandas|scipy|requests|yfinance|urllib|hypothesis)" src/fx_monitor/market src/fx_monitor/structure src/fx_monitor/research
git diff --stat 786f3e0 -- docs/SPEC.md research_state/c1 src/fx_monitor/research/exits.py src/fx_monitor/research/factor_registry.py src/fx_monitor/research/splits.py src/fx_monitor/research/params.py src/fx_monitor/live/safety_guard.py | tail -1   # 何も出ないこと
```

テスト件数の下限: 段階 1 終了 ≥ 409 + 45、段階 2 ≥ 409 + 85、段階 3 ≥ 409 + 110、段階 4 ≥ 409 + 150、段階 5 ≥ 409 + 155。

### 0.6 変更してよい既存ファイル（これ以外は触らない）

| ファイル | 段階 | 変更 |
|---|---|---|
| `.github/workflows/safety_lint.yml` | 4 | §4.9 の通り（1 本目に除外を 1 つ、手順を 3 つ追加） |
| `README.md` | 4 | §4.10 の通り |
| `.env.example` | 4 | §4.10 の通り |
| `pyproject.toml` | 4 | `[project.scripts]` に 1 行（§4.8） |
| `docs/DESIGN_v2.md`、`docs/DESIGN_v2_addendum.md`、`docs/doctrine_v7.md`、`src/fx_monitor/live/__init__.py`、`.claude/commands/royal-road-check.md`、`docs/CYCLE1_PLAN.md` | 4 | 日付つきの追補を **末尾または該当箇所の直後に足すだけ**（既存の文を消さない。§4.10） |
| `docs/DECISIONS.md` | 全 | 実装中に計画から外れた点を C2-xx の続き番号で追記 |

`docs/SPEC.md`、`src/fx_monitor/live/safety_guard.py`、`tests/test_safety_lint_c1.py` は **変更しない**。

### 0.7 用語

- **プロファイル**: 研究の設定 1 組。`P_M5`（5 分足・15 分足のトリガ、上位足 H1/H4/D1）と `P_H1`（1 時間足のトリガ、上位足 H4/D1/W1）。
- **土台の足**: 約定と出口を判定する足。P_M5 は M5、P_H1 は H1。
- **主要行**: `source` が対象のもの、`dup_of` が空、`overlap` でない、`outcome` が `CLOSED`、主軸の出口、コスト `x1`（第 1 周の `analysis.main_rows` と同じ）。
- **ブロック A / B**: 区間を作る塊。P_M5 は A = 週・B = 日。P_H1 は A = 月・B = 週。
- **公平な基準**: §1.6 のランダム基準。
- **エピソード**: `(tf, kind, side, object_id)` が同じ行の集まり（総括 L28）。

---

## 0A. データの実測（2026-12-23 に計画者が実行。数字は固定）

実行したもの: `/tmp/claude-0/s/297670254253/scratchpad/plan2/inspect_h1.py`、`est_h1.py`、`feas.py`、`null.py`、`trunc.py`（使い捨て。リポジトリには入れない）。

### 0A.1 1 時間足ファイル `data/ohlc/yf_eurusd_h1_730d_20261222.csv`

| 項目 | 値 |
|---|---|
| 本数 | 17,256（2024-03-06T00:00Z 〜 最後の足の終値 2026-12-22T16:00Z） |
| 年ごとの本数 | 2024: 5,101 / 2025: 6,175 / 2026: 5,980 |
| 足の間隔 | 3600 秒ちょうど 17,098 か所、週末の窓 146 か所、**平日の欠け 11 か所（最大 14 時間）** |
| ATR14（pips）5/25/50/75/95% | 6.8 / 8.7 / 10.6 / 13.4 / 19.3 |
| 足の値幅（pips）5/25/50/75/95% | 3.5 / 5.9 / 9.3 / 14.0 / 26.6。高値 = 安値の足 0.74%、ヒゲなしの足 7.4% |
| H4 | 4,344 本、ATR 中央値 23.4 pips、ATR が有効になるのは 2024-03-21 から |
| D1 | 725 本、ATR 中央値 66.4 pips、有効は 2024-06-11 から。**EMA200 は使えない**（有効な本数が足りない） |
| W1 | 146 本、ATR 中央値 150.5 pips、**ATR が有効になるのは 2025-07-06 から** |
| 波のピボット数（段 s / m / l） | H1: 3,196 / 1,182 / 396、H4: 796 / 259 / 75、D1: 114 / 31 / 12 |

### 0A.2 既存コードが 1 時間足でそのまま動くことの確認

- `LevelBook(ctx, "H1")`・`levels_asof`・`compute_factors`・`simulate(h1, …)` は、M5 を空にしたストアでそのまま動いた（`feas.py`）。
  `gap_flags` と `sim` の窓の判定は「次の足の始値 − この足の終値 > 1800 秒」なので、連続した 1 時間足では窓にならない。
- 動かなかったのは `research/triggers.py` の `_bar_triggers` と `find_triggers`（`P.TIMEOUT_BARS["H1"]` が無い、M5 の最後の足を読む）、
  `baseline.bar_outcome_table`（M5 固定）、`context.build_context`（M5 の指標を作る）、`asof.build_store`（M5 必須）。**この 4 つは §1.4・§1.6 で C2 版を作る**（元は変えない）。
- `simulate` は切り詰めに対して確定的: 400 個のトリガ × 2 出口で、切り詰めた足で最初に `CLOSED` になった結果は 566/566 で全データの結果と一致（`trunc.py`）。段階 4 はこれに依存する。

### 0A.3 1 時間足のトリガ件数の見積もり（発見期間 72 週。既存の水準機械をそのまま回した実測）

| トリガ | 全行（本物） | 足・向きごとの代表（本物） | 代表（プラセボ） |
|---|---|---|---|
| B1_TOUCH | 7,631 | 4,656 | 3,818 |
| T3_REJECTION | 4,005 | 1,850 | 1,580 |
| B2_BREAK | 5,709 | 2,231 | 2,013 |
| T2_BREAK_CONFIRM | 2,412 | 960 | 866 |
| T1_BREAK_RETEST | 2,634 | 1,149 | 1,035 |
| LEGACY_VOTE（多数決の立ち上がり） | — | **54**（BUY の足 43、SELL の足 55） | — |

- 代表から「保有中に始まる行」を除くと主要行はさらに減る。固定 20/20 pips の保有は数時間〜2 日なので、主要行は代表の 3〜5 割と見込む（**見積もりであり、合否には使わない**）。
- 1 時間足のトリガの損切り幅（構造の損切り）: 5/25/50/75/95% = 8.3 / 13.4 / 20.1 / 30.8 / 53.5 pips。中央値が 20 pips なので主軸の出口を 20/20 にした（§0B.3）。
- owner の線（`owner_line_state`）: 1 時間足 2,000 本で 316 本の別々の線（0.35 ms/本）。発見期間 8,500 本で約 1,300 本の線を見込む。
- LEGACY_VOTE は **約 54 件しかない**。件数 30 以上 100 未満の「参考」欄になり、MDE は大きい（±0.35R 前後）。採用候補にはしない（§3.4）。

### 0A.4 ランダムウォークでの確認（`null.py`。合成 M5 6,000 本 × seed 0,1,2、コスト 0、出口 `X_P10_10`）

| トリガ | 件数 | 平均 R | 標準誤差 | z |
|---|---|---|---|---|
| B1_TOUCH | 5,390 | −0.0160 | 0.0136 | −1.17 |
| B2_BREAK | 4,049 | +0.0012 | 0.0157 | +0.08 |
| T1_BREAK_RETEST | 2,047 | +0.0054 | 0.0221 | +0.24 |
| T2_BREAK_CONFIRM | 1,945 | +0.0077 | 0.0227 | +0.34 |
| T3_REJECTION | 2,545 | +0.0145 | 0.0198 | +0.73 |

既存の 5 種類はすべて |z| ≤ 3 に入る。§1.8 のテストの許容値（3 標準誤差）はこの実測の後に決めたものではなく、指示の値（約 3 SE）をそのまま使い、
既存のトリガが通ることを確かめただけ。

### 0A.5 イベント表

- `owner_inputs/history_events.csv`: 45 行、2026-09-28 〜 2026-12-23、S 18 / A 17 / B 10。README によれば **S は期間内で完全、A・B は不完全**。
- `owner_inputs/history_events_long.csv`: 204 行、2024-03-01 〜 2026-12-23、**S だけ**（雇用統計 33、米 CPI 33、FOMC 23 回 × 3 行、ECB 23 回 × 3 行）。
  発表時刻の数は 33 + 33 + 23×2 + 23×2 = 158。7 行は時刻が未確認（`checked_by` の末尾 `_time_unverified`）。AI の司令塔が作った下書きで、owner の確認待ち。
- 範囲の申告ファイルはまだ無い。段階 1 が §1.2 の形式で作る。

---

## 0B. プロファイル・区分・コスト（事前登録する値）

### 0B.1 `Profile` の値

| 項目 | `P_M5` | `P_H1` | 根拠 |
|---|---|---|---|
| `base_tf` | `"M5"` | `"H1"` | — |
| `trigger_tfs` | `("M5","M15")` | `("H1",)` | C1 §3.4 / 指示 |
| `htf_tfs` | `("H1","H4","D1")` | `("H4","D1","W1")` | 指示 |
| `wave_tfs` | `("M5","M15","H1")` | `("H1","H4","D1")` | [C2決定] C2-05 |
| `ind_tfs` | `("M5","M15","H1","H4","D1")` | `("H1","H4","D1","W1")` | 同上 |
| `timeout_bars` | `{"M5":96,"M15":48}` | `{"H1":48}` | C1 `params.TIMEOUT_BARS` / [C2決定] C2-06（48 本 = 2 取引日） |
| `primary_exit` | `"X_P10_10"` | `"X_H20_20"` | C1 / [C2決定] C2-07 |
| `block_a` / `block_b` | `"week"` / `"day"` | `"month"` / `"week"` | 指示 |
| `baseline_max_days` | 28 | 90 | C1 `BASELINE_MAX_DAYS` / [C2決定] C2-08 |
| `baseline_exits` | `("X_P10_10",)` | `("X_H20_20","X_HA10_10")` | [C2決定] |
| `lockbox` | なし | あり | §0B.2 |

`P_H1` のストアは `H1,H4,D1,W1` に加えて、**空の `M5` と `M15`**（足 0 本、`waves=None`）を持つ。`structure/level_sets.py` の `SWING_TF` が
`"M5"` を引くためで、空なら `SW_LTF` 系統の水準は出ない（`SW_HTF` = H1 の波は出る）。これは実測済み（§0A.2）。
P_H1 では `SW_LTF` の列はすべて None になる。それは正しい（報告の因子表から外す）。

### 0B.2 区分の日付（実ファイルから計算。境界は NY 日曜 17:00）

**P_H1**（`data/ohlc/yf_eurusd_h1_730d_20261222.csv`）

| 区分 | 始まり（UTC） | epoch 秒 | 週数 | H1 の本数 | 月ブロック数 | 値動き（始値 → 終値、pips） | 範囲 |
|---|---|---|---|---|---|---|---|
| WARMUP | 2024-03-06T00:00Z | 1709683200 | 26 | 3,044 | — | — | — |
| DISCOVERY | 2024-09-01T21:00Z | 1725224400 | 72 | 8,500 | 17 | 1.1050 → 1.1604（+554） | 1.0182 〜 1.1919（下げて上げる両方を含む） |
| VALIDATION | 2026-01-18T22:00Z | 1768773600 | 24 | 2,820 | 7 | 1.1628 → 1.1440（−188） | 1.1329 〜 1.2085 |
| LOCKBOX | 2026-07-05T21:00Z | 1783285200 | 24 | 2,892 | 6 | 1.1440 → 1.0709（−731） | 1.0666 〜 1.1715 |
| データの終わり | 2026-12-22T16:00Z | 1797955200 | — | — | — | — | — |

- WARMUP を 26 週にした理由: D1 の ATR（有効 2024-06-11）と D1 の SMA75（75 本 ≈ 2024-06-20）、W1 の SMA20（20 週）が発見期間の最初から有効になる。
  W1 の ATR は 2025-07-06 まで None（そのまま None として扱う）。
- 72 / 24 / 24 週 = 60% / 20% / 20%。[C2決定] C2-03。
- **LOCKBOX の汚れの申告**: LOCKBOX の暦の期間（2026-07-05 〜）は、P_M5 の全期間（2026-09-29 〜）を含む。つまり同じ期間の 5 分足は第 1 周で既に見ている。
  P_H1 の候補は **P_H1 の DISCOVERY だけから機械的に**選び（§3.4）、P_M5 の結果を P_H1 の候補選びに使うことを禁じる。報告の正直ブロックにこの申告を書く。

**P_M5**（`data/ohlc/yf_eurusd_m5_60d_20261222.csv`。第 1 周と同じ境界を使う）

| 区分 | 始まり（UTC） | epoch 秒 |
|---|---|---|
| WARMUP | 2026-09-29（ファイルの先頭） | — |
| DISCOVERY | 2026-10-04T21:00Z | 1791147600 |
| VALIDATION | 2026-11-29T22:00Z | 1795989600 |
| データの終わり | 2026-12-22T15:50Z | 1797954600 |

- LOCKBOX は作らない（12 週しかない）。
- **申告**: P_M5 の DISCOVERY は第 1 周で既に見た期間（下げ 1 本: 1.1263 → 1.0939）。第 2 周の P_M5 の発見は「見たことのあるデータの再利用」で、
  検証期間（第 1 周では候補が無かったので **一度も開けていない**）だけが新しい確認になる。報告に書く。
- P_M5 の事前登録 id は `c2-p_m5`、P_H1 は `c2-p_h1`（§1.9）。

### 0B.3 出口（`exits_c2.py`）

P_M5: 第 1 周の `research.exits.EXITS` の 19 個をそのまま使う（`EXITS_M5 = research.exits.EXITS`）。主軸 `X_P10_10`。感度（`zero`・`x2`）は `research.exits.SENS_EXITS`。

P_H1（`ExitSpec(exit_id, stop_mode, stop_val, target_mode, target_val, time_bars, status, note_ja)`。`time_bars` は H1 の本数）:

| exit_id | 損切り | 利確 | time_bars | 位置づけ |
|---|---|---|---|---|
| `X_H20_20` | PIPS 20 | PIPS 20 | 48 | **主軸**（指示の固定 20/20） |
| `X_H30_30` | PIPS 30 | PIPS 30 | 72 | 指示の固定 30/30 |
| `X_HA10_10` | ATR 1.0 | ATR 1.0 | 48 | ATR 倍率 |
| `X_HA15_15` | ATR 1.5 | ATR 1.5 | 48 | ATR 倍率 |
| `X_HA10_20` | ATR 1.0 | ATR 2.0 | 72 | ATR 倍率（非対称） |
| `X_HA20_30` | ATR 2.0 | ATR 3.0 | 48 | 旧アプリの出口（T `risk.py`: 2.0 / 3.0、最大保有 48 本） |
| `X_HRR1` | TRIGGER | RR 1.0 | None | トリガの構造の損切り |
| `X_HRR2` | TRIGGER | RR 2.0 | None | 同上 |
| `X_HTIME24` | ATR 3.0 | ATR 3.0 | 24 | 時間切れが主な出口（24 本） |

全部 `status="COMPUTED"`。感度の出口 `SENS_EXITS_H1 = ("X_H20_20", "X_HRR1")`。`time_bars=None` の出口はトリガの `timeout_t`（48 本）で切れる。
ATR は土台の足ではなく **トリガの足の ATR**（`Trigger.atr_pips`。既存の `sim._width` の動作）。

### 0B.4 コストの前提（**仮定**。実測ではない）

`research/costs.py` の `CostModel`（`COST_AUTO`）をそのまま使う: スプレッド 昼 0.6 / 夜 1.0 / ロールオーバー 2.5 pips、ENTRY の滑り 0.2、損切りの滑り 0.5。タグ `x1`・`zero`・`x2`。

1 時間足の保有時間での目安（`breakeven_win_rate_net` が実際の値を出す。下は昼の時間帯、損切りと利確が同じ幅 W のときの手計算）:

| 出口 | 往復コスト（勝ち／負け） | 損益分岐の勝率の目安 |
|---|---|---|
| P_M5 `X_P10_10`（10/10） | 0.8 / 1.3 pips | (10 + 1.3) / (20 + 0.5) ≈ 55.1% |
| P_H1 `X_H20_20`（20/20） | 0.8 / 1.3 pips | (20 + 1.3) / (40 + 0.5) ≈ 52.6% |
| P_H1 `X_H30_30`（30/30） | 0.8 / 1.3 pips | (30 + 1.3) / (60 + 0.5) ≈ 51.7% |

式: 勝ちの純益 = W − 0.8、負けの純損 = W + 1.3、分岐 p = (W + 1.3) / (2W + 0.5)。

**モデルに入っていないもの（報告の §2 にこの通り書く）**:

1. **スワップ（ロールオーバーの金利）は入っていない。** P_H1 の保有は最大 48〜72 本で、NY 17:00 をまたぐ。スワップは向きで符号が逆になり、水曜は 3 日分になる。金額は業者と時期で変わるので、仮定の数字を置かない。
2. その代わりに **感度** を 1 つだけ出す: 各取引の `nights_held`（ENTRY から決済までにまたいだ NY 17:00 の回数）× `SWAP_SENS_PIPS_PER_NIGHT = 0.5` pips を、
   **向きに関係なく差し引いた**期待値（悲観側）。[C2決定] C2-09。これはモデルではなく「1 泊 0.5 pips 取られたとしたら」の目安と明記する。
3. ロールオーバー時刻のスプレッド拡大は `CostModel.spread_rollover_pips`（2.5 pips）で入っている（その時刻に決済した場合だけ）。
4. bid/ask の実測なし、約定拒否なし、週明けの窓は `sim` の `WEEKEND` 扱いのまま。

---

## 1. 段階 1 — 修理と配管

**作らないもの**: 斜め線・型・因子表（段階 2）、表の作成・検定・報告（段階 3）。この段階は実データで成績を 1 つも計算しない。

### 1.1 作るファイル

src（10）:
`src/fx_monitor/market/event_coverage.py`、`src/fx_monitor/research/c2/{__init__,provenance,profiles,exits_c2,stats_c2,baseline_c2,triggers_c2,prereg_c2}.py`、
`src/fx_monitor/tools/research2_prereg.py`

tests（9 + 補助 2）:
`tests/research_c2/__init__.py`（空）、`tests/helpers/c2.py`（補助）、
`tests/research_c2/test_{event_coverage,provenance,profiles,exits_c2,stats_c2,baseline_c2,triggers_c2,null_random_walk_c2,prereg_c2}.py`

データ（1）: `owner_inputs/event_coverage.json`

事前登録（5、別コミット）: `research_state/c2/prereg/{profiles_c2,exits_c2,cost_c2,analysis_plan_c2,event_coverage_c2}.json`

### 1.2 `market/event_coverage.py` — 範囲の申告つきイベント表

**申告ファイル `owner_inputs/event_coverage.json`（この段階で次の内容のまま作る）**

```json
{
  "schema_version": 1,
  "declarations": [
    {"file": "history_events_long.csv",
     "start_utc": "2024-03-01T00:00:00Z", "end_utc": "2026-12-24T00:00:00Z",
     "tiers": ["S"],
     "source": "bls.gov / federalreserve.gov / ecb.europa.eu の公式ページ（各行の source 列）",
     "compiled_by": "AI の司令塔", "compiled_on": "2026-12-23", "owner_verified": false,
     "note": "区分 S（雇用統計・米 CPI・FOMC・ECB）だけ。7 行は時刻が未確認。"},
    {"file": "history_events.csv",
     "start_utc": "2026-09-28T00:00:00Z", "end_utc": "2026-12-24T00:00:00Z",
     "tiers": ["S"],
     "source": "各行の source 列",
     "compiled_by": "AI の司令塔", "compiled_on": "2026-12-22", "owner_verified": false,
     "note": "区分 S は期間内で完全。A・B は不完全なので申告しない。"}
  ]
}
```

- 区間は `[start, end)`。`tiers` に無い区分は **どの期間でも範囲外**（= その区分に依存する因子は None）。A・B はどちらのファイルでも申告しないので、第 2 周の因子は S だけを使う。
- `owner_verified` が false の間、報告は「イベント表は owner 未確認」と書く。[C2決定] C2-10。
- `history_events_long.csv` が無い（まだ届いていない）場合: その申告は **捨てる**（`missing_files` に記録）。短い方だけが効き、2026-09-28 より前は None。

**公開する型と関数**

```python
COVERAGE_SCHEMA: int = 1

@dataclass(frozen=True)
class CoverageDecl:
    file: str
    start: int            # epoch 秒（含む）
    end: int              # epoch 秒（含まない）
    tiers: tuple[str, ...]
    source: str
    compiled_by: str
    compiled_on: str
    owner_verified: bool
    note: str

@dataclass(frozen=True)
class CoveredCalendar:
    events: tuple[Event, ...]          # 合成・重複除去・(ts_utc, currency, name) の昇順
    decls: tuple[CoverageDecl, ...]    # ファイルが存在した申告だけ
    missing_files: tuple[str, ...]
    def covered(self, tier: str, t0: int, t1: int) -> bool: ...
    def events_in(self, tier: str, t0: int, t1: int) -> tuple[Event, ...]: ...   # t0 <= ts_utc <= t1

EMPTY_CALENDAR = CoveredCalendar((), (), ())

def load_coverage(path: Path) -> tuple[CoverageDecl, ...]
def load_covered_calendar(owner_dir: Path = Path("owner_inputs"),
                          coverage_path: Path | None = None) -> CoveredCalendar
def legacy_calendar(cal: CoveredCalendar) -> EventCalendar
def event_factors(cal: CoveredCalendar, asof_t: int) -> dict[str, object]
def coverage_summary(cal: CoveredCalendar) -> dict
```

**アルゴリズム**

```
load_coverage(path):
    無ければ ()。schema_version != 1 → ValueError。
    各 declaration: 必須キー 9 個が無ければ ValueError。tiers は {"S","A","B"} の部分集合で空でない。
    start < end でなければ ValueError。時刻は market.events._epoch と同じ規則（タイムゾーン必須）。

load_covered_calendar(owner_dir, coverage_path=None):
    coverage_path が None → owner_dir / "event_coverage.json"
    decls = load_coverage(coverage_path)        # 無ければ EMPTY_CALENDAR を返す
    for d in decls（ファイルに書かれた順）:
        p = owner_dir / d.file
        無ければ missing_files に足して次へ
        csv.DictReader で読む。列は ts_utc,currency,impact,name,source,checked_by
        source が空の行 → ValueError（既存の load_history_events と同じ）
        tier = market.events.event_tier(name, currency, impact)
        d.start <= ts < d.end かつ tier in d.tiers の行だけ採用（それ以外の行は使わない）
        重複の鍵 (ts, currency, name.strip().lower()) が既にあれば捨てる（先に書かれた申告が優先）
    events を (ts_utc, currency, name) で並べる

covered(tier, t0, t1):
    その tier を含む申告の [start, end) を並べ、重なる・接する区間をつなぐ。
    どれか 1 つの区間 [a, b) が a <= t0 かつ t1 < b なら True。それ以外は False。

legacy_calendar(cal):     # 既存の ctx.events（スプレッドの見積もりと第 1 周の列）に渡す形
    S の申告をつないだ区間がちょうど 1 つ → EventCalendar("SOURCED_HISTORY", S の events, a, b)
    0 個または 2 個以上 → market.events.NO_CALENDAR
```

**`event_factors(cal, asof_t)`** — 区分 S だけ。必要な窓が範囲外なら None。[C2決定] C2-11

| 列 | 中身 | 範囲の条件 |
|---|---|---|
| `x_ev2_cov_s` | `int(cal.covered("S", asof_t − 86400, asof_t + 86400))` | 常に 0/1 |
| `f_ev2_s_clear` | `int(not market.events.event_s_block(asof_t, S の events))`（既存の関数を呼ぶ。総括 L12） | `x_ev2_cov_s == 1` でなければ None |
| `x_ev2_min_to_next_s` | 次の S までの分。24 時間以内に無ければ `1440.0` | 同上 |
| `x_ev2_min_since_s` | 直前の S からの分。24 時間以内に無ければ `1440.0` | 同上 |
| `x_ev2_regime` | 下の規則の文字列 | 同上 |
| `x_ev2_kind_near` | 前後 24 時間で時刻が最も近い S の種類 `NFP` / `CPI` / `FOMC` / `ECB` / `NONE` | 同上 |

`x_ev2_regime` の規則（上から順に最初に当たったもの。`since` = 直前の S からの分、`to` = 次の S までの分）:

```
since < 120                 → "POST_2H"
to <= 120                   → "PRE_2H"
since < 1440                → "POST_DAY"
to < 1440                   → "EVENT_DAY_PRE"
それ以外                     → "CLEAR"
```

種類の判定（名前を小文字にして部分一致）: `non-farm` → NFP、`cpi` → CPI、`fomc` または `federal funds` → FOMC、
`main refinancing`・`monetary policy statement`・`ecb press` → ECB。

### 1.3 `c2/provenance.py` — 出どころ（K `stats/loaders.py` の考え方）

```python
SCHEMA_VERSION: str = "c2.1"

class ProvenanceError(ValueError): ...

@dataclass(frozen=True)
class Provenance:
    run_id: str
    git_sha: str
    schema_version: str
    profile_id: str
    split: str
    prereg_hash: str
    inputs: tuple[tuple[str, str], ...]   # (名前, sha256) の昇順

def file_sha256(path: Path) -> str
def git_sha(repo_root: Path) -> str
def make_provenance(profile_id: str, split: str, input_files: Sequence[Path], prereg_hash: str,
                    *, repo_root: Path, sha: str | None = None) -> Provenance
def stamp(payload: dict, prov: Provenance) -> dict          # payload に "_provenance" を足した新しい dict
def write_manifest(out_dir: Path, prov: Provenance, files: Sequence[str]) -> None
def load_run(out_dir: Path, *, profile_id: str, split: str) -> dict
def provenance_line(prov: Provenance) -> str
def append_jsonl_once(path: Path, record: Mapping, key_fields: Sequence[str]) -> bool
```

```
git_sha(repo_root):
    subprocess.run(["git","rev-parse","HEAD"], cwd=repo_root, capture_output=True, text=True)
    失敗 → "UNKNOWN"
    `git status --porcelain -- src research_state/c2/prereg` の出力が空でなければ 末尾に "-dirty" を付ける

make_provenance:
    inputs = sorted((p.name, file_sha256(p)) for p in input_files)
    sha = sha or git_sha(repo_root)
    run_id = sha256(json.dumps([SCHEMA_VERSION, profile_id, split, sha, prereg_hash, inputs],
                               ensure_ascii=False, separators=(",",":")).encode()).hexdigest()[:16]
    （時刻を入れない。同じ入力・同じコミットなら同じ run_id）

write_manifest(out_dir, prov, files):
    out_dir/"manifest.json" に {"_provenance": asdict(prov), "files": {name: file_sha256(out_dir/name)}} を
    json.dumps(..., ensure_ascii=False, sort_keys=True, indent=1) + "\n" で書く

load_run(out_dir, profile_id, split):      # 読む側で強制
    manifest.json が無い                        → ProvenanceError("manifest がありません")
    _provenance.schema_version != SCHEMA_VERSION → ProvenanceError
    _provenance.profile_id / split が引数と違う   → ProvenanceError
    files の各ファイルが無い、または sha256 が違う → ProvenanceError（ファイル名を入れる）
    out_dir の *.json（manifest 以外）で "_provenance" を持つものの run_id が manifest と違う → ProvenanceError
    戻り値: manifest の dict

provenance_line(prov):
    f"<!-- provenance run_id={run_id} git_sha={git_sha} schema={schema_version} profile={profile_id} split={split} prereg={prereg_hash[:12]} -->"

append_jsonl_once(path, record, key_fields):
    既存の行のうち、key_fields の値がすべて record と同じものがあれば何も書かず False。
    無ければ json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" を追記して True。
```

`append_jsonl_once` は「候補なし」の検証ログを何度実行しても 1 行にするための物（第 1 周は実行のたびに 1 行増えた）。

### 1.4 `c2/profiles.py`

```python
@dataclass(frozen=True)
class Profile:
    profile_id: str                    # "P_M5" | "P_H1"
    prereg_id: str                     # "c2-p_m5" | "c2-p_h1"
    base_tf: str
    trigger_tfs: tuple[str, ...]
    htf_tfs: tuple[str, str, str]
    wave_tfs: tuple[str, ...]
    ind_tfs: tuple[str, ...]
    timeout_bars: Mapping[str, int]
    primary_exit: str
    block_a: str                       # "week" | "month"
    block_b: str                       # "day" | "week"
    baseline_max_days: int
    baseline_exits: tuple[str, ...]
    t_discovery_start: int
    t_validation_start: int
    t_lockbox_start: int | None
    t_data_end: int

P_M5: Profile      # §0B.1・§0B.2 の値
P_H1: Profile
PROFILES: dict[str, Profile] = {"P_M5": P_M5, "P_H1": P_H1}

SWAP_SENS_PIPS_PER_NIGHT: float = 0.5

def split_of(profile: Profile, t_close_k: int) -> str     # "WARMUP" | "DISCOVERY" | "VALIDATION" | "LOCKBOX" | "AFTER"
def month_id(t: int) -> int                               # NY 時刻の year*100 + month
def block_id(scheme: str, t: int) -> int                  # "week" → splits.week_id、"day" → splits.day_id、"month" → month_id
def nights_held(entry_t: int, exit_t: int) -> int         # (entry_t, exit_t] にある NY 17:00 の回数
def truncate_for_split(profile: Profile, split: str, bars: BarArray) -> BarArray
def build_store_c2(profile: Profile, *, m5: BarArray | None, h1: BarArray,
                   symbol: str = "EURUSD") -> BarStore
def build_context_c2(profile: Profile, store: BarStore, *, calendar: CoveredCalendar = EMPTY_CALENDAR,
                     cost: CostModel = COST_AUTO) -> ResearchContext
def profiles_json() -> str
```

```
split_of(profile, t):
    t < t_discovery_start                         → "WARMUP"
    t < t_validation_start                        → "DISCOVERY"
    lockbox が None: t < t_data_end + 1 → "VALIDATION"、それ以外 "AFTER"
    lockbox あり: t < t_lockbox_start → "VALIDATION"、t <= t_data_end → "LOCKBOX"、それ以外 "AFTER"

truncate_for_split(profile, split, bars):       # 区分より後の足を読ませない
    split == "DISCOVERY"  → bars.slice(0, completed_upto(bars, t_validation_start))
    split == "VALIDATION" → lockbox あり: bars.slice(0, completed_upto(bars, t_lockbox_start))
                            lockbox なし: bars そのまま
    それ以外 → ValueError("この区分は第 2 周では作れません")      # LOCKBOX を読む経路は無い

nights_held(entry_t, exit_t):
    t = clock.next_ny_17(clock.trading_day_start(entry_t))   # entry_t より後の最初の NY 17:00
    （trading_day_start = entry_t 以前で最も近い NY 17:00。next_ny_17 = その NY 暦日の翌日の 17:00）
    n = 0
    while t <= exit_t: n += 1; t = clock.next_ny_17(t)
    return n

build_store_c2(P_M5, m5, h1): structure.asof.build_store(m5, h1) をそのまま返す（m5 が None → ValueError）
build_store_c2(P_H1, m5=None, h1):
    series = {"H1": h1, "H4": resample(h1,"H4"), "D1": resample(h1,"D1"), "W1": resample(h1,"W1"),
              "M5": 空の BarArray("M5"), "M15": 空の BarArray("M15")}
    各 tf: gap = gap_flags(bars); atr = wilder_atr14(bars, gap)
           waves = compute_waves(bars, pip, C1_WAVE_PARAMS) if tf in profile.wave_tfs else None
    空の BarArray は長さ 0 の配列で作る（t, t_close: int64、o,h,l,c: float64、最後の列は既存の BarArray の定義に合わせる）。
    空の tf は gap = 長さ 0 の bool、atr = 長さ 0 の float、waves = None。

build_context_c2(profile, store, calendar, cost):
    ind = {tf: compute_indicators(store.tfs[tf].bars, store.tfs[tf].gap) for tf in profile.ind_tfs}
    ctx = ResearchContext(store, store.pip, ind, legacy_calendar(calendar), cost, {})
    ctx.cache[("c2", "calendar")] = calendar
    ctx.cache[("c2", "profile")] = profile
    return ctx
```

P_H1 の文脈で既存の `compute_factors(ctx, "H1", k, side)` を呼ぶと、`ma_side_h1` などの「H1」の列は **トリガの足自身**の値になる（`ma_side_x` と同じ）。
D1 の `ema200` 系は None。これは仕様として受け入れ、報告の因子表では P_H1 のとき `*_h1` の列を「トリガの足と同じ」と表示して検定から外す（§2.8 の `tested_in`）。

### 1.5 `c2/exits_c2.py` と `c2/stats_c2.py`

```python
# exits_c2.py
EXITS_M5: tuple[ExitSpec, ...] = research.exits.EXITS
EXITS_H1: tuple[ExitSpec, ...]          # §0B.3 の 9 個、この順
SENS_EXITS: dict[str, tuple[str, ...]] = {"P_M5": research.exits.SENS_EXITS, "P_H1": ("X_H20_20", "X_HRR1")}
def exits_for(profile_id: str) -> tuple[ExitSpec, ...]
def exit_by_id_c2(profile_id: str, exit_id: str) -> ExitSpec       # 無ければ KeyError
def exits_json() -> str
```

```python
# stats_c2.py
MIN_CELL: int = 30          # research.stats と同じ
REF_CELL: int = 100
FDR_Q: float = 0.10
N_BOOT: int = 5000
BOOT_SEED: int = 20261223   # [C2決定] 第 2 周の seed
POWER: float = 0.80
BASELINE_SEEDS: int = 2000
POOL_MIN_MEDIAN: int = 20
MAX_CANDIDATES: int = 3
CONC_SHARE: float = 0.50

@dataclass(frozen=True)
class Cell2:
    n: int
    wins: int | None
    win_rate: float | None
    win_lo: float | None        # Wilson 95%
    win_hi: float | None
    breakeven: float | None     # research.stats.breakeven_win_rate(avg_win_r, avg_loss_r)
    exp_r: float | None
    lo_a: float | None          # ブロック A の 95% 下限
    hi_a: float | None
    n_blocks_a: int
    lo_b: float | None          # ブロック B
    hi_b: float | None
    n_blocks_b: int
    exp_pips: float | None
    flag: str                   # "OK"(n>=100) | "REF"(30<=n<100) | "INSUFFICIENT"(n<30)

def cell2(r: np.ndarray, pips: np.ndarray, blocks_a: np.ndarray, blocks_b: np.ndarray,
          *, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> Cell2
def diff2(values: np.ndarray, group: np.ndarray, blocks_a: np.ndarray, blocks_b: np.ndarray,
          *, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict
def gate_both(lo_a: float | None, lo_b: float | None) -> bool
def norm_ppf(p: float) -> float                 # statistics.NormalDist().inv_cdf(p)
def se_from_interval(lo: float | None, hi: float | None) -> float | None     # (hi − lo) / (2 × 1.959964)
def mde(se: float, alpha: float, power: float = POWER) -> float              # (norm_ppf(1 − alpha/2) + norm_ppf(power)) × se
def family_mde(intervals: Sequence[tuple[float | None, float | None]], *, q: float = FDR_Q) -> dict | None
def stratified_lift(r: np.ndarray, flag: np.ndarray, side: np.ndarray, blocks_a: np.ndarray,
                    blocks_b: np.ndarray, *, n_boot: int = N_BOOT, seed: int = BOOT_SEED) -> dict
def sort_lifts(rows: Sequence[Mapping]) -> list[Mapping]
```

```
cell2: n < MIN_CELL → n 以外は None、flag="INSUFFICIENT"。
       区間は research.stats.block_bootstrap_mean_ci(r, blocks, n_boot=n_boot, seed=seed) を A と B で 1 回ずつ呼ぶ
       （seed は A に seed、B に seed + 1）。Wilson は research.stats.wilson_ci。勝ち = r > 0。

diff2: group は 0/1。research.stats.block_bootstrap_diff を A・B で呼び、
       {"diff", "lo_a", "hi_a", "p_a", "lo_b", "hi_b", "p_b", "n1", "n0"} を返す。どちらかの群が MIN_CELL 未満 → diff 以外 None。
       検定に使う p は p_a（ブロック A、両側）。

gate_both: lo_a と lo_b が両方 None でなく、両方 > 0 のときだけ True。     ← 候補の関門（第 1 周は週だけだった）

family_mde(intervals): 区間のある検定の数 m。0 なら None。alpha = q / m（BH の最も厳しい段。控えめ側）。
       各検定の MDE = mde(se_from_interval(lo, hi), alpha)。{"m": m, "alpha": alpha, "mde_min": 最小, "mde_median": 中央値} を返す。

stratified_lift(r, flag, side, …):       # 向きで層に分けた lift。DIR・FLAG の因子すべてに使う
    side ∈ {"LONG","SHORT"} ごとに lift_s = mean(r[flag==1 & side==s]) − mean(r[flag==0 & side==s])
    4 つのセル（側 × flag）のどれかが MIN_CELL 未満の側は lift_s = None
    両側とも None → {"lift": None, …}
    lift = Σ_s w_s × lift_s、w_s = n_s / Σ n_s（lift_s が None でない側だけ。n_s はその側の件数）
    区間: ブロック A・B それぞれで、ブロックを復元抽出して上の式を計算し直す（n_boot 回）。p_a = 両側（0 をまたぐ割合 × 2、上限 1）。
    戻り値: {"lift","lo_a","hi_a","p_a","lo_b","hi_b","lift_long","lift_short","n_long","n_short",
             "sign_agree": lift_long と lift_short が両方あり符号が同じなら 1、違えば 0、片方が None なら None,
             "single_side": 片側だけで計算したなら 1}

sort_lifts(rows): lo_a の降順（None は最後）、同点は name の昇順。    ← 「区間の下限で並べる」
```

### 1.6 `c2/baseline_c2.py` — 公平なランダム基準

第 1 周の基準は「同じ種類のトリガが出た足を全部」候補から外していたので、頻繁に出るトリガほど基準の候補が偏った。第 2 周は
**突き合わせる相手のトリガ自身の近くだけ**を外す（第 1 周の監査 `audit_c1.own_candidates` の考え方を正式にする）。

```python
@dataclass(frozen=True)
class BarOutcomes:
    tf: str
    exit_id: str
    r: np.ndarray        # 形 (n, 2)。[k,0] = LONG、[k,1] = SHORT。CLOSED でなければ NaN
    ok: np.ndarray       # bool (n, 2)

@dataclass(frozen=True)
class FairBaseline:
    tf: str
    kind: str
    exit_id: str
    n_real: int
    pool_min: int
    pool_median: float
    pool_max: int
    n_unmatched: int
    status: str                    # "OK" | "UNMEASURABLE"
    real_exp_r: float | None
    base_exp_r: float | None       # 各行の候補の平均 R の平均
    diff: float | None             # mean(r_i − pool_mean_i)
    lo_a: float | None
    hi_a: float | None
    lo_b: float | None
    hi_b: float | None
    p_real_ge: float | None        # (1 + #{seed: ランダムの平均 >= 本物の平均}) / (1 + n_seeds)
    n_seeds: int

def bar_outcomes(ctx: ResearchContext, profile: Profile, tf: str, exit_id: str) -> BarOutcomes
def fair_pool(ctx, profile, tf, trig: Trigger, tbl: BarOutcomes, split_mask: np.ndarray) -> np.ndarray
def fair_baseline(ctx, profile, tf, kind, rows: Sequence[tuple[Trigger, float]], tbl: BarOutcomes,
                  split_mask: np.ndarray, *, n_seeds: int = BASELINE_SEEDS, seed0: int = 20261223) -> FairBaseline
```

```
bar_outcomes: 既存の baseline.bar_outcome_table と同じ計算。違いは 2 つだけ:
    (1) 土台の足は ctx.store.tfs[profile.base_tf].bars
    (2) 仮のトリガの timeout_t = t_close + profile.timeout_bars[tf] × TF_SECONDS[tf]
    仮のトリガは Trigger(id=f"RANDOM-{tf}-{t_close}-{side[0]}", kind="RANDOM", source="RANDOM", stop=nan, …)（baseline.random_trigger と同じ形）。
    損切りが TRIGGER の出口 → ValueError。コストは x1。
    結果は ctx.cache[("c2","bar_outcomes",tf,exit_id)] に置く。

fair_pool(trig):   候補の足 k の条件（すべて）
    split_mask[k]                                   # 同じ区分
    hour_utc(t_close[k]) == hour_utc(trig.t_close_k) # 同じ時（UTC）
    |t_close[k] − trig.t_close_k| <= profile.baseline_max_days × 86400
    |k − trig.k| > 3                                # ← 外すのは自分の近くだけ（research.params.BASELINE_EXCLUDE_RADIUS = 3）
    tbl.ok[k, j]（j は trig.side の列）               # 同じ向きで損益が確定
    ATR が有効
    昇順の int 配列を返す。

fair_baseline(rows = [(主要行のトリガ, その r)]):
    pools = [fair_pool(t) for t, _ in rows]
    pool の大きさの min / median / max と、大きさ 0 の行数 n_unmatched を **必ず** 記録する。
    median < POOL_MIN_MEDIAN(20) または n_unmatched > 0 または n_real < MIN_CELL
        → status="UNMEASURABLE"、real_exp_r 以外の数字は None。            ← 「測定不能」と言う
    pool_mean_i = mean(tbl.r[pool_i, j_i])；d_i = r_i − pool_mean_i
    diff = mean(d)；区間は block_bootstrap_mean_ci(d, ブロック A)・(d, ブロック B)
    p_real_ge: for s in range(n_seeds): rng = default_rng(seed0 + s)
                   行の順（トリガ id の昇順）に、各 pool から 1 つ rng.integers(len(pool)) で引く
                   m_s = 引いた R の平均
               p = (1 + #{s: m_s >= mean(r)}) / (1 + n_seeds)
    n_seeds の既定は 2000（第 1 周は 200）。
```

### 1.7 `c2/triggers_c2.py`（段階 1 の範囲: 水準トリガのプロファイル対応）

```python
LEVEL_KINDS: tuple[str, ...] = research.triggers.KINDS
def level_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]
def find_triggers_c2(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]   # 段階 1 では level_triggers と同じ
```

```
level_triggers(ctx, profile, tf):
    base = ctx.store.tfs[profile.base_tf].bars
    last = ctx.store.asof_index(tf, int(base.t_close[-1]))      # 土台の最後の足までに完成した足だけ
    None → []
    book = research.level_objects.LevelBook(ctx, tf)
    for k in 0..last: found = book.step(k)；found があれば _bar_triggers_c2(ctx, profile, tf, k, found)

_bar_triggers_c2: research/triggers.py の _bar_triggers（44〜85 行）を **そのまま写し**、変えるのは 1 か所だけ:
    timeout_t = t_close + profile.timeout_bars[tf] × TF_SECONDS[tf]
```

### 1.8 テスト（段階 1）

補助 `tests/helpers/c2.py`:

```python
def synth_h1(n: int, seed: int, sigma_pips: float = 9.0) -> BarArray
    # tests.helpers.synth.make_m5(n*12, seed, sigma_pips=sigma_pips/12**0.5) を resample(…, "H1") したもの
def small_h1_ctx()      # lru_cache。実データ H1 の先頭 3,000 本で build_store_c2(P_H1) → build_context_c2
def small_m5_ctx_c2()   # lru_cache。tests.helpers.realdata.small_real() で build_store_c2(P_M5) → build_context_c2
```

| ファイル | テスト名 | 確認すること（具体的な数字） |
|---|---|---|
| `test_event_coverage.py` | `test_missing_coverage_file_gives_empty` | 申告ファイルなし → `EMPTY_CALENDAR`、`event_factors(…)["x_ev2_cov_s"] == 0`、他の 5 列は None |
| | `test_outside_coverage_is_none` | 申告 2025-01-01〜2025-02-01（S）。`asof_t` = 2025-03-01 → `f_ev2_s_clear is None`。2025-01-15 12:00Z → None でない |
| | `test_window_must_be_fully_covered` | 同じ申告で `asof_t` = 2025-01-01T12:00Z（24 時間前が範囲外）→ None |
| | `test_tier_not_declared_is_dropped` | 申告 tiers=["S"] のファイルに A の行 → `cal.events` に入らない |
| | `test_missing_long_file_falls_back` | 申告に 2 ファイル、長い方のファイルなし → `missing_files == ("history_events_long.csv",)`、短い方の期間より前は None |
| | `test_merge_dedup` | 同じ (時刻, 通貨, 名前) が 2 ファイルにある → 1 行。先の申告のファイルの `source` が残る |
| | `test_regime_rules` | S が 13:30Z に 1 つ。`asof_t` = 12:00 → `PRE_2H`（to = 90）、11:00 → `EVENT_DAY_PRE`（to = 150）、14:00 → `POST_2H`、16:00 → `POST_DAY`、翌々日 → `CLEAR`。`x_ev2_min_to_next_s` は 90.0 / 150.0 |
| | `test_s_clear_calls_existing_rule` | 13:30 の雇用統計。13:05 → `f_ev2_s_clear == 0`、12:55 → 1、14:35 → 1（`event_s_block` と同じ: −30〜+60 分） |
| | `test_real_files_declared` | 実ファイル: `covered("S", 2025-06-01, 2025-06-02)` True、`covered("A", …)` False。長いファイルがあれば S の行は 204 + 18 から重複を引いた数で、`len(cal.events) >= 204` |
| | `test_legacy_calendar_single_interval` | 区間が 1 つ → `status == "SOURCED_HISTORY"`、2 つに分かれる申告 → `NO_CALENDAR` |
| `test_provenance.py` | `test_run_id_deterministic` | 同じ引数で 2 回 → 同じ run_id（16 桁）。`sha` を変える → 違う |
| | `test_load_run_requires_manifest` | manifest なし → `ProvenanceError` |
| | `test_load_run_detects_changed_file` | 書いた後でファイルに 1 バイト足す → `ProvenanceError`、メッセージにファイル名 |
| | `test_load_run_schema_and_profile_mismatch` | schema を `"c2.0"` に書き換え → エラー。`profile_id="P_H1"` で作り `"P_M5"` で読む → エラー |
| | `test_load_run_run_id_mismatch` | `summary.json` の `_provenance.run_id` を変える → エラー |
| | `test_append_jsonl_once` | 同じ鍵で 3 回 → ファイルは 1 行、戻り値 True, False, False。鍵が違えば 2 行 |
| `test_profiles.py` | `test_split_boundaries_h1` | `split_of(P_H1, 1725224399) == "WARMUP"`、`1725224400 → "DISCOVERY"`、`1768773600 → "VALIDATION"`、`1783285200 → "LOCKBOX"`、`1797955201 → "AFTER"` |
| | `test_split_boundaries_m5_equal_c1` | `P_M5.t_discovery_start == research.splits.T_DISCOVERY_START`、検証も同じ |
| | `test_real_h1_counts` | 実データ H1: 区分ごとの本数が 3044 / 8500 / 2820 / 2892、月ブロック数 17 / 7 / 6 |
| | `test_no_lockbox_path` | `truncate_for_split(P_H1, "LOCKBOX", bars)` → ValueError。`truncate_for_split(P_H1, "VALIDATION", bars)` の最後の足の終値 ≤ 1783285200 |
| | `test_nights_held` | 2026-01-20T15:00Z → 2026-01-20T21:00Z = 0、→ 2026-01-20T22:00Z = 1（冬は NY 17:00 = 22:00Z）、→ 2026-01-22T23:00Z = 3 |
| | `test_h1_store_has_empty_m5` | `build_store_c2(P_H1, m5=None, h1=…)` の `tfs["M5"].bars` は長さ 0、`tfs["H1"].waves` は None でない、`tfs["W1"].waves` は None |
| | `test_existing_factors_run_on_h1` | `small_h1_ctx()` で `compute_factors(ctx, "H1", 2500, "LONG")` が例外なく 245 列を返す |
| `test_exits_c2.py` | `test_h1_exit_table` | `EXITS_H1` は 9 個、id はこの計画の表の順。`X_H20_20` は PIPS 20 / PIPS 20 / 48。`X_HA20_30` は ATR 2.0 / 3.0 / 48 |
| | `test_m5_exits_are_c1` | `EXITS_M5 is research.exits.EXITS` |
| `test_stats_c2.py` | `test_gate_both` | `(0.01, 0.02) → True`、`(0.01, −0.01) → False`、`(0.01, None) → False`、`(0.0, 0.1) → False` |
| | `test_mde_numbers` | `mde(0.1, 0.05) == pytest.approx(0.28016, abs=1e-4)`（1.95996 + 0.84162） |
| | `test_family_mde_uses_q_over_m` | 区間 (−0.2, 0.2) が 10 個 → `alpha == 0.01`、`mde_median == pytest.approx((2.5758 + 0.8416) × 0.10204, abs=1e-3)` |
| | `test_cell2_small_is_insufficient` | n = 29 → `flag == "INSUFFICIENT"`、`exp_r is None` |
| | `test_cell2_two_blocks` | r = [+1]×60 + [−1]×40、ブロック A 10 個・B 50 個 → `exp_r == 0.2`、`lo_a`・`lo_b` が None でない、`n_blocks_a == 10` |
| | `test_stratified_lift_removes_side_confound` | LONG 200 行はすべて r = +0.5、SHORT 200 行はすべて r = −0.5。flag は LONG の 80%・SHORT の 20% で 1。層別しない差は約 +0.6、`stratified_lift(...)["lift"] == pytest.approx(0.0, abs=1e-12)` |
| | `test_stratified_lift_sign_agree` | LONG の lift +0.2、SHORT の lift −0.2 になるデータ → `sign_agree == 0` |
| | `test_sort_lifts_by_lower_bound` | `lo_a` = [0.1, None, −0.3, 0.2] → 並びは 0.2, 0.1, −0.3, None |
| `test_baseline_c2.py` | `test_pool_excludes_only_own_radius` | 合成 M5 3,000 本。トリガ k = 1000。別の同種トリガが k = 1288（同じ時刻の翌日）にあっても、1288 は候補に **入る**。997〜1003 は入らない |
| | `test_pool_same_hour_same_split_same_side` | 候補の足はすべて同じ UTC の時、`split_mask` が True、`tbl.ok[k, j]` が True |
| | `test_unmeasurable_when_pool_small` | `baseline_max_days` を 0 にしたプロファイル（`dataclasses.replace`）→ `status == "UNMEASURABLE"`、`diff is None`、`pool_median` は数字が入っている |
| | `test_unmeasurable_when_any_unmatched` | 1 行だけ候補 0 になるよう作る → `n_unmatched == 1`、`UNMEASURABLE` |
| | `test_seeds_2000_and_deterministic` | `n_seeds == 2000`。2 回呼んで全フィールドが同じ |
| | `test_random_rows_have_no_edge_vs_pool` | 本物の代わりに、足を無作為に 300 個選んだ行を渡す → `abs(diff) <= 3 × se`（se は `se_from_interval(lo_a, hi_a)`） |
| | `test_bar_outcomes_h1_base` | `small_h1_ctx()` で `bar_outcomes(ctx, P_H1, "H1", "X_H20_20")` の `ok.mean() > 0.9` |
| `test_triggers_c2.py` | `test_m5_equals_c1` | `small_m5_ctx_c2()`: `level_triggers(ctx, P_M5, "M5") == research.triggers.find_triggers(ctx, "M5")`（リストが等しい） |
| | `test_h1_timeout_48_bars` | P_H1 のトリガ全部で `timeout_t − t_close_k == 48 × 3600` |
| | `test_h1_truncation_invariance` | 実データ H1 3,000 本と、先頭 2,400 本だけで作ったもの: `k <= 2399` のトリガの集合（id, stop, attrs）が一致 |
| | `test_h1_no_sw_ltf` | P_H1 のトリガに `family == "SW_LTF"` が無い |
| `test_null_random_walk_c2.py` | `test_random_walk_no_edge_per_kind_m5` | 合成 M5 6,000 本 × seed (0,1,2)、コスト `zero`、`X_P10_10`、本物・代表。**種類ごと**に n ≥ 300 かつ `abs(mean) <= 3 × std(ddof=1)/sqrt(n)`。§0A.4 の数字（最大 |z| = 1.17）が再現されること |
| | `test_random_walk_no_edge_per_kind_h1` | `synth_h1(4000, seed)` × seed (0,1,2)、P_H1、`X_H20_20`、コスト `zero`。種類ごとに n ≥ 100 かつ 3 標準誤差以内 |
| `test_prereg_c2.py` | §1.9 | |

**3 標準誤差のテストが落ちたとき**: seed・本数・許容値を変えない。落ちた種類・件数・平均・標準誤差を報告に書いて止める（先読みを疑う）。

### 1.9 事前登録（`c2/prereg_c2.py` と `tools/research2_prereg.py`）

```python
PREREG_DIR = "research_state/c2/prereg"
def analysis_plan_json() -> str         # §3.4 の仮説族・検定・ブロック・FDR・最小件数・候補の規則を JSON にしたもの
def cost_json() -> str                  # research.costs.cost_table_json() + {"swap_modelled": false, "swap_sens_pips_per_night": 0.5}
def prereg_files() -> dict[str, str]    # ファイル名 → 中身（段階 1 は 5 個。段階 2 で 2 個足す）
def prereg_hash(directory: Path) -> str # ファイル名の昇順に「名前 + "\n" + 中身」をつないだ sha256
def check_prereg(directory: Path) -> list[str]   # 生成結果と違うファイル名の一覧（空なら一致）
```

`prereg_files()` の段階 1 の 5 個: `profiles_c2.json`（`profiles.profiles_json()`）、`exits_c2.json`、`cost_c2.json`、`analysis_plan_c2.json`、
`event_coverage_c2.json`（`owner_inputs/event_coverage.json` の中身と、存在したイベントファイルの sha256）。
どれも `json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n"`。

`analysis_plan_json()` の中身は §3.4 の表を **そのまま**データにする（キー: `families`（8 個。各 `id`, `name_ja`, `statistic`, `tests`, `bh_q`）、
`blocks`、`min_cell`、`ref_cell`、`n_boot`、`boot_seed`、`baseline`（seeds 2000、pool の規則）、`candidate_gate`、`max_candidates`、`validation_verdict`、
`lockbox`（"第 2 周では開けない"）、`gates`（§3.5 の 5 個）、`concentration_share`）。段階 1 の実装者は §3.4・§3.5 を読んで写す。

`tools/research2_prereg.py`: `python -m fx_monitor.tools.research2_prereg --write` でファイルを書く。`--check` で `check_prereg` を呼び、違えば終了コード 1。

テスト（`test_prereg_c2.py`）:

| テスト名 | 確認すること |
|---|---|
| `test_prereg_files_match_generators` | `research_state/c2/prereg/` の各ファイルが `prereg_files()` とバイト単位で一致（ファイルがまだ無ければ `pytest.skip` ではなく **失敗**。書いてからコミットする） |
| `test_plan_has_8_families` | `families` の id が `F1`〜`F8`、`bh_q == 0.10`、`max_candidates == 3`、`min_cell == 30` |
| `test_prereg_hash_changes_with_content` | 一時フォルダに書いて 1 文字変える → ハッシュが変わる |
| `test_c1_prereg_untouched` | `research_state/c1/prereg/` の 6 ファイルの sha256 が、テストに書いた定数（実装時に `sha256sum` で取る）と一致 |

**コミットの順番（必ず守る）**

1. コミット A: 段階 1 のコードとテストと `owner_inputs/event_coverage.json`（`research_state/c2/prereg/` はまだ無いので、`test_prereg_files_match_generators` だけは一時的に落ちる。
   このコミットの直前に `--write` を実行してファイルを作り、テストを全部通してから、**コードだけ**を `git add` する）。
2. コミット B（別コミット）: `git add research_state/c2/prereg/*.json` だけ。メッセージの 1 行目は `prereg(c2): 事前登録（段階 1）— 実データの集計より前`。

`owner_inputs/history_events_long.csv` と `owner_inputs/history_events_long_README.md` は別の作業者が置いたファイル。**この段階のコミットに入れない**（`git add` しない）。

### 1.10 完了条件（§0.5 に加えて）

```bash
python3 -m pytest -p no:warnings tests/research_c2 2>&1 | tail -1
python3 -m fx_monitor.tools.research2_prereg --check && echo PREREG_OK
git log --oneline -2            # 上が prereg(c2)、下が段階 1 のコード
git show --stat HEAD | tail -8  # prereg のコミットに research_state/c2/prereg/ 以外が無いこと
```

### 1.11 やってはいけないこと

- 既存の `research/*.py`、`market/events.py`、`structure/*.py` を編集しない（読むだけ・呼ぶだけ）。
- 実データで勝率・期待値を計算して表示しない（`test_real_*` は件数と範囲だけを見る）。
- A・B の区分を「あることにして」因子を作らない。
- 基準の候補が少ないときに、条件をゆるめて数字を出さない（`UNMEASURABLE` と書く）。

---

## 2. 段階 2 — 新しいトリガ対象と因子

**作らないもの**: 表の作成・検定・報告（段階 3）。この段階も実データで成績を 1 つも計算しない（件数だけ数えてよい）。

### 2.1 作るファイル

src（9）: `src/fx_monitor/research/c2/{params_c2,lines,line_machine,channels,patterns_c2,divergence,legacy_vote,factors_c2,registry_c2}.py`

変更（段階 1 で作った 3 つ）: `c2/triggers_c2.py`（§2.9）、`c2/prereg_c2.py`（§2.10）、`tests/research_c2/test_prereg_c2.py`（§2.10 の 1 テストを足す）

tests（9）: `tests/research_c2/test_{lines,placebo_lines,line_machine,channels,patterns_c2,divergence,legacy_vote,factors_c2,triggers_c2_stage2}.py`

事前登録（2、別コミット）: `research_state/c2/prereg/{params_c2,registry_c2}.json`

**安全 lint の注意**: `research/` 以下は 3 本目の正規表現（`pattern_` で始まり `kind` で終わる語など）にも当たってはいけない。型の種類の変数名は **`pn_type`** を使う。

### 2.2 `c2/params_c2.py`（段階 2 の定数。結果を見てから変えない）

```python
LINE_GENS: tuple[str, ...] = ("OWNER", "P3")
LINE_MAX_LIVE: int = 4            # (source, gen, kind) ごとに同時に持つ線の上限 [C2決定] C2-12
LINE_MAX_GEN: int = 2             # 終端になった後の作り直しは 2 回まで（設計 §8.3「3 回ブレイクで期限切れ」）
LINE_EXT_MIN: int = 12            # 設計 §8.3: ext = max(12, min(60, (i1 − i0) // 2))
LINE_EXT_MAX: int = 60
LINE_TAU: float = 0.25            # 「近い」の幅（ATR 倍）。structure.level_sets.LEVEL_TAU と同じ
P3_LEVEL: int = 0                 # 波のピボットの段 s [C2決定] C2-13
P3_MAX_PIVOTS: int = 12           # 同じ種類の直近のピボット数 [C2決定]（設計 §8.4.2 は 25。計算量のため 12）
P3_MIN_SEP: int = 10              # 設計 §8.4.2
P3_MIN_TOUCHES: int = 3           # 指示（端点を含む）
P3_NEW_PER_UPDATE: int = 2        # 1 回の更新で採る線の数（側ごと） [C2決定]
PLACEBO_LINE_MIN_POOL: int = 5    # [C2決定] C2-14
PLACEBO_LINE_SHIFT_ATR: tuple[float, float] = (1.0, 3.0)
CH_MIN_OVERLAP: int = 20          # 設計 §8.5
CH_CONTAINMENT: float = 0.85
CH_CONV_RATIO: float = 0.8
CH_DIV_RATIO: float = 1.25
CH_APEX_MAX_MULT: float = 2.0
PN_LEVEL: int = 0                 # 型に使うピボットの段 s
PN_TOL_DOUBLE_ATR: float = 0.6    # T patterns.py:232, 281
PN_TOL_TRIPLE_ATR: float = 0.8    # T patterns.py:253
PN_HEAD_MIN_ATR: float = 0.3      # 三尊の頭が肩より高い幅 [C2決定] C2-15
PN_WAIT_BARS: int = 48            # 確定からネックライン抜けを待つ本数 [C2決定]
DIV_LEVEL: int = 0
LV_RSI_LO: float = 30.0           # T indicators.py:166-167
LV_RSI_HI: float = 70.0
LV_BB_LO: float = 0.2             # T indicators.py:193-196
LV_BB_HI: float = 0.8
LV_MIN_VOTES: int = 3             # T indicators.py:198-201
LV_STOP_ATR: float = 2.0          # T risk.py:32（stop_mult）
LINE_KINDS: tuple[str, ...] = ("LB1_TOUCH", "LT3_REJECTION", "LB2_BREAK", "LT2_BREAK_CONFIRM", "LT1_BREAK_RETEST")
EXTRA_KINDS: tuple[str, ...] = ("CV_BREAK", "PN_BREAK", "LEGACY_VOTE")
ALL_KINDS: tuple[str, ...] = research.triggers.KINDS + LINE_KINDS + EXTRA_KINDS      # 13 個
def params_json() -> str          # 上の定数全部を sort_keys で JSON に
```

許容幅・ブレイク閾値・損切りの余裕・待ち本数は **水準の機械と同じ** `research.params`（`TOL_MIN_PIPS`、`TOL_ATR`、`THR_ATR`、`TOUCH_GAP_BARS`、`REJECT_WAIT_BARS`、`RETEST_WAIT_BARS`、`CONFIRM_WAIT_BARS`、`MAX_RETEST_EVENTS`、`FAIL_ATR`、`STOP_BUF_ATR`）をそのまま使う。
設計 §8.3 は owner の線の許容幅を 0.6 としているが、状態機械を 1 つにそろえるため 0.30 に統一する（[C2決定] C2-16。owner の検出器の中の 0.6 は変えない）。

### 2.3 `c2/lines.py` — 斜め線の対象とプラセボ

```python
@dataclass(frozen=True)
class Line:
    line_id: str            # 本物: f"{gen}|{kind}|{i0}|{i1}"、プラセボ: "P|" + 元の本物の line_id
    gen: str                # "OWNER" | "P3"
    kind: str               # "HIGH"（高値を結ぶ線）| "LOW"
    source: str             # "REAL" | "PLACEBO"
    tf: str
    i0: int                 # 端点の足（その時間足の通し番号）
    i1: int
    i_ref: int              # 価格の基準の足
    p_ref: float
    slope: float            # 価格 / 足
    created_k: int          # 線が初めて検出された足（これ以前の足だけで作った）
    n_touches: int          # 作った時点のピボットのタッチ数（プラセボは 0）
    body_viol: int          # 作った時点の実体抜けの本数（i0 < i <= created_k）
    def price_at(self, j: int) -> float     # p_ref + slope × (j − i_ref)

def body_violations(kind: str, i0: int, k: int, price_at, o, c, tol: float) -> int
def owner_lines_at(bars: BarArray, tf: str, k: int, pip: float) -> list[Line]
def p3_candidates(piv: Sequence[WavePivot], tol: float) -> list[tuple[WavePivot, WavePivot, int]]   # 純粋な関数（同じ種類のピボットの列 → (端点 a, 端点 b, タッチ数)。並び済み・先頭 P3_NEW_PER_UPDATE 個）
def p3_lines_at(ws: WaveSeries, bars: BarArray, atr: np.ndarray, tf: str, k: int, pip: float) -> list[Line]
def placebo_twin(real: Line, slope_pool: Sequence[float], c_k: float, atr_k: float, o, c, pip: float) -> Line
```

```
tol_c(k) = max(P.TOL_MIN_PIPS × pip, P.TOL_ATR × atr[k])

body_violations(kind, i0, k, price_at, o, c, tol):
    HIGH: #{ i in (i0, k] : max(o[i], c[i]) > price_at(i) + tol }
    LOW : #{ i in (i0, k] : min(o[i], c[i]) < price_at(i) − tol }
    （設計 §8.3 の「実体抜け」。因子であって、線を捨てる条件ではない）

owner_lines_at(bars, tf, k, pip):          # owner の規則。既存の検出器を変えずに呼ぶ
    s = research.owner_line.owner_line_state(bars, k, pip)        # 直近 60 本の窓だけを読む
    s が None → []
    for ol in (s.res, s.sup)（None は飛ばす）:
        a = k − (OWNER_WINDOW − 1)
        i0, i1 = a + ol.start_index, a + ol.end_index
        Line(f"OWNER|{ol.kind}|{i0}|{i1}", "OWNER", ol.kind, "REAL", tf, i0, i1,
             i_ref=k, p_ref=ol.price_last, slope=ol.price_last − ol.price_prev,
             created_k=k, n_touches=ol.n_touches,
             body_viol=body_violations(ol.kind, i0, k, price_at, o, c, tol_c(k)))

p3_lines_at(ws, bars, atr, tf, k, pip):    # 確定した波のピボットに当てた線（設計 §8.4.2 の縮小）
    for kind, pk in (("HIGH","H"), ("LOW","L")):
        piv = [p for p in wave_pivots_asof(ws, k, P3_LEVEL) if p.kind == pk and not p.warmup][-P3_MAX_PIVOTS:]
        cand = []
        for a < b in piv の全ての組 で piv[b].i − piv[a].i >= P3_MIN_SEP:
            slope = (pb.price − pa.price) / (pb.i − pa.i)；L(j) = pa.price + slope × (j − pa.i)
            touches = #{ p in piv : |p.price − L(p.i)| <= tol_c(k) }          # 端点 2 つを含む
            touches >= P3_MIN_TOUCHES のものだけ cand に入れる
        cand を (−touches, −(pb.i − pa.i), pa.i, pb.i) の昇順に並べ、先頭 P3_NEW_PER_UPDATE 本
        → Line(f"P3|{kind}|{pa.i}|{pb.i}", "P3", kind, "REAL", tf, pa.i, pb.i, i_ref=pa.i, p_ref=pa.price,
               slope, created_k=k, n_touches=touches, body_viol=body_violations(...))
    呼ぶ側（LineBook）は、足 k で段 P3_LEVEL の確定ピボットの数が足 k−1 から増えた時だけ呼ぶ。

placebo_twin(real, slope_pool, c_k, atr_k, o, c, pip):     # 指示 (f)。傾きと価格の分布を本物にそろえた偽の線
    rng = structure.level_sets.placebo_rng("LINE", real.line_id, 0)
    slope_pool = 同じ (tf, gen) で、real より前の足に作られた本物の線の傾き（作られた順）
    len(slope_pool) >= PLACEBO_LINE_MIN_POOL → slope = slope_pool[int(rng.integers(len(slope_pool)))]
    それ以外                                  → slope = −real.slope
    mag = rng.uniform(1.0, 3.0)；sign = +1 if rng.random() < 0.5 else −1        # この順で引く
    p_k = real.price_at(real.created_k) + sign × mag × atr_k
    kind = "HIGH" if p_k > c_k else "LOW"
    Line("P|" + real.line_id, real.gen, kind, "PLACEBO", real.tf, real.i0, real.i1,
         i_ref=real.created_k, p_ref=p_k, slope, created_k=real.created_k, n_touches=0,
         body_viol=body_violations(kind, real.i0, real.created_k, price_at, o, c, tol_c))
```

### 2.4 `c2/line_machine.py` — 線の状態機械（水準の機械をそのまま使う）

考え方: `research.level_objects.step_object` は `obj.level.price` を読む。線では **足ごとに `obj.level` を「その足の線の価格」に差し替えてから同じ関数を呼ぶ**。
水準の機械のコードは 1 行も写さない・変えない。[C2決定] C2-17

```python
@dataclass
class LineObject:
    line: Line
    obj: LevelObject           # 入れ物。obj.level.price は毎足書き換える
    gen: int                   # 作り直しの回数 0..LINE_MAX_GEN
    @property
    def object_id(self) -> str            # f"{line.line_id}#g{gen}"

@dataclass(frozen=True)
class LineEvent:
    lo_id: str                 # LineObject.object_id
    line: Line
    kind: str                  # LINE_KINDS のどれか
    side: str
    stop: float
    price_k: float             # 足 k の線の価格
    attrs: tuple[tuple[str, object], ...]

def carrier_level(line: Line, k: int, t_close_k: int) -> Level
def new_line_object(line: Line, gen: int, k: int, c_k: float, atr_k: float, pip: float, t_close_k: int) -> LineObject
def step_line(lo: LineObject, o, h, l, c, atr, k: int, pip: float) -> list[LineEvent]
def line_expired(lo: LineObject, k: int) -> bool

class LineBook:
    def __init__(self, ctx: ResearchContext, profile: Profile, tf: str) -> None
    def step(self, k: int) -> list[LineEvent]
    live: list[tuple[Line, ...]]      # live[k] = 足 k の処理が終わった時点で生きている線（本物とプラセボ）
```

```
carrier_level(line, k, t_close_k):
    Level(price=line.price_at(k),
          level_type=f"tl_{line.gen.lower()}_{'res' if line.kind == 'HIGH' else 'sup'}",
          family="SW_HTF",              # 入れ物としての値。ORIGIN の表を引けるようにするためだけ。属性は下で書き換える
          source=line.source, rep=0, valid_from_t=t_close_k, anchor_key=line.line_id)

new_line_object: obj = research.level_objects.new_object(carrier_level(line, k, t), gen, k, c_k, atr_k, pip)
                 （向き SUP/RES は水準と同じく「作った足の終値が線の上か下か」で決まる）

step_line(lo, …, k):
    lo.obj.level = dataclasses.replace(lo.obj.level, price=lo.line.price_at(k))
    evs = research.level_objects.step_object(lo.obj, o, h, l, c, atr, k, pip)
    各 ev を LineEvent にする:
        kind = "L" + ev.kind                       # B1_TOUCH → LB1_TOUCH など
        attrs = dict(ev.attrs) を次で上書き・追加:
            t_family = "TL_" + line.gen；t_level_type = 入れ物の level_type；t_origin = "LINE"
            ln_gen = line.gen
            ln_slope_atr = line.slope / atr[k]
            ln_slope_with = None if line.slope == 0 else int((line.slope > 0) == (ev.side == "LONG"))
            ln_touches = line.n_touches；ln_body_viol = line.body_viol；ln_body_viol0 = int(line.body_viol == 0)
            ln_duration = line.i1 − line.i0；ln_age_bars = k − line.i0；ln_since_anchor = k − line.i1

line_expired(lo, k):      # 設計 §8.3 trigger_eligible
    ext = max(LINE_EXT_MIN, min(LINE_EXT_MAX, (line.i1 − line.i0) // 2))
    last = max(line.i1, line.created_k, lo.obj.last_touch_k or 0)
    return lo.obj.state == "INTACT" and k − last > ext

LineBook.step(k):
    a = atr[k]；not a > 0 → live.append(前の足と同じ) して [] を返す
    1. 既にある対象（created_k < k）を step_line。イベントを集める
    2. 終端（CONFIRMED / FAILED / EXPIRED）になった対象: gen < LINE_MAX_GEN なら new_line_object(line, gen+1, k, …) に置き換え、そうでなければ消す
       line_expired の対象は消す
    3. 新しい線: owner_lines_at(k)。足 k で確定ピボット数が増えていれば p3_lines_at(k) も
       line_id が self.seen に無いものだけ: self.seen に足す → new_line_object(gen 0)
                                            → slope_pool からプラセボを作って同じく登録 → slope_pool[(tf, gen)].append(real.slope)
       （プラセボを作るのが先、プールに足すのが後）
    4. 上限: (source, gen, kind) ごとに LINE_MAX_LIVE を超えたら、created_k の小さい順（同じなら line_id の昇順）に消す
    5. live.append(今の線の tuple)。イベントを (source != "REAL", kind の順番, side, object_id) で並べて返す
```

`LineBook` は P_M5 では `M5`・`M15` と **`H1`**、P_H1 では `H1` と **`H4`** で作る（最後の 1 つは上位足の線の因子用で、トリガは出さない。§2.8）。
`ctx.cache[("c2","linebook",tf)]` に置き、足 0 から最後まで 1 回だけ回す。

### 2.5 `c2/channels.py` — チャネル／収束（設計 §8.5 の縮小）

```python
@dataclass(frozen=True)
class Channel:
    upper: Line
    lower: Line
    source: str             # "REAL"（2 本とも本物）| "PLACEBO"（2 本ともプラセボ）
    a: int                  # 重なりの始まり
    n_ov: int
    width_a: float
    width_k: float
    ratio: float            # width_k / width_a（幅の縮み率）
    ch_type: str            # "CONVERGING" | "PARALLEL" | "DIVERGING"
    containment: float
    to_apex: float | None   # 収束だけ。交点までの本数

def channels_at(lines: Sequence[Line], bars: BarArray, atr: np.ndarray, k: int, pip: float) -> list[Channel]
def best_channel(chs: Sequence[Channel], source: str) -> Channel | None
```

```
channels_at(lines, …, k):                 # lines = LineBook.live[k]。足 k までだけを読む
    for source in ("REAL", "PLACEBO"):
      for U in kind == "HIGH"、L in kind == "LOW"（同じ source）:
        a = max(U.i0, L.i0)；n_ov = k − a + 1；n_ov < CH_MIN_OVERLAP → 不採用
        width(i) = U(i) − L(i)；width(a) <= 0 または width(k) <= 0 → 不採用
        tol = tol_c(k)
        containment = mean( L(i) − tol <= c[i] <= U(i) + tol for i in a..k )     # numpy で計算
        containment < CH_CONTAINMENT → 不採用
        ratio = width(k) / width(a)
        ratio < 0.8 → CONVERGING；ratio > 1.25 → DIVERGING；それ以外 PARALLEL
        CONVERGING の追加条件（満たさなければ不採用。設計 §8.5 の 7）:
            width(k) >= 1.0 × atr[k]
            d = L.slope − U.slope > 0；to_apex = width(k) / d；0 < to_apex <= CH_APEX_MAX_MULT × n_ov
            L(k) <= c[k] <= U(k)
    並び: (−containment, −n_ov, upper.line_id, lower.line_id)
best_channel: その source の先頭。無ければ None
```

結果は `ctx.cache[("c2","channels",tf,k)]` に置く（トリガのあった足でしか呼ばない）。

**収束ブレイクのトリガ `CV_BREAK`**: 足 k で線のイベント `LB2_BREAK` が出て、その線が **足 k−1 の** `channels_at(live[k−1], …, k−1)` の中の `CONVERGING` のチャネルの上か下の線なら、
同じ足・同じ向き・同じ損切りで `CV_BREAK` のトリガを 1 つ足す（`LB2_BREAK` の行も残す）。属性: `cv_ratio`、`cv_width_atr`（`width(k−1)/atr[k−1]`）、`cv_to_apex`、`cv_n_ov`、
`cv_break_up`（上の線を上に抜けたら 1）、`cv_slope_sum_atr`（`(U.slope + L.slope) / atr[k−1]`。ウェッジの向き）。同じ線が複数の収束に入っていれば先頭（並び順）の 1 つ。

### 2.6 `c2/patterns_c2.py` — 型とネックラインの終値抜け（T `patterns.py` の規則を移植）

T の `detect_double_top` / `detect_triple_top` / `detect_double_bottom` / `neckline_broken_close`（T `patterns.py:218-304`）の **条件**を移植する。
変える点: (1) スイングは T の `detect_swings` ではなく、この repo の確定した波のピボット（段 s、`warmup` でないもの）、(2) ATR は時間足の `atr[k]`、(3) pandas を使わない、
(4) トリプルボトムと三尊・逆三尊を足す（T には無い。鏡写しと [C2決定] C2-15）、(5) ネックラインは水平（谷の低い方／山の高い方。T のトリプルトップと同じ「控えめな側」）。

```python
PN_TYPES: tuple[str, ...] = ("HS", "IHS", "TRIPLE_TOP", "TRIPLE_BOTTOM", "DOUBLE_TOP", "DOUBLE_BOTTOM")   # 優先順

@dataclass(frozen=True)
class PatternObject:
    pn_id: str              # f"{pn_type}|{最初の極値の i}|{最後の極値の i}"
    pn_type: str
    side: str               # 天井系 "SHORT"、底系 "LONG"
    ext_i: tuple[int, ...]  # 極値（山または谷）の足
    extreme: float          # 天井系: 山の最高値。底系: 谷の最安値
    neckline: float
    conf_k: int             # 最後の極値が確定した足
    peak_diff_atr: float    # 極値どうしの最大差 / atr[conf_k]

@dataclass(frozen=True)
class PatternEvent:
    obj: PatternObject
    k: int
    stop: float
    attrs: tuple[tuple[str, object], ...]

def detect_patterns(highs: Sequence[WavePivot], lows: Sequence[WavePivot], atr_k: float, conf_k: int) -> list[PatternObject]

class PatternBook:
    def __init__(self, ctx: ResearchContext, profile: Profile, tf: str) -> None
    def step(self, k: int) -> list[PatternEvent]
    active: list[tuple[PatternObject, ...]]     # active[k] = 足 k の後で待ち状態の型
```

```
detect_patterns(highs, lows, atr_k, conf_k):     # highs / lows は確定済み・i の昇順。天井系を書く。底系は鏡写し
    DOUBLE_TOP : h1, h2 = highs[-2:]；間に谷がある；|h1 − h2| <= 0.6 × atr_k；neckline = 間の最後の谷の価格
    TRIPLE_TOP : h1, h2, h3 = highs[-3:]；h1.i と h3.i の間に谷が 2 つ以上；3 つの差の最大 <= 0.8 × atr_k；neckline = その谷の最安値
    HS         : h1, h2, h3 = highs[-3:]；谷が 2 つ以上；h2 > max(h1, h3) + 0.3 × atr_k；|h1 − h3| <= 0.8 × atr_k；neckline = 谷の最安値
    同じ極値の組で複数が当たったら PN_TYPES の順で先の 1 つだけ（HS > TRIPLE > DOUBLE）。天井系と底系は別々に判定する。
    extreme = 山の最高値；peak_diff_atr = 山どうしの最大差 / atr_k

PatternBook.step(k):
    a = atr[k]；not a > 0 → []
    1. 足 k で段 PN_LEVEL の確定ピボット数が増えたら detect_patterns(…, a, k)。pn_id が初めての物だけ待ち状態に入れる
       その時、最後の極値の足より後〜足 k−1 に終値がネックラインを越えた足が既にあれば late = 1、無ければ 0
    2. 待ち状態の各型（天井系で書く）:
         c[k] > extreme + P.FAIL_ATR × a      → FAILED（消す。行は出ない）
         k − conf_k > PN_WAIT_BARS            → EXPIRED（消す）
         c[k] < neckline（終値で越えた）       → トリガ PN_BREAK（SHORT）。型は消す（1 つの型でトリガは 1 回）
             stop = extreme + P.STOP_BUF_ATR × a
             attrs: pn_type、pn_late、pn_height_atr = (extreme − neckline)/a、pn_width_bars = ext_i[-1] − ext_i[0]、
                    pn_peak_diff_atr、pn_since_conf = k − conf_k、
                    pn_rsi_div = divergence.div_at(…) の向きがトリガの向きと同じなら 1、違えば 0、None は None、
                    pn_break_thr = int(c[k] < neckline − max(P.THR_ATR × a, tol_c(k)))    # 水準の機械と同じ閾値でも越えたか（因子）
       終値の判定は T と同じく **終値がネックラインを越えたら成立**（高値・安値だけでは成立しない。T patterns.py:288-304）
    3. active.append(待ち状態の tuple)
```

### 2.7 `c2/divergence.py` と `c2/legacy_vote.py`

```python
# divergence.py — 両方向の RSI ダイバージェンス（T patterns.py:307-317 の弱気側を移植し、強気側を鏡写しで足す）
def div_from(hs: Sequence[WavePivot], ls: Sequence[WavePivot], rsi14: np.ndarray) -> str | None   # 純粋な関数。hs / ls は確定が新しい順に最大 2 個
def div_at(ws: WaveSeries, rsi14: np.ndarray, k: int) -> str | None     # "SHORT" | "LONG" | "BOTH" | "NEUTRAL" | None
```

```
div_at(ws, rsi14, k):
    hs = last_confirmed_pivots(ws, k, DIV_LEVEL, "H", 2)；ls = 同じく "L"        # 確定が新しい順
    弱気: 山が 2 つあり、両方の rsi14[p.i] が有限、新しい山の価格 > 古い山の価格 かつ 新しい山の RSI < 古い山の RSI
    強気: 谷が 2 つあり、…、新しい谷の価格 < 古い谷の価格 かつ 新しい谷の RSI > 古い谷の RSI
    山も谷も「2 つ無い、または RSI が NaN」→ None
    弱気だけ → "SHORT"、強気だけ → "LONG"、両方 → "BOTH"、どちらでもない → "NEUTRAL"
```

```python
# legacy_vote.py — 旧アプリの 4 指標の多数決（T indicators.py:155-202）。式は T と同じ（pandas の ewm(adjust=False) を numpy で再現）
@dataclass(frozen=True)
class VoteSeries:
    buy: np.ndarray        # int 0..4
    sell: np.ndarray
    action: np.ndarray     # int8: +1 BUY、−1 SELL、0 HOLD

def ewm_mean(x: np.ndarray, alpha: float, min_periods: int) -> np.ndarray
def legacy_indicators(c: np.ndarray) -> dict[str, np.ndarray]      # rsi, macd, signal, hist, sma20, sma50, bb_pos
def vote_series(c: np.ndarray) -> VoteSeries
def legacy_triggers(ctx: ResearchContext, profile: Profile, tf: str) -> list[Trigger]
```

```
ewm_mean(x, alpha, min_periods):   y[0] = x[0]；y[i] = (1 − alpha) × y[i−1] + alpha × x[i]。
    x の先頭の NaN は飛ばし、最初の有限値から始める。有限値が min_periods 個たまるまで出力は NaN。
    （pandas の ewm(alpha, adjust=False, min_periods).mean() と同じ）
legacy_indicators(c):
    rsi   : delta = diff(c)；gain = max(delta, 0)；loss = max(−delta, 0)；
            ag = ewm_mean(gain, 1/14, 14)；al = ewm_mean(loss, 1/14, 14)；al == 0 → NaN；rsi = 100 − 100/(1 + ag/al)
    ema(n): ewm_mean(c, 2/(n+1), n)；macd = ema(12) − ema(26)；signal = ewm_mean(macd, 2/10, 9)；hist = macd − signal
    sma20, sma50: 単純移動平均（本数が足りない間 NaN）
    bb    : mid = sma20；sd = 直近 20 本の標準偏差（ddof=1）；upper/lower = mid ± 2 × sd；
            bb_pos = (c − lower) / (upper − lower)（幅 <= 0 なら 0.5）
vote_series(c):   NaN との比較は成立しない（票にならない）
    buy  = (rsi < 30) + (hist > 0 and macd > signal) + (sma20 > sma50) + (bb_pos < 0.2)
    sell = (rsi > 70) + (hist < 0 and macd < signal) + (sma20 < sma50) + (bb_pos > 0.8)
    action = +1 if buy >= 3 and buy > sell；−1 if sell >= 3 and sell > buy；それ以外 0
legacy_triggers(ctx, profile, tf):
    vs = vote_series(bars.c)；ctx.cache[("c2","vote",tf)] = vs
    足 k（k >= 50、atr[k] > 0、土台の最後の足までに完成）で action[k] != 0 かつ action[k] != action[k−1] → トリガ
        kind="LEGACY_VOTE"、source="REAL"、side = LONG/SHORT、object_id=f"LV|{tf}"、family="LEGACY"、level_type="vote"、origin="LEGACY"、
        level_price = c[k]、stop = c[k] ∓ LV_STOP_ATR × atr[k]、attrs: lv_buy、lv_sell、t_stop_dist_pips、t_stop_dist_atr、t_stop_ge_5x_cost
```

`LEGACY_VOTE` は **基準**（旧アプリの方法を今日のコストで測り直す）。プラセボは無い。採用候補にはしない（§3.4）。

### 2.8 `c2/factors_c2.py` と `c2/registry_c2.py`

```python
# registry_c2.py
REGISTRY_C2: tuple[FactorDef, ...]            # research.factor_registry.FactorDef をそのまま使う。下の表の順
TESTED_IN: dict[str, tuple[str, ...]]         # 列名 → 検定に入れるプロファイル
C1_NOT_TESTED_IN_H1: tuple[str, ...]          # P_H1 で検定から外す第 1 周の列（名前が _h1 で終わる f_ 列、lv_SW_LTF_*、ema200 の D1）
def c2_columns(scope: Sequence[str] = ("BAR", "TRIGGER")) -> list[str]
def registry_c2_json() -> str

# factors_c2.py
def compute_factors_c2(ctx: ResearchContext, profile: Profile, tf: str, k: int, side: str) -> dict[str, object]
    # 戻り値 = research.factors.compute_factors(ctx, tf, k, side) の 245 列 + 下の BAR の列。行は絞らない。
```

BAR の列（どの足・どの向きでも計算する。None は「不明」）:

| 列 | 種類 | グループ | 中身 |
|---|---|---|---|
| `x_ev2_cov_s`、`f_ev2_s_clear`、`x_ev2_min_to_next_s`、`x_ev2_min_since_s`、`x_ev2_regime`、`x_ev2_kind_near` | RAW/FLAG/RAW/RAW/CAT/CAT | FUNDAMENTAL | `event_factors(ctx.cache[("c2","calendar")], t_close_k)`（§1.2） |
| `f_ma_side_w1`・`d_ma_side_w1` | DIR | TREND | W1 の確定足の終値と SMA20 の上下（W1 は 146 本しかないので SMA75 でなく SMA20。[C2決定] C2-18）。P_M5 は None |
| `f_ma_slope_w1`・`d_ma_slope_w1` | DIR | TREND | W1 の `sma20[j] − sma20[j−5]` の符号。P_M5 は None |
| `c_htf2_n`、`c_htf2_known` | RAW | TREND | プロファイルの上位足 3 本について「終値と移動平均の上下」が向きと同じ本数／判定できた本数。P_M5: `f_ma_side_h1,h4,d1`。P_H1: `f_ma_side_h4,d1,w1` |
| `f_htf2_all` | FLAG | TREND | `c_htf2_known == 3` のとき `int(c_htf2_n == 3)`、それ以外 None |
| `f_htf2_none` | FLAG | TREND | `c_htf2_known == 3` のとき `int(c_htf2_n == 0)`（上位足が全部逆） |
| `f_rsi_div`・`d_rsi_div` | DIR | MOMENTUM | `div_at(ws[tf], ind[tf].rsi14, k)` |
| `ln_dist_behind_atr`、`ln_dist_ahead_atr` | RAW | STRUCTURE | 本物の線（`live[k]`、source REAL）のうち、終値の下で最も近い線・上で最も近い線までの距離 / ATR。LONG は behind = 下、SHORT は逆（`level_factors` と同じ決まり） |
| `f_ln_near_behind`、`f_ln_near_ahead` | FLAG | STRUCTURE | 距離 <= `LINE_TAU`。線が 1 本も無ければ None |
| `lnp_dist_behind_atr`、`lnp_dist_ahead_atr`、`f_lnp_near_behind`、`f_lnp_near_ahead` | RAW/FLAG | STRUCTURE | 同じ計算をプラセボの線で |
| `x_ln_n_live` | RAW | STRUCTURE | 本物の線の本数 |
| `f_ln_slope_behind_with` | FLAG | STRUCTURE | behind 側の最も近い本物の線の傾きが向きと同じ（上向き × LONG）。線なし・傾き 0 は None |
| `lnh_dist_behind_atr`、`f_lnh_near_behind` | RAW/FLAG | STRUCTURE | 上位足（P_M5: H1、P_H1: H4）の `LineBook.live[j]`（j = その時刻までに完成した足）の本物の線で同じ計算。距離は **トリガの足の ATR** で割る |
| `f_ch_in`、`x_ch_type`、`x_ch_ratio`、`x_ch_width_atr`、`x_ch_pos` | FLAG/CAT/RAW/RAW/RAW | STRUCTURE | `best_channel(channels_at(live[k], …, k), "REAL")`。無ければ `f_ch_in = 0`・他は None。`x_ch_pos = (c − L(k)) / width(k)` |
| `f_ch_slope_with` | FLAG | STRUCTURE | チャネルの 2 本の傾きの和の符号が向きと同じ。チャネルなしは None |
| `x_pn_active`、`f_pn_with` | CAT/FLAG | PATTERN | `PatternBook.active[k]` のうち `conf_k` が最も新しい型の `pn_type`（無ければ `"NONE"`）／その型の向きが同じなら 1、逆なら 0、無ければ None |
| `x_lv_buy`、`x_lv_sell`、`f_lv_with` | RAW/RAW/FLAG | MOMENTUM | 多数決の票数。`f_lv_with` = `action[k]` が向きと同じなら 1、それ以外 0、指標が NaN の間は None |
| `c2_groups_tech`、`c2_groups_placebo` | RAW | —（GROUP） | `c_groups_tech + int(f_ln_near_behind == 1)`／`c_groups_placebo + int(f_lnp_near_behind == 1)`。重なりの数の第 2 周版（斜め線を 1 グループとして足す。プラセボ側には偽の線を足す） |

TRIGGER の列（トリガの `attrs` から。無いトリガでは空）: `ln_gen`、`ln_slope_atr`、`ln_slope_with`、`ln_touches`、`ln_body_viol`、`ln_body_viol0`、`ln_duration`、`ln_age_bars`、`ln_since_anchor`、
`cv_ratio`、`cv_width_atr`、`cv_to_apex`、`cv_n_ov`、`cv_break_up`、`cv_slope_sum_atr`、`pn_type`、`pn_late`、`pn_height_atr`、`pn_width_bars`、`pn_peak_diff_atr`、`pn_since_conf`、`pn_rsi_div`、`pn_break_thr`、`lv_buy`、`lv_sell`。

`REGISTRY_C2` の `test=True`（F7 で検定する列）: `f_ev2_s_clear`、`f_ma_side_w1`、`f_ma_slope_w1`、`f_htf2_all`、`f_htf2_none`、`f_rsi_div`、`f_ln_near_behind`、`f_ln_near_ahead`、
`f_ln_slope_behind_with`、`f_lnh_near_behind`、`f_ch_in`、`f_ch_slope_with`、`f_pn_with`、`f_lv_with`、`ln_slope_with`、`ln_body_viol0`、`pn_late`、`pn_rsi_div`、`cv_break_up`。
プラセボの列（`f_lnp_*`）は検定せず、対応する本物の列の隣に表示する。`TESTED_IN`: `f_ma_side_w1`・`f_ma_slope_w1` は `("P_H1",)`、他は両方。

### 2.9 `c2/triggers_c2.py` の拡張

```python
def line_triggers(ctx, profile, tf) -> list[Trigger]       # LINE_KINDS と CV_BREAK
def pattern_triggers(ctx, profile, tf) -> list[Trigger]    # PN_BREAK
def find_triggers_c2(ctx, profile, tf) -> list[Trigger]    # level + line + pattern + legacy。並びは (k, source != "REAL", ALL_KINDS の順, side, id)
def prepare_books(ctx, profile) -> None                    # トリガの時間足と上位足 1 本の LineBook、トリガの時間足の PatternBook・vote を全部回して ctx.cache に置く
```

```
共通: id = f"{kind}-{tf}-{t_close}-{side[0]}-{object_id}"；timeout_t = t_close + profile.timeout_bars[tf] × TF_SECONDS[tf]；atr_pips = atr[k]/pip
      属性に必ず t_stop_dist_pips、t_stop_dist_atr、t_stop_ge_5x_cost（_bar_triggers_c2 と同じ式）、t_cluster_n を入れる
      土台の最後の足までに完成していない足ではトリガを出さない（level_triggers と同じ `last`）

line_triggers: LineBook.step(k) のイベントを (source, kind, side) でまとめる。
      代表 = (gen の順 OWNER → P3、object_id の昇順) の先頭。他は dup_of = 代表の id。t_cluster_n = 件数
      Trigger(kind, tf, k, t_close, side, source=line.source, object_id=lo_id, family="TL_"+gen, level_type=…,
              origin="LINE", level_price=price_k, stop=ev.stop, …)
      CV_BREAK は §2.5。family="CH"、level_type="converging"、origin="LINE"。同じ足・向き・source に複数あれば先頭が代表
pattern_triggers: PatternBook.step(k) のイベント。source="REAL"、family="PAT"、level_type=pn_type.lower()、origin="PATTERN"、
      level_price=neckline、object_id=pn_id。同じ足・向きに複数あれば PN_TYPES の順で先頭が代表
```

### 2.10 テスト（段階 2）と事前登録

| ファイル | テスト名 | 確認すること |
|---|---|---|
| `test_lines.py` | `test_price_at` | `Line(i_ref=10, p_ref=1.1000, slope=0.0001)` → `price_at(15) == pytest.approx(1.1005)` |
| | `test_body_violations_counts_bodies_only` | 水平な HIGH の線 1.1000、tol 0.0001。5 本のうち実体の上端が 1.1002 の足が 2 本、ヒゲだけ 1.1005 の足が 1 本 → 2 |
| | `test_owner_lines_abs_index` | `small_h1_ctx()` の足 k = 2500: 返った各線で `i1 <= k`、`k − 59 <= i0`、`price_at(k) == owner_line_state(...).res.price_last`（HIGH のとき） |
| | `test_owner_detector_untouched` | `git diff 786f3e0 -- src/fx_monitor/live/structure_detector.py src/fx_monitor/research/owner_line.py` が空（subprocess） |
| | `test_p3_three_touches` | `p3_candidates` に手作りのピボット（tol 1 pip）: 高値が i = 0, 20, 40 で価格 1.1000, 1.1010, 1.1020（一直線）と i = 30 の 1.1100 → 先頭は端点 (0, 40)・タッチ数 3（傾き `0.00005`）。2 番目は (0, 20) |
| | `test_p3_min_sep` | 2 点の間が 9 本の組は使われない |
| | `test_p3_uses_only_confirmed` | 実データ: 足 k で返る線の端点のピボットは全部 `conf[0] <= k` |
| `test_placebo_lines.py` | `test_twin_deterministic` | 同じ引数で 2 回 → 同じ `Line` |
| | `test_twin_shift_between_1_and_3_atr` | `abs(twin.price_at(k) − real.price_at(k)) / atr_k` が 1.0 以上 3.0 以下（100 本の線で） |
| | `test_twin_slope_from_pool` | プール 5 個以上 → `twin.slope in pool`。プール 4 個以下 → `twin.slope == −real.slope` |
| | `test_pool_is_causal` | `LineBook` を 2,400 本で回した時と 3,000 本で回した時で、`created_k <= 2399` のプラセボが全部同じ |
| | `test_slope_distribution_matched` | `small_h1_ctx()`: 本物とプラセボの傾きの中央値の絶対値の比が 0.5〜2.0 |
| `test_line_machine.py` | `test_flat_line_equals_level_machine` | 傾き 0 の線と、同じ価格の `LevelObject`（`new_object`）を同じ合成の足 500 本で回す → イベントの (足, 種類から先頭の "L" を除いたもの, 向き, 損切り) が完全に一致 |
| | `test_sloped_touch_uses_line_price` | 上向きの線（1 本 1 pip）を下から支える足を作る: 足 50 で安値が `price_at(50)` ちょうど → `LB1_TOUCH`（LONG）。同じ安値でも水平の水準（足 0 の価格）では出ない |
| | `test_break_then_retest` | 仕込んだ足: 線を終値で下に抜け（`LB2_BREAK` SHORT）→ 5 本後に線へ戻り陰線の確認足 → `LT1_BREAK_RETEST`（SHORT）。損切りは線より上 |
| | `test_touch_and_break_exclusive` | 乱数 2,000 本: 同じ足・同じ対象で `LB1_TOUCH` と `LB2_BREAK` が同時に出ない |
| | `test_attrs_rewritten` | イベントの `t_family == "TL_OWNER"` または `"TL_P3"`、`t_origin == "LINE"`、`ln_slope_with in (0, 1, None)` |
| | `test_max_live_and_expiry` | どの足でも (source, gen, kind) ごとの本数 <= 4。`line_expired` が True の対象は次の足に残らない |
| | `test_level_machine_file_untouched` | `git diff 786f3e0 -- src/fx_monitor/research/level_objects.py` が空 |
| `test_channels.py` | `test_parallel_channel` | 上の線 = 1.1050 + 0.0001·i、下の線 = 1.1000 + 0.0001·i、終値が中を動く 40 本 → 1 つ、`ch_type == "PARALLEL"`、`ratio == pytest.approx(1.0)` |
| | `test_converging_triangle` | 上 1.1100 − 0.0001·i、下 1.1000 + 0.0001·i、ATR 10 pips、足 30 → 幅 100 → 40 pips、`ratio == pytest.approx(0.4)`、`CONVERGING`、`to_apex == pytest.approx(20.0)` |
| | `test_converging_rejected_when_too_narrow` | 同じ形で足 46（幅 8 pips < ATR）→ チャネルなし |
| | `test_containment_below_085_rejected` | 40 本中 7 本の終値を上の線の外に出す（収まり率 0.825）→ なし |
| | `test_overlap_min_20` | 重なり 19 本 → なし |
| | `test_real_and_placebo_never_paired` | 返ったチャネルは全部 `upper.source == lower.source` |
| `test_patterns_c2.py` | `test_double_top_geometry` | 山 1.1050（i=10）・谷 1.1000（i=20）・山 1.1052（i=30）、ATR 10 pips → `DOUBLE_TOP`、`neckline == 1.1000`、`extreme == 1.1052` |
| | `test_double_top_rejects_far_peaks` | 2 つ目の山が 1.1057（差 7 pips > 0.6 ATR）→ 型なし |
| | `test_triple_top_uses_lower_valley` | 山 3 つ 1.1050/1.1051/1.1049、谷 1.1010 と 1.1000 → `TRIPLE_TOP`、`neckline == 1.1000` |
| | `test_head_and_shoulders` | 山 1.1050 / 1.1080 / 1.1052、谷 1.1010 / 1.1015 → `HS`（頭が肩より 28 pips 高い）、`neckline == 1.1010`。頭が 1.1054 なら `TRIPLE_TOP` |
| | `test_bottoms_are_mirrors` | 上の 3 つの価格を `2.2 − p` に反転し H と L を入れ替える → `DOUBLE_BOTTOM` / `TRIPLE_BOTTOM` / `IHS`、ネックラインも反転値 |
| | `test_break_needs_close` | 型の確定後、安値だけがネックラインを下回る足 → トリガなし。次の足の終値が下回る → その足で `PN_BREAK`（SHORT） |
| | `test_one_trigger_per_pattern` | 終値抜けの後にもう 1 度抜けても 2 個目は出ない |
| | `test_failed_and_expired` | 終値が `extreme + 1.0 × ATR` を超える → 以後トリガなし。確定から 49 本目の抜け → なし |
| | `test_late_flag` | 最後の山の足と確定の足の間に終値抜けがあった型 → `pn_late == 1` |
| | `test_no_lookahead_truncation` | 実データ H1 3,000 本と先頭 2,400 本: `k <= 2399` の `PN_BREAK` の (id, stop, attrs) が一致 |
| `test_divergence.py` | `test_bearish` | `div_from` に手作りのピボット: 山 (価格 1.10 → 1.11、RSI 70 → 60) → `"SHORT"` |
| | `test_bullish` | 谷 (価格 1.10 → 1.09、RSI 30 → 40) → `"LONG"` |
| | `test_both_neutral_none` | 両方成立 → `"BOTH"`。どちらも不成立 → `"NEUTRAL"`。山も谷も 1 つずつ → None |
| `test_legacy_vote.py` | `test_ewm_matches_definition` | `ewm_mean([1,2,3,4], 0.5, 2)` == `[nan, 1.5, 2.25, 3.125]` |
| | `test_vote_rule` | 手で作った指標: rsi 25、hist>0 かつ macd>signal、sma20>sma50、bb_pos 0.5 → buy 3 → +1。buy 2 → 0。buy 3・sell 3 はあり得ないが `buy > sell` を別に確認 |
| | `test_onset_only` | action が `[0,1,1,1,0,−1,−1]` → トリガは添字 1（LONG）と 5（SHORT）だけ |
| | `test_stop_is_2_atr` | `abs(c[k] − stop) == pytest.approx(2.0 × atr[k])` |
| | `test_matches_legacy_app_when_available` | T のクローンがあれば（無ければ `pytest.skip("旧アプリのクローンがありません")`）、実データ H1 の先頭 1,500 本で T の `build_snapshot` + `technical_signal`（各足までの窓で呼ぶ）と `vote_series().action` が、足 50 以降で完全に一致。pandas はテストの中だけで import |
| `test_factors_c2.py` | `test_columns_superset_of_c1` | `compute_factors_c2` のキー ⊇ `compute_factors` のキー、追加の列 = `c2_columns(("BAR",))` |
| | `test_event_columns_none_without_calendar` | カレンダーなしの文脈 → `f_ev2_s_clear is None`、`x_ev2_cov_s == 0` |
| | `test_event_columns_real_inside_coverage` | 実ファイルのカレンダー + `small_h1_ctx` 相当: 範囲内の足で `f_ev2_s_clear in (0, 1)`（**第 1 周の穴 (1) が埋まったことの確認**） |
| | `test_htf2_profile_columns` | P_H1: `c_htf2_known <= 3`、`f_htf2_all` は `c_htf2_known == 3` の時だけ値。P_M5: `f_ma_side_w1 is None` |
| | `test_line_distance_mirror` | LONG の `ln_dist_behind_atr` == SHORT の `ln_dist_ahead_atr`（同じ足） |
| | `test_groups_c2` | `c2_groups_tech − c_groups_tech in (0, 1)` |
| | `test_truncation_invariance_factors` | 実データ H1 3,000 本と 2,400 本: 足 2,399 の `compute_factors_c2`（LONG・SHORT）が全列一致 |
| `test_triggers_c2_stage2.py` | `test_all_kinds_known` | 返るトリガの `kind` は全部 `ALL_KINDS` の中。id は重複しない |
| | `test_truncation_invariance_all` | 実データ H1 3,000 本 vs 2,400 本、実データ M5（`small_real`）全体 vs 8 割: `k` が切り詰めの最後以下のトリガの (id, stop, dup_of, attrs) が完全に一致 |
| | `test_line_placebo_rows_exist` | `small_h1_ctx`: `source == "PLACEBO"` の `LB1_TOUCH` が 1 件以上（プラセボが実際に動いている） |
| | `test_level_triggers_unchanged_by_stage2` | `find_triggers_c2` のうち `kind in research.triggers.KINDS` の部分 == `level_triggers`（段階 1 と同じ） |
| | `test_null_random_walk_lines` | 合成 M5 6,000 本 × seed (0,1,2)、コスト `zero`、`X_P10_10`、本物・代表・重なりなし: `LINE_KINDS` をまとめた平均が 3 標準誤差以内（n >= 100）。`PN_BREAK` も同じ（n >= 30 の時だけ判定し、足りなければ件数を報告に書く） |
| `test_prereg_c2.py`（追加） | `test_stage2_prereg_files` | `prereg_files()` が 7 個になり、`params_c2.json`・`registry_c2.json` が生成結果と一致 |

`prereg_c2.prereg_files()` に `params_c2.json`（`params_json()`）と `registry_c2.json`（`registry_c2_json()`）を足す。段階 1 の 5 ファイルの中身は **変えない**
（`analysis_plan_c2.json` は段階 1 で §3.4・§3.5 を写してあるので、段階 2 で書き換えない。書き換えが必要になったら止めて報告）。

**コミットの順番**: (A) 段階 2 のコードとテスト、(B) 別コミットで `research_state/c2/prereg/{params_c2,registry_c2}.json`（メッセージ `prereg(c2): 事前登録（段階 2）— 実データの集計より前`）。
この (B) のコミットの `git rev-parse HEAD` が **事前登録のコミット**。段階 3 の最初に `prereg_hash` をこのコミットの内容で計算し、以後 `research_state/c2/prereg/` を変えない。

### 2.11 完了条件（§0.5 に加えて）

```bash
python3 -m pytest -p no:warnings tests/research_c2 2>&1 | tail -1
python3 -m fx_monitor.tools.research2_prereg --check && echo PREREG_OK
python3 - <<'PY'     # 件数だけ（成績は出さない）。出力を報告に貼る
from collections import Counter
from tests.helpers.c2 import small_h1_ctx
from fx_monitor.research.c2.profiles import P_H1
from fx_monitor.research.c2.triggers_c2 import find_triggers_c2
c = Counter((t.kind, t.source, t.dup_of is None) for t in find_triggers_c2(small_h1_ctx(), P_H1, "H1"))
for key in sorted(c): print(key, c[key])
PY
git diff --stat 786f3e0 -- src/fx_monitor/live src/fx_monitor/research/level_objects.py src/fx_monitor/research/owner_line.py | tail -1   # 何も出ない
```

### 2.12 やってはいけないこと

- `live/structure_detector.py`・`research/owner_line.py`・`research/level_objects.py` を変えない（呼ぶだけ）。
- 実体抜け・タッチ数・収まり率で **行を捨てない**（線・チャネルという「対象を作る条件」は §2.3〜§2.5 に書いた物だけ。それ以外の絞り込みを足さない）。
- 型・線の許容幅を、件数を見て変えない。件数が少なくても（例: `PN_BREAK` が 30 件未満）そのまま報告する。
- 切り詰めのテストが落ちたら、テストをゆるめずに先読みの原因を直す。直せなければ止めて報告。

---

## 3. 段階 3 — 長期の設定・検定・報告

**前提**: 段階 2 の事前登録コミットが済んでいること。`python3 -m fx_monitor.tools.research2_prereg --check` が通り、`git status --porcelain -- research_state/c2/prereg src` が空であること
（空でなければ `research2_build` は終了コード 2 で止まる）。

### 3.1 作るファイル

src（7）: `src/fx_monitor/research/c2/{table_c2,analysis_c2,gate_effect,concentration,report_c2}.py`、`src/fx_monitor/tools/{research2_build,research2_report}.py`

tests（7）: `tests/research_c2/test_{table_c2,analysis_c2,gate_effect,concentration,report_c2,candidates_c2,tools_research2}.py`

生成物（コミットする）: `research_state/c2/{p_m5,p_h1}/discovery/{triggers.csv.gz,outcomes.csv.gz,baseline_fair.csv,manifest.json,summary.json,candidates.json}`、
`research_state/c2/{p_m5,p_h1}/validation_log.jsonl`、候補があった時だけ `…/validation/*`、`docs/research/report_c2.md`

### 3.2 `c2/table_c2.py`

```python
TRIGGER_META_COLS_C2: tuple[str, ...] = research.table.TRIGGER_META_COLS + (
    "profile_id", "month_id", "block_a", "block_b", "family", "level_type", "origin")
OUTCOME_COLS_C2: tuple[str, ...] = research.table.OUTCOME_COLS + ("nights_held",)
BASELINE_COLS_C2: tuple[str, ...]            # FairBaseline のフィールド名
TABLE_FILES_C2 = ("triggers.csv.gz", "outcomes.csv.gz", "baseline_fair.csv")

def build_tables_c2(profile: Profile, split: str, out_dir: Path, *, m5_path: Path | None, h1_path: Path,
                    owner_dir: Path = Path("owner_inputs"), prereg_dir: Path = Path(PREREG_DIR),
                    repo_root: Path = Path("."), progress: bool = False) -> Provenance
def load_joined_c2(run_dir: Path, profile: Profile, split: str, exit_id: str, cost_tag: str = "x1") -> list[dict]
```

```
build_tables_c2(profile, split, …):
    split が "DISCOVERY" / "VALIDATION" 以外 → ValueError（LOCKBOX は作れない）
    1. 足を読む（load_ohlc_csv）。**区分より後の足を捨てる**: h1 = truncate_for_split(profile, split, h1)。P_M5 は m5 も同じ
    2. cal = load_covered_calendar(owner_dir)；store = build_store_c2(profile, m5=…, h1=…)；ctx = build_context_c2(profile, store, calendar=cal)
    3. prepare_books(ctx, profile)；for tf in profile.trigger_tfs: found[tf] = find_triggers_c2(ctx, profile, tf)
       表に入れるのは split_of(profile, t.t_close_k) == split のトリガ（全部。絞らない）。並びは (tf, k, source, kind, side, id)。id の重複は ValueError
    4. triggers.csv.gz: 列 = TRIGGER_META_COLS_C2 + research.factor_registry.factor_columns(("TRIGGER","BAR","LEVEL","GROUP")) + c2_columns(("TRIGGER","BAR"))
       行 = {**compute_factors_c2(ctx, profile, t.tf, t.k, t.side), **dict(t.attrs), **meta}。(tf, k, side) ごとに因子をキャッシュ
       meta: block_a = block_id(profile.block_a, t_close_k)、block_b = 同 block_b、week_id・day_id・month_id も入れる
    5. outcomes.csv.gz: 各トリガ × exits_for(profile_id)（COMPUTED だけ）× コストのタグ（SENS_EXITS[profile_id] の出口は x1・zero・x2、他は x1）
       research.sim.simulate(base_bars, t, spec, COST_TAGS[tag], pip, events=ctx.usable_events(), cost_tag=tag)
       → research.sim.mark_overlap（既存。(source, kind, tf, exit, cost) ごと）
       nights_held = CLOSED の行だけ profiles.nights_held(entry_t, exit_t)、他は None
    6. baseline_fair.csv: for tf、for exit_id in profile.baseline_exits、for kind in ALL_KINDS:
       rows = 主要行（source REAL・代表・重なりなし・CLOSED・その exit・x1）の (トリガ, r)
       fair_baseline(ctx, profile, tf, kind, rows, bar_outcomes(ctx, profile, tf, exit_id), split_mask)
       加えて kind="ALL_BARS" の行（全部の足・両方向の平均。research.baseline.all_bars_stats と同じ式）を tf × exit ごとに 1 行
    7. write_manifest(out_dir, make_provenance(profile.profile_id, split, [入力の CSV 2 つ, owner_inputs/event_coverage.json,
       存在するイベントファイル], prereg_hash(prereg_dir), repo_root=repo_root), TABLE_FILES_C2)
       manifest には coverage_summary(cal)、足の品質（quality_summary）、トリガ数（kind × source）も入れる
load_joined_c2: 最初に provenance.load_run(run_dir, profile_id=…, split=…) を呼ぶ（**出どころの検査を通らない表は読まない**）。
    その後は research.table.load_joined と同じ結合（結果の stop は exit_stop という名前にする。C1-49）
```

### 3.3 区分の使い方（厳守）

| 区分 | 第 2 周でやること |
|---|---|
| DISCOVERY | 表を作り、F1〜F8 と候補選びを行う |
| VALIDATION | **候補があったプロファイルだけ**、候補の行だけを 1 回評価する。候補が無ければ表も作らない（開けない） |
| LOCKBOX（P_H1 だけ） | **開けない**。`truncate_for_split` と `build_tables_c2` が拒否する。`execution` の再生も拒否する（§4.7）。段階 5 の突き合わせも使わない |

検証は 1 回: `validation_log.jsonl` にそのプロファイルの行が既にあれば、`--force-revalidate` 無しでは実行しない。記録は計算の **前** に書く（C1-56 と同じ）。
「候補なし」の行は `append_jsonl_once(path, {"profile_id":…, "prereg_hash":…, "result":"NO_CANDIDATE", "run_id":…}, ("profile_id","prereg_hash","result"))` で書く
（何度実行しても 1 行。第 1 周の穴の修理）。

### 3.4 事前登録する仮説族（`analysis_plan_c2.json` の中身。段階 1 がこの表を写す）

共通: 主要行（§0.7）、主軸の出口、コスト x1、統計量はコスト後の期待値（R）。区間はブロック A とブロック B の 2 種類（各 5,000 回、seed 20261223）。
p 値はブロック A（両側。F1 だけ片側の `p_real_ge`）。多重比較は **族ごとに** BH（q = 0.10）。プロファイルごとに別々に行う。時間足は混ぜない。
セルは n < 30 を「件数不足」（数字を出さない）、30 以上 100 未満を「参考」、100 以上を「主要」。**「支持」= BH を通り、差が正で、比べる群が全部 100 件以上**（C1-52 と同じ）。

| 族 | 問い | 検定 1 つの単位 | 統計量 | 検定の数（上限） |
|---|---|---|---|---|
| F1 | トリガは公平なランダム基準より良いか | (時間足, 種類 13, 基準の出口) | `FairBaseline.diff` と `p_real_ge`（2,000 seed）。`UNMEASURABLE` は「測定不能」と表示し、検定の数に入れない | P_M5: 2×13×1、P_H1: 1×13×2 |
| F2 | 本物はプラセボより良いか | (時間足, 種類)。水準 5 種・線 5 種・`CV_BREAK` | `diff2`（REAL − PLACEBO）の `p_a` | 時間足 × 11 |
| F3 | 確認・リテストに価値があるか | (時間足, 組)。組: `T3_REJECTION` − `B1_TOUCH`、`T2_BREAK_CONFIRM` − `B2_BREAK`、`T1_BREAK_RETEST` − `B2_BREAK`、線の同じ 3 組、`PN_BREAK` の `pn_break_thr` 1 − 0、`pn_late` 0 − 1 | `diff2` の `p_a` | 時間足 × 8 |
| F4 | 重なりの数が増えると良くなるか | (時間足)。本物の全種類（`LEGACY_VOTE` を除く）をまとめる | `r` を `c2_groups_tech` に回帰した傾き（`research.stats.block_bootstrap_slope`、ブロック A）。**隣に** プラセボの行で `c2_groups_placebo` に回帰した傾きを表示（検定しない）。本物の傾きの下限 > プラセボの傾き、も表示 | 時間足 × 1 |
| F5 | 上位足の向きにそろうと良くなるか | (時間足, 列)。列: `f_htf2_all`、`f_htf2_none`（逆向き。期待は負）、上位足 3 本の `f_ma_side_*` 各 1 | `stratified_lift`（向きで層に分ける）の `p_a`。`c_htf2_n` の傾きは表示だけ | 時間足 × 5 |
| F6 | イベント（区分 S）の近さ・後の局面で変わるか | (時間足, 比べ方)。`f_ev2_s_clear` の 1 − 0、`x_ev2_regime` の `PRE_2H`・`POST_2H`・`POST_DAY`・`EVENT_DAY_PRE` それぞれ − `CLEAR`。**`x_ev2_cov_s == 1` の行だけ** | `stratified_lift` / `diff2` の `p_a`。範囲内の行の割合を必ず表示 | 時間足 × 5 |
| F7 | 因子ごとの成立 − 不成立（向きで層別） | (時間足, 列)。第 1 周の台帳で `test=True` の `f_` 列（P_H1 では `C1_NOT_TESTED_IN_H1` を除く）と `REGISTRY_C2` の `test=True` の列 | `stratified_lift` の `p_a`。表は **`lo_a` の降順**（`sort_lifts`）で、`sign_agree`・`lift_long`・`lift_short`・`single_side` の列を付ける | 列の数 × 時間足（実数を印字） |
| F8 | 時間帯で変わるか | (時間足, セッション)。`x_session` の各値 − それ以外 | `diff2` の `p_a`。UTC の時ごとの表は探索（p 値なし） | 時間足 × 5 |

探索（p 値なし・候補にしない）: 出口ごとの表、コスト 0・1 倍・2 倍、`LEGACY_VOTE` の成績（旧アプリの方法の測り直し。出口 `X_HA20_30` も並べる）、
スワップの感度（P_H1: `exp_r − mean(nights_held × 0.5 pips / risk_pips)`）、関門の効果（§3.5）、偏りの警告（§3.6）、T の仮説 R6・R8（総括 A32。NY 時間は弱いか／損切りと利確で保有時間が違うか。表示だけ）。

**MDE（見つけられる差の大きさ）**: 族ごとに `family_mde`（§1.5）を印字する: 検定の数 m、α = q/m、検出力 0.80 での MDE の最小と中央値（R）。
F1 は `(lo_a, hi_a)`、他は差の区間から標準誤差を出す。「この族は、差が ○○R 以上ないと見つけられない」と日本語で書く。

**候補（プロファイルごとに最大 3。人は選ばない）**

候補の関門（全部必要）: (1) n >= 100、(2) `gate_both`: 期待値のブロック A の下限 > 0 **かつ** ブロック B の下限 > 0、(3) 偏りの警告なし（§3.6 のブロック A の軸）、
(4) コスト 2 倍でも期待値 > 0（主軸の出口が感度の対象のとき）、(5) P_H1 はスワップ感度の期待値 > 0。[C2決定] C2-19

| 枠 | 規則 |
|---|---|
| A | 時間足ごとに g = 2, 3, 4, 5 の小さい方から、`c2_groups_tech >= g` の行が関門を通る最初の g。複数の時間足で通れば A の下限が大きい方 |
| B | F5・F6・F7 で「支持」になった因子のうち `lo_a` が最大の 1 つ。その成立行が関門を通る時だけ（通らなければ空。次点に進まない。C1-53） |
| C | (時間足, 種類) のセルのうち関門を通り、かつ F1 が測定可能なら `FairBaseline.lo_a > 0` のもので、期待値の A の下限が最大の 1 つ。`LEGACY_VOTE` は対象外 |

検証の判定（候補だけ・VALIDATION の主要行）: n < 30「件数不足」／A・B の下限が両方 > 0「検証期間でも正」／期待値 > 0「向きは同じ・未確定」／それ以外「再現せず」。
**検証を通っても採用ではない**。P_H1 は LOCKBOX が残っている、と報告に書く。P_M5 の発見期間は第 1 周で見た期間、とも書く。

### 3.5 `c2/gate_effect.py` — 関門の効果（T `decision_trace_build.py:2006-2030` の考え方）

「この条件のときは見送る」という関門を、**行を消さずに**、見送った行の損益で測る。

```python
GATES: tuple[tuple[str, str, str, object, str], ...] = (       # (gate_id, 列, 演算, 値, 日本語)
    ("G_EVENT_S",   "f_ev2_s_clear",     "==", 0,     "区分 S の発表の前後（−30〜+60 分）は見送る"),
    ("G_HTF_NONE",  "f_htf2_none",       "==", 1,     "上位足 3 本が全部逆向きなら見送る"),
    ("G_STOP_COST", "t_stop_ge_5x_cost", "==", 0,     "損切り幅が往復コストの 5 倍未満なら見送る"),
    ("G_SESSION",   "x_session",         "==", "OFF", "主要市場が開いていない時間は見送る"),
    ("G_CONFL_LT2", "c2_groups_tech",    "<",  2,     "重なりが 2 グループ未満なら見送る"),
)

@dataclass(frozen=True)
class GateEffect:
    gate_id: str
    n_total: int
    n_unknown: int             # 列が None の行（見送りに数えない）
    n_skipped: int
    protected_n: int           # 見送った行のうち負け（r < 0）の数          ← PROTECTED
    protected_r: float         # その損失の合計（正の数で表示: −Σr）
    cost_n: int                # 見送った行のうち勝ち（r > 0）の数          ← COST_OPPORTUNITY
    cost_r: float              # 逃した利益の合計（Σr）
    net_r: float               # protected_r − cost_r（正なら関門は得）
    exp_all: float | None      # 全行の期待値
    exp_kept: float | None     # 見送らなかった行の期待値
    kept_n: int
    lo_a: float | None         # exp_kept − exp_all の差ではなく、見送った行の平均 r の A の区間（上限 < 0 なら「見送りは得」）
    hi_a: float | None

def gate_effect(rows: Sequence[Mapping], gate: tuple, blocks_a: np.ndarray) -> GateEffect
def gate_table(rows: Sequence[Mapping], blocks_a: np.ndarray) -> list[GateEffect]
```

対象の行: 主要行・本物・主軸の出口・x1（時間足ごと、種類は全部まとめる。`LEGACY_VOTE` は別の表）。n_skipped < 30 のときは `lo_a`・`hi_a` を None にし「件数不足」と表示。p 値は出さない（探索）。

### 3.6 `c2/concentration.py` — 偏りの警告（K `attribution/concentration.py` の考え方）

```python
@dataclass(frozen=True)
class ConcWarning:
    axis: str            # "block_a" | "block_b" | "session"
    bucket: str
    share: float         # |Σr（その区画）| / |Σr（全体）|
    kind: str            # "PNL"（損益の偏り）| "COUNT"（件数の偏り）

def concentration(r: np.ndarray, axes: Mapping[str, np.ndarray], *, threshold: float = CONC_SHARE) -> list[ConcWarning]
```

```
各 axis・各区画: 全体の Σr の絶対値 > 0 で、|Σr（区画）| / |Σr（全体）| > 0.50 → PNL の警告。件数の割合 > 0.50 → COUNT の警告。
（K と同じ: 割合は絶対値どうしの比。1 を超えることがある）
```

報告のどの成績の行にも、警告があれば「⚠ 1 つの月（2025-03）が合計の 63% を占める」のように付ける。候補の関門 (3) は `block_a` の PNL の警告を見る。

### 3.7 `c2/analysis_c2.py`

```python
def main_rows_c2(rows: Sequence[Mapping]) -> list[Mapping]             # research.analysis.main_rows と同じ条件
def run_discovery_c2(state_dir: Path, profile: Profile) -> dict        # state_dir = research_state/c2/p_h1 など
def select_candidates_c2(summary: Mapping, profile: Profile) -> list[dict]
def verdict_validation_c2(cell: Mapping) -> str
def run_validation_c2(state_dir: Path, profile: Profile, candidates: Sequence[Mapping], *, force: bool = False) -> dict
```

`run_discovery_c2` は `load_joined_c2`（出どころの検査つき）で読み、§3.4 の F1〜F8・探索・MDE・関門の効果・偏りを計算して
`discovery/summary.json`（`stamp(payload, prov)` で `_provenance` つき）と `discovery/candidates.json` を書き、manifest を書き直す（`write_manifest` に 2 ファイルを足す）。
`summary.json` のキー: `profile_id`、`funnel`（トリガ数 → 代表 → 重なりなし → 損益確定、種類 × source）、`cells`、`F1`…`F8`（各 `rows`、`m`、`n_supported`、`mde`）、
`exploratory`、`gates`、`concentration`、`coverage`（イベントの範囲内の行の割合）、`uneval_rate`。

### 3.8 `c2/report_c2.py` と入口

```python
def render_report_c2(state_root: Path = Path("research_state/c2")) -> str      # 日本語の Markdown。provenance_line を各プロファイルの節の先頭に入れる
```

報告 `docs/research/report_c2.md` の節（この順。どのページにも「暫定」と書く）:

| 節 | 中身 |
|---|---|
| 0 | 結論（3 行）: 候補の数、検証の結果、言えること・言えないこと |
| 1 | **第 1 周からの変化**（やさしい日本語）: ファンダの因子が実際の値になった（範囲内の行の割合）／斜め線・チャネル・型が「入る場所」になった／上げと下げの両方がある 2 年 9 か月で測った／ランダム基準を公平にした／候補の関門を厳しくした／旧アプリの多数決を測り直した。**変わっていない点**（データの出どころ、コストは仮定、bid/ask なし、M1 なし）も書く |
| 2 | データと前提: 期間・本数・区分の日付（§0B.2）、コストの表、**スワップは入っていない**（§0B.4 の 4 項目をそのまま）、イベント表は owner 未確認・区分 S だけ |
| 3 | 正直ブロック（必須）: 見た期間と見ていない期間、LOCKBOX は未開封、P_M5 は再利用、検定の総数、MDE、測定不能のセルの数、件数不足のセルの数 |
| 4 | プロファイル P_H1: 件数の流れ → 種類ごとの成績（勝率・**損益分岐の勝率**・純期待値 R・件数・A/B の区間・偏りの警告）→ F1〜F8（各族: 表・検定の数・支持の数・MDE）→ 関門の効果 → 探索 |
| 5 | プロファイル P_M5: 同じ構成 |
| 6 | 旧アプリの多数決（`LEGACY_VOTE`）: コスト 0・1 倍・2 倍、出口 `X_HA20_30` と主軸。件数が少ないことを明記 |
| 7 | 候補と検証: 規則の文、関門の各条件の値、検証の判定。候補なしなら「候補なし。検証期間は開けていない」 |
| 8 | 次に必要なもの（owner に頼むこと: イベント表の確認、bid/ask のあるデータ、M1） |

勝率を出す所には必ず「損益分岐の勝率・純期待値・件数・区間」を同じ行に置く。DIR の因子はすべて向きで層別した値（`lift_long`・`lift_short`・`sign_agree`）を出す。

入口:

```bash
python3 -m fx_monitor.tools.research2_build --profile P_H1 --split DISCOVERY     # 表を作る（P_M5 も同じ）
python3 -m fx_monitor.tools.research2_report                                    # 両プロファイルの発見の集計 → 候補 → （候補があれば検証）→ 報告
python3 -m fx_monitor.tools.research2_report --force-revalidate                 # 使わない（owner の指示がある時だけ）
```

`research2_build` の既定の入力: `data/ohlc/yf_eurusd_m5_60d_20261222.csv`、`data/ohlc/yf_eurusd_h1_730d_20261222.csv`、`owner_inputs/`。
`--split VALIDATION` は `candidates.json` に候補が 1 つ以上ある時だけ受け付ける（無ければ終了コード 2 と「候補がないので検証期間は開けません」）。`--split LOCKBOX` は argparse の choices に無い。

### 3.9 テスト（段階 3）

小さい実データ（`small_h1_ctx` と同じ先頭 3,000 本の CSV を `tmp_path` に書き、区分の境界を `dataclasses.replace(P_H1, t_discovery_start=…, t_validation_start=…, t_lockbox_start=…)` で前に寄せたプロファイル）で動かす。

| ファイル | テスト名 | 確認すること |
|---|---|---|
| `test_table_c2.py` | `test_build_writes_files_and_manifest` | 4 ファイルができ、`load_run` が通る。`triggers.csv.gz` の列に `f_ev2_s_clear`・`ln_dist_behind_atr`・`block_a` がある |
| | `test_rows_never_filtered` | 表の行数 == その区分の `find_triggers_c2` の件数（`dup_of` つきも、`NO_ENTRY` も残る） |
| | `test_discovery_never_reads_validation_bars` | 検証期間の足の値を全部 +1.0 した CSV で作っても、DISCOVERY の 3 つの表がバイト単位で同じ |
| | `test_lockbox_rejected` | `build_tables_c2(P_H1, "LOCKBOX", …)` → ValueError |
| | `test_load_joined_requires_provenance` | manifest を消す → `ProvenanceError`。表に 1 バイト足す → `ProvenanceError` |
| | `test_deterministic` | 2 回作る → 全ファイルの sha256 が同じ |
| | `test_nights_held_only_closed` | `outcome` が CLOSED でない行の `nights_held` は空 |
| `test_analysis_c2.py` | `test_summary_has_8_families_and_mde` | `summary["F1"]`…`["F8"]` があり、各 `mde` は None か `m`・`alpha`・`mde_min` を持つ |
| | `test_f1_unmeasurable_not_counted` | `status == "UNMEASURABLE"` の行は `bh` が None、`m` に入っていない |
| | `test_f7_sorted_and_stratified` | `F7.rows` の `lo_a` が降順（None は最後）。各行に `sign_agree`・`lift_long`・`lift_short` |
| | `test_f6_only_covered_rows` | カレンダーなしで作った表 → F6 は全部「測定不能」、`coverage == 0.0` |
| | `test_f4_has_placebo_slope` | `F4.rows[0]` に `slope` と `slope_placebo` |
| | `test_support_needs_bh_and_100` | 手で作った結果: BH 通過・差 +・n1 = 99 → 支持でない。n1 = n0 = 100 → 支持。差が負 → 不支持 |
| | `test_summary_stamped` | `summary["_provenance"]["run_id"]` が manifest と同じ |
| `test_gate_effect.py` | `test_protected_and_cost` | 10 行: 関門に当たる 4 行の r = [−1, −1, +1, −0.5]、当たらない 6 行は +0.2 → `protected_n == 3`、`protected_r == 2.5`、`cost_n == 1`、`cost_r == 1.0`、`net_r == 1.5`、`kept_n == 6`、`exp_kept == pytest.approx(0.2)` |
| | `test_unknown_not_skipped` | 列が None の行は `n_unknown` に入り、見送りに数えない |
| | `test_five_gates` | `len(GATES) == 5`、id がこの計画の表と同じ |
| `test_concentration.py` | `test_pnl_share_over_half` | r の合計 +10 のうち 1 つの月が +6 → その月に PNL の警告、`share == pytest.approx(0.6)` |
| | `test_exactly_half_no_warning` | ちょうど 0.50 → 警告なし |
| | `test_count_share` | 件数の 60% が 1 セッション → COUNT の警告 |
| | `test_zero_total_no_warning` | 合計 0 → PNL の警告なし（0 で割らない） |
| `test_candidates_c2.py` | `test_gate_needs_both_blocks` | セル（n 150、`lo_a` +0.02、`lo_b` −0.01）→ 候補にならない。`lo_b` +0.01 → なる |
| | `test_concentration_blocks_candidate` | 上の通るセルに `block_a` の PNL 警告 → ならない |
| | `test_max_three_and_legacy_excluded` | 通るセルが 10 個あっても候補 <= 3。`LEGACY_VOTE` のセルは枠 C に入らない |
| | `test_no_candidate_log_idempotent` | 候補なしで `run_validation_c2` を 3 回 → `validation_log.jsonl` は 1 行、`validation/` フォルダは無い |
| | `test_validation_once` | 候補ありで 1 回実行 → 2 回目は `force=False` で例外（メッセージに `--force-revalidate`） |
| | `test_verdicts` | n 29 → 「件数不足」、(lo_a, lo_b) = (+, +) → 「検証期間でも正」、期待値 + で下限 − → 「向きは同じ・未確定」、期待値 − → 「再現せず」 |
| `test_report_c2.py` | `test_sections_and_honesty` | 見出し 0〜8 がある。「暫定」「スワップ」「LOCKBOX」「損益分岐」「第 1 周からの変化」「owner 未確認」の語がある |
| | `test_provenance_comment_present` | `<!-- provenance run_id=` が各プロファイルに 1 つ |
| | `test_no_wallclock` | 2 回描いて同じ文字列 |
| `test_tools_research2.py` | `test_build_refuses_dirty_prereg` | 一時の git リポジトリで prereg を変更した状態 → 終了コード 2 |
| | `test_validation_refused_without_candidates` | `--split VALIDATION`、候補なし → 終了コード 2 |
| | `test_lockbox_not_a_choice` | `--split LOCKBOX` → argparse の終了コード 2 |

### 3.10 実データでの実行（この順。出力の末尾を報告に貼る）

```bash
python3 -m fx_monitor.tools.research2_prereg --check && git status --porcelain -- research_state/c2/prereg src   # 空であること
python3 -m fx_monitor.tools.research2_build --profile P_H1 --split DISCOVERY
python3 -m fx_monitor.tools.research2_build --profile P_M5 --split DISCOVERY
python3 -m fx_monitor.tools.research2_report
git add research_state/c2/p_h1 research_state/c2/p_m5 docs/research/report_c2.md   # コードのコミットとは別のコミットにする
```

コードとテストを先にコミットし（コミット A）、**その後で** 実データの表と報告を作ってコミットする（コミット B）。`git_sha` に `-dirty` が付いた出力はコミットしない。

### 3.11 やってはいけないこと

- 結果を見てから、族・列・閾値・出口・区分の日付を変えない。変えたくなったら止めて報告する。
- 候補が無いのに VALIDATION の表を作らない。LOCKBOX に触れない。
- 「支持」が 0 でも、条件をゆるめて候補を作らない。「候補なし」が正しい結果。
- P_M5 の結果を使って P_H1 の候補を選ばない（逆も同じ）。
- 報告に時刻・所要時間を入れない。

---

## 4. 段階 4 — 実行パッケージ（隔離・ネットワークなし・既定は dry-run）

**owner の方針変更（2026-12-22）**: 「発注・ブローカー・通知のコードは永久に禁止」を owner が取り下げた（「取り込まないものは取り込めよ、元々つくったんだろ？」）。
旧アプリの模擬ブローカー・リスク管理・通知を、**隔離したサブパッケージ `src/fx_monitor/execution/`** に移植する（総括 §4.2・§4.3）。

**変わらないこと**: 本物のお金の発注経路は作らない（旧アプリにも無かった。足すことは禁止）。デモ口座のゲートウェイ（owner の口座とトークンが要る）は **第 2 周では作らない**。
外部の通知サービスも作らない。ネットワークに触れるコードは 1 行も書かない。`src/fx_monitor/live/safety_guard.py` は変えない。

### 4.1 作るファイルと依存の向き

src（10）: `src/fx_monitor/execution/{__init__,risk,risk_gate,ledger,fills,sim_gateway,mark_loop,notifier,rules,cli}.py`

tests（9 + `__init__.py`）: `tests/execution/test_{risk,risk_gate,ledger,fills,sim_gateway,mark_loop,notifier,cli,isolation}.py`

変更: `.github/workflows/safety_lint.yml`（§4.9）、`README.md`・`.env.example`（§4.10）、`pyproject.toml`（§4.8）、追補 6 ファイル（§4.10）

- 依存は一方向: `execution` → `research`・`research.c2`・`market`・`structure`。**逆向きの import は禁止**（`live`・`research`・`market`・`structure`・`corpus`・`tools`・`offline`・`scripts/` から `execution` を import しない）。
- **ファイル名の決まり**: `research` を import すると `fx_monitor.live` が読み込まれ、その見張り（`safety_guard`）が「読み込まれたモジュール名」に禁止の文字列が含まれると例外を出す。
  だから `execution/` と `tests/execution/` の **ファイル名・フォルダ名に、安全 lint 1 本目の語を入れない**（模擬ブローカーのファイルは `sim_gateway.py`）。クラス名・関数名はファイルの中なので自由。
- 使ってよいライブラリ: 標準ライブラリ + numpy。`requests`・`urllib`・`http`・`socket`・`httpx`・`aiohttp`・`websocket`・`smtplib`・`subprocess` を import しない。
- 時刻: 再生では **足の時刻**（シミュレーションの時刻）だけを使う。`time.time()`・`datetime.now()` を呼ばない（台帳が決定的になる）。

### 4.2 `execution/risk.py` — 枚数計算（T `risk.py:86-150` の移植 + 修理）

```python
MAX_RISK_PCT: float = 0.01          # これを超える指定は拒否（総括 B1。設計 §5.10 は 0.25〜0.5% から始める）
DEFAULT_RISK_PCT: float = 0.005

@dataclass(frozen=True)
class AccountSpec:
    currency: str                   # "JPY" | "USD"
    balance: float                  # 口座の通貨
    risk_pct: float = DEFAULT_RISK_PCT
    quote_to_account: float = 1.0   # 価格の通貨（EURUSD なら USD）1 単位 = 口座の通貨いくら。円口座なら USDJPY のレート（**仮定の値**を CLI で渡す）
    unit_step: int = 1000           # 切り捨ての単位（通貨）
    max_units: int = 100_000        # 1 回の上限

@dataclass(frozen=True)
class RiskPlan:
    side: str                       # "LONG" | "SHORT"
    entry: float
    stop: float
    take_profit: float
    units: int
    risk_pips: float
    risk_account: float             # 損切り時の損失（口座の通貨。切り捨て後の実際の値）
    reward_to_risk: float
    rejected: str | None            # None | "RISK_PCT_GT_MAX" | "UNITS_LT_STEP" | "UNITS_GT_MAX" | "STOP_SIDE"

def position_size(capital: float, entry: float, stop: float, risk_pct: float = 0.01) -> float     # T risk.py:86-102 と同じ式・同じ例外
def plan_trade_structural(side: str, entry: float, stop: float, take_profit: float, account: AccountSpec, pip: float) -> RiskPlan
```

```
plan_trade_structural:           # 損切りは ATR の 2 倍ではなく、トリガの構造の損切り（Trigger.stop / SimResult.stop）を渡す
    account.risk_pct > MAX_RISK_PCT → rejected="RISK_PCT_GT_MAX"、units=0
    LONG で stop >= entry、SHORT で stop <= entry → rejected="STOP_SIDE"
    dist = |entry − stop|；risk_amount = balance × risk_pct
    raw = risk_amount / (dist × quote_to_account)          # = position_size(balance / quote_to_account, entry, stop, risk_pct)
    units = floor(raw / unit_step) × unit_step
    units < unit_step → "UNITS_LT_STEP"；units > max_units → "UNITS_GT_MAX"（切り詰めずに拒否）
    risk_account = units × dist × quote_to_account；risk_pips = dist / pip；reward_to_risk = |take_profit − entry| / dist
```

ケリー（T `kelly_fraction`・`fractional_kelly`）は移植しない（検証を通った規則が無い段階では入力が無い。[C2決定] C2-20）。証拠金の検査は無い、と README に書く。

### 4.3 `execution/ledger.py` — 追記専用の台帳（T に無かった物。総括 B4）

ファイル形式: **JSONL**。1 行 = `{"seq": int, "prev_sha256": str, "type": str, "payload": {...}, "sha256": str}`。
`sha256` = `sha256(json.dumps({"seq":…, "prev_sha256":…, "type":…, "payload":…}, ensure_ascii=False, sort_keys=True, separators=(",",":")))`。最初の行の `prev_sha256` は `"0" × 64`。
（設計 §5.9 のフォワード記録と同じ連鎖。）

| type | payload | いつ書くか |
|---|---|---|
| `RUN_START` | `rule`（§4.6 の dict）、`account`、`limits`、`cost_tag`、`profile_id`、`t_from`、`t_to`、`prereg_hash`、`schema`（"ledger.1"）、`mode`（"paper"） | 再生の最初 |
| `SIGNAL` | `trigger_id`、`t`（足の終値時刻）、`side`、`kind`、`tf`、`decision`（"TAKE" / "BLOCKED" / "SKIPPED"）、`first_block`、`blocks`（全部の理由）、`state`（関門に渡した値） | トリガのたび。**結果が出る前に**書く |
| `OPEN` | `position_id`、`trigger_id`、`plan`（RiskPlan）、`fill`（ExecutionFill）、`exit_id` | 約定した足 |
| `CLOSE` | `position_id`、`outcome`、`fill`、`pips`、`r`、`pnl_account`、`bars_held`、`nights_held`、`balance_after` | 決済した足 |
| `MARK_DAY` | `t`、`balance`、`open_positions`、`unrealized_account` | NY 17:00 をまたいだ最初の足（1 日 1 行） |
| `RUN_END` | `t`、`n_signals`、`n_trades`、`balance` | 再生の最後 |

`SKIPPED` の理由は `research.sim` と同じ語（`ENTRY_GAP`・`WEEK_EDGE`・`STOP_SIDE`・`STOP_LT_5`・`TARGET_LT_5`・`NO_DATA`）と `POSITION_OPEN`・サイズの拒否理由（総括 B24）。

```python
class LedgerError(ValueError): ...

class Ledger:
    def __init__(self, path: Path | None) -> None      # None = メモリだけ（dry-run）。ファイルがあれば読み込んで続きから（連鎖を検査）
    def append(self, type_: str, payload: Mapping) -> dict
    def records(self, type_: str | None = None) -> list[dict]
    def closed_trades(self) -> list[dict]              # CLOSE の payload（t の昇順）
    def open_positions(self) -> list[dict]             # OPEN のうち CLOSE がまだ無いもの
    def balance(self) -> float                         # RUN_START の残高 + Σ pnl_account

def verify_chain(path: Path) -> tuple[bool, int | None]     # (正しいか, 最初に壊れている seq)
```

### 4.4 `execution/risk_gate.py` — リスク関門（T `risk_gate.py:252-283, 379-435` の移植 + 修理）

T は 1 日の損失上限と連敗の関門を持っていたが、**入力を誰も渡していなかった**（総括 B2）。ここでは台帳から必ず計算して渡す。

```python
@dataclass(frozen=True)
class GateLimits:
    daily_loss_r: float = -2.0            # その取引日（NY 17:00 区切り）の合計 R がこれ以下 → 止める（総括 B2 の既定）
    weekly_loss_r: float = -5.0           # その取引週の合計 R がこれ以下 → 止める [C2決定] C2-21
    max_consecutive_losses: int = 3       # その取引日の中での連敗数がこれ以上 → その日は止める [C2決定] C2-22
    max_open_positions: int = 1
    max_spread_mult: float = 3.0          # 見積もりスプレッド > research.costs の時間帯の基準 × この倍率 → 止める（T の 0.05% は使わない）
    require_spread: bool = True

@dataclass(frozen=True)
class RiskState:
    t: int
    r_today: float
    r_week: float
    consecutive_losses_today: int
    open_positions: int
    spread_pips: float | None
    base_spread_pips: float
    s_event_block: bool | None            # 区分 S の窓の中か。カレンダーの範囲外は None
    data_ok: bool                         # トリガの足から次の足の始値までが P.ENTRY_MAX_DELAY_S 以内

@dataclass(frozen=True)
class BlockReason:
    code: str      # "DATA" | "EVENT_S" | "EVENT_UNKNOWN" | "SPREAD" | "SPREAD_MISSING" | "DAILY_LOSS" | "WEEKLY_LOSS" | "CONSECUTIVE_LOSSES" | "MAX_OPEN"
    message: str   # 日本語

@dataclass(frozen=True)
class GateResult:
    allow: bool
    first_block: str | None
    blocks: tuple[BlockReason, ...]       # 止めた理由の全部（最初の 1 つで打ち切らない）

def state_from_ledger(ledger: Ledger, t: int, *, spread_pips: float | None, base_spread_pips: float,
                      s_event_block: bool | None, data_ok: bool) -> RiskState
def evaluate(state: RiskState, limits: GateLimits = GateLimits()) -> GateResult
```

```
state_from_ledger:
    day0 = clock.trading_day_start(t)；week0 = clock.trading_week_start(t)
    r_today = Σ r（CLOSE の fill の時刻 >= day0）；r_week = Σ r（>= week0）
    consecutive_losses_today = 今日決済した取引を新しい順に見て、r < 0 が続いた数（r >= 0 で止まる）
    open_positions = len(ledger.open_positions())
evaluate（評価の順。全部を評価して blocks に入れる。first_block は最初の 1 つ）:
    data_ok でない → DATA
    s_event_block is True → EVENT_S；None → EVENT_UNKNOWN（**記録するだけで止めない**。カレンダーの範囲外で全部止まるのを避ける。allow の判定に入れない）
    spread_pips is None かつ require_spread → SPREAD_MISSING；spread_pips > base × max_spread_mult → SPREAD
    r_today <= daily_loss_r → DAILY_LOSS；r_week <= weekly_loss_r → WEEKLY_LOSS
    consecutive_losses_today >= max_consecutive_losses → CONSECUTIVE_LOSSES
    open_positions >= max_open_positions → MAX_OPEN
    allow = 止める理由（EVENT_UNKNOWN 以外）が 0 個
関門は「止める」ことしかできない。向きを変えない・取引を始めない。
```

### 4.5 `execution/fills.py`・`execution/sim_gateway.py`・`execution/notifier.py`

```python
# fills.py — 約定の監査記録（T broker.py:61-123 の移植。時刻は epoch 秒、スプレッドは pips）
@dataclass(frozen=True)
class ExecutionFill:
    symbol: str
    side: str                        # "LONG" | "SHORT"
    action: str                      # "OPEN" | "CLOSE"
    expected_price: float            # 頼んだ価格（OPEN: 足の始値、CLOSE: 損切り／利確の価格か足の値）
    actual_price: float              # 約定した価格（コスト込み）
    units: int
    bid: float | None
    ask: float | None
    spread_pips: float | None
    order_id: str                    # 模擬: f"SIM-{seq}"
    request_t: int
    response_t: int
    fill_t: int
    @property
    def slippage_pips(self) -> float          # 不利な方向が正。LONG の OPEN は (actual − expected)/pip、SHORT は逆。CLOSE はその逆
    @property
    def latency_s(self) -> int                # response_t − request_t（模擬は 0）
    def to_dict(self) -> dict

# sim_gateway.py — 模擬の発注口（T broker.py の PaperBroker に当たる。約定は研究のコスト前提を使う。ゼロコストの約定はしない）
class Gateway(Protocol):
    name: str
    def open(self, trig: Trigger, spec: ExitSpec, bars: BarArray) -> tuple[ExecutionFill, SimResult] | SimResult   # fill.units は 0。枚数は呼ぶ側が dataclasses.replace で入れる
    def poll(self, position: Mapping, bars: BarArray) -> tuple[ExecutionFill, SimResult] | None

class SimGateway:
    name = "sim"
    def __init__(self, cost: CostModel, cost_tag: str, pip: float, events: Sequence[Event] = ()) -> None
```

```
SimGateway.open(trig, spec, bars):       # bars = いま見えている土台の足（最後の足が「今」）
    res = research.sim.simulate(bars, trig, spec, cost, pip, events=events, cost_tag=cost_tag)
    res.outcome が NO_ENTRY / UNEVALUABLE → res をそのまま返す（約定しない）
    res.entry が None（ENTRY の足がまだ無い）→ res（NO_DATA）を返す
    それ以外 → ExecutionFill(action="OPEN", expected_price=ENTRY の足の始値, actual_price=res.entry, spread_pips=spread_pips(entry_t, cost, events),
               bid=始値, ask=始値 + スプレッド, …) と res
SimGateway.poll(position, bars):                # 足が 1 本増えるたびに呼ぶ
    res = research.sim.simulate(bars, 位置の trig, spec, …)      # 切り詰めた足で最初に CLOSED になった結果は全データの結果と同じ（§0A.2 で確認済み）
    res.outcome in research.sim.CLOSED → (ExecutionFill(action="CLOSE", actual_price=res.exit, …), res)
    それ以外（NO_DATA = まだ決済していない）→ None
ネットワークに触れない。乱数を使わない。
```

`simulate` に渡す足は速さのために `bars.slice(max(0, trig の足 − 2), len)` でよい（結果が同じことをテストで確かめる）。

```python
# notifier.py — 画面／ファイルに出すだけの通知（外部サービスなし）
class Notifier(Protocol):
    def emit(self, text: str) -> None
class ConsoleNotifier:   def __init__(self, stream: TextIO | None = None)       # None → sys.stdout
class FileNotifier:      def __init__(self, path: Path)                         # 追記。1 通知 1 行
class NullNotifier:      ...
def format_alert(event: str, payload: Mapping) -> str
    # event: "SIGNAL_TAKE" | "SIGNAL_BLOCKED" | "OPEN" | "CLOSE" | "DAY_LIMIT"
    # 例: "[模擬] 2025-01-15 14:00Z H1 LB1_TOUCH 買い方向のトリガ。関門: 通過。0.16 万通貨、損切り 20.0 pips（約 4,800 円）"
    # 「買え」「売れ」と断定する文を書かない。必ず先頭に [模擬]。
```

### 4.6 `execution/rules.py` — 再生する規則

```python
@dataclass(frozen=True)
class PaperRule:
    rule_id: str
    profile_id: str
    tf: str
    kinds: tuple[str, ...]
    source: str = "REAL"
    filt: tuple[str, str, object] | None = None      # (列, 演算, 値)。compute_factors_c2 の列かトリガの属性
    exit_id: str = "X_H20_20"
    note_ja: str = ""

BUILTIN_RULES: dict[str, PaperRule] = {
    "PR_LEGACY_VOTE_H1": PaperRule("PR_LEGACY_VOTE_H1", "P_H1", "H1", ("LEGACY_VOTE",), exit_id="X_HA20_30",
                                   note_ja="旧アプリの 4 指標の多数決。配管の確認用。成績の裏づけは無い"),
    "PR_LEVEL_RETEST_H1": PaperRule("PR_LEVEL_RETEST_H1", "P_H1", "H1", ("T1_BREAK_RETEST",), exit_id="X_H20_20",
                                    note_ja="水準のブレイク後のリテスト。配管の確認用。成績の裏づけは無い"),
    "PR_LINE_TOUCH_HTF_H1": PaperRule("PR_LINE_TOUCH_HTF_H1", "P_H1", "H1", ("LB1_TOUCH",), filt=("f_htf2_all", "==", 1),
                                      exit_id="X_HRR1", note_ja="斜め線のタッチで上位足がそろう時。配管の確認用。成績の裏づけは無い"),
}
def rule_from_candidate(state_dir: Path, slot: str) -> PaperRule      # research_state/c2/<profile>/discovery/candidates.json の候補（"candidate:P_H1:A"）
def load_rule(name: str, state_root: Path = Path("research_state/c2")) -> PaperRule
def rule_matches(rule: PaperRule, trig: Trigger, factors: Mapping) -> bool      # 代表（dup_of が None）だけ。filt の列が None なら False
def allowed_range(rule: PaperRule, profile: Profile, validated: bool) -> tuple[int, int]
```

```
allowed_range:   再生してよい期間（足の終値時刻）
    組み込みの規則、または検証の記録が無い候補: [profile.t_discovery_start, profile.t_validation_start)
    検証の記録（validation_log.jsonl にその候補の判定）がある候補: [t_discovery_start, t_lockbox_start または t_data_end]
    **LOCKBOX はどの規則でも再生できない。** 範囲の外を指定したら CLI は終了コード 2 で止まる（「この期間は検証・保留のために閉じています」）
```

3 つの組み込み規則は **この計画で先に決めた**（結果を見る前）。「説明用・裏づけなし」と CLI が毎回表示する。[C2決定] C2-23

### 4.7 `execution/mark_loop.py` — 再生の巡回と突き合わせ

```python
@dataclass(frozen=True)
class ReplayResult:
    ledger: Ledger
    n_signals: int
    n_taken: int
    n_blocked: int
    n_skipped: int
    summary: dict

def replay(rule: PaperRule, profile: Profile, *, m5_path: Path | None, h1_path: Path, t_from: int, t_to: int,
           account: AccountSpec, limits: GateLimits = GateLimits(), cost_tag: str = "x1",
           ledger: Ledger, notifier: Notifier = NullNotifier(), owner_dir: Path = Path("owner_inputs")) -> ReplayResult
def summarize(ledger: Ledger, pip: float) -> dict
def reconcile(ledger: Ledger, ctx: ResearchContext, profile: Profile, triggers: Mapping[str, Trigger]) -> dict
```

```
replay:
    allowed_range を検査（外なら LedgerError ではなく ValueError("…閉じています")）
    足を読み、**t_to より後の土台の足を捨てる**（base.slice(0, completed_upto(base, t_to))。上位足も同じ）→ store・ctx・prepare_books・find_triggers_c2
    対象のトリガ = rule_matches のもの（t_from <= t_close_k < t_to、t_close_k の昇順、同時刻は id の昇順）
    ledger.append("RUN_START", …)
    土台の足を j = 0.. と進める（「今」= 足 j の終値）:
      1. 開いている位置があれば gateway.poll(position, base.slice(0, j+1))。決済なら CLOSE を書く:
             pnl_account = res.pips × pip × units × quote_to_account；balance を更新；notifier.emit
      2. NY 17:00 をまたいだら MARK_DAY（未実現 = (足 j の終値 − entry) × 向き × units × quote_to_account）
      3. 足 j の終値時刻 == トリガの t_close_k のトリガについて:
             spread = research.costs.spread_pips(t, cost, events)；base_spread = 同じ時刻のイベントなしの値
             s_event = cal.covered("S", t − 86400, t + 86400) なら event_s_block(t, S の events)、範囲外は None
             state = state_from_ledger(…)；g = evaluate(state, limits)
             g.allow でない → SIGNAL(decision="BLOCKED") を書いて次へ
             plan の準備: 次の足 j+1 がまだ無ければ「保留」にして足 j+1 で続きを行う
      4. 保留のトリガ（前の足で通過したもの）: out = gateway.open(trig, spec, base.slice(0, j+1))
             約定しない結果 → SIGNAL(decision="SKIPPED", first_block=res.reason または res.outcome)
             約定 → plan = plan_trade_structural(side, res.entry, res.stop, res.target, account の残高を台帳の balance に置き換えたもの, pip)
                    plan.rejected → SIGNAL("SKIPPED", first_block=plan.rejected)
                    それ以外 → fill = dataclasses.replace(fill, units=plan.units)；SIGNAL("TAKE") を書き、**その後で** OPEN を書く（判断の記録が約定の記録より先）
    最後の足で開いたままの位置は閉じない（open のまま RUN_END）。

summarize(ledger, pip) → dict:
    n_trades、wins、win_rate、breakeven（research.stats.breakeven_win_rate(平均の勝ち R, 平均の負け R)）、exp_r、total_r、
    pnl_account、balance_start、balance_end、max_dd_r（research.stats.max_drawdown_r）、max_dd_account、longest_losing_streak、
    blocked（理由コード → 件数）、skipped（理由 → 件数）、r_per_unit_account（1R がいくらか = balance_start × risk_pct）、nights_held の合計、
    swap_modelled=False

reconcile(ledger, ctx, profile, triggers):     # 「模擬の 1 か月」を研究のシミュレータと突き合わせる
    台帳の各 CLOSE について、全データで research.sim.simulate(base, trig, spec, cost, pip, events, cost_tag) を呼び直し、
        entry・exit・pips・r・outcome が一致（差 <= 1e-9）するか
    台帳で TAKE にならなかった対象トリガについて、理由の内訳（BLOCKED の理由、POSITION_OPEN、サイズの拒否、シミュレータ側の NO_ENTRY）
    戻り値: {"n_closed":…, "n_match":…, "mismatches":[…], "not_taken": {理由: 件数},
             "research_total_r": 対象トリガ全部（代表・重なりなし・CLOSED）の Σr, "paper_total_r": 台帳の Σr}
    n_match == n_closed でなければ CLI は終了コード 3。
```

### 4.8 `execution/cli.py` と `pyproject.toml`

```bash
python -m fx_monitor.execution.cli replay --rule PR_LEGACY_VOTE_H1 --from 2025-01-06 --to 2025-02-03 \
       [--ledger PATH] [--no-dry-run] [--balance-jpy 1000000] [--risk-pct 0.5] [--usdjpy 150] [--cost-tag x1] [--notify console|file:PATH|none]
python -m fx_monitor.execution.cli verify --ledger PATH        # 連鎖の検査。壊れていれば終了コード 4
python -m fx_monitor.execution.cli rules                       # 規則の一覧
```

- `--mode` は `paper` だけ（他の値は argparse の choices に無い）。**既定は dry-run**: 台帳をメモリだけに持ち、ファイルを書かない。`--no-dry-run` と `--ledger` を両方付けた時だけファイルに書く（それでも模擬）。
- `--risk-pct` は % で渡す（0.5 = 0.5%）。1.0 を超えたら終了コード 2。`--usdjpy` は **仮定の換算レート**（既定 150。出力に「仮定」と書く）。
- 出力（日本語。`summarize` と `reconcile` から）。例の形:

```
[模擬の再生] 規則 PR_LEGACY_VOTE_H1（説明用・成績の裏づけは無い）／プロファイル P_H1／2025-01-06〜2025-02-03／コスト x1（仮定）
  これは模擬です。本物のお金の発注経路はこのソフトにありません。スワップは入っていません。結果は暫定です。
  トリガ 7 件 → 取引 5 件、関門で見送り 1 件（DAILY_LOSS 1）、約定せず 1 件（POSITION_OPEN 1）
  勝ち 2・負け 3：勝率 40.0%（損益分岐の勝率 41.2%）、1 回あたりの期待値 −0.03R、合計 −0.15R
  口座 1,000,000 円・1 回のリスク 0.5%（1R ≈ 5,000 円、USDJPY 150 円と仮定）→ 損益 −750 円、最大の落ち込み −2.0R（約 −10,000 円）、最長の連敗 2
  研究のシミュレータとの突き合わせ: 決済 5 件中 5 件が一致
```

  数字は実行時の値。勝率の横に必ず損益分岐の勝率・期待値・件数を置く。件数が 30 未満なら「件数が少なく、成績の判断には使えません」を付ける。
- 終了コード: 0 正常／2 引数・期間・規則の誤り／3 突き合わせの不一致／4 台帳の連鎖が壊れている。
- `pyproject.toml` の `[project.scripts]` に 1 行: `fx-monitor-paper-replay = "fx_monitor.execution.cli:main"`。

### 4.9 `.github/workflows/safety_lint.yml` の変更（これだけ。他の行は変えない）

1. 1 本目の手順の grep の行に除外を 1 つ足す（語の一覧は 1 文字も変えない）:
   `… order_book_api)" src/; then` → `… order_book_api)" src/ --exclude-dir=execution; then`
2. 同じジョブの最後に手順を 3 つ足す。**`grep -rn -E` という綴りを使わない**（`tests/test_safety_lint_c1.py` が「`grep -rn -E "…"` がちょうど 4 本」を確かめているため。`grep -rnE` と書く）:

```yaml
      - name: Isolation - nothing outside execution/ imports it
        run: |
          set -e
          if grep -rnE "^[[:space:]]*(from|import)[[:space:]]+fx_monitor\.execution|from[[:space:]]+fx_monitor[[:space:]]+import[[:space:]]+.*execution|from[[:space:]]+\.+execution|from[[:space:]]+\.+[[:space:]]+import[[:space:]]+.*execution" \
              src/ scripts/ --include=*.py --exclude-dir=execution; then
            echo "::error::execution/ is imported from outside the isolated subpackage"
            exit 1
          fi
          echo "OK: execution/ is isolated"

      - name: Isolation - only one execution directory
        run: |
          set -e
          found=$(find src -type d -name execution | sort | tr '\n' ' ')
          if [ "$found" != "src/fx_monitor/execution " ] && [ -n "$found" ]; then
            echo "::error::unexpected execution directory: $found"
            exit 1
          fi
          echo "OK: single execution directory"

      - name: Forbid real-money / network paths inside execution/
        run: |
          set -e
          if [ -d src/fx_monitor/execution ]; then
            if grep -rnE "environment[[:space:]]*=[[:space:]]*[\"']live[\"']|fxtrade|LIVE_TRADING|[\"']live[\"'][[:space:]]*:[[:space:]]*[\"']https?" src/fx_monitor/execution/; then
              echo "::error::live-environment string found in execution/"
              exit 1
            fi
            if grep -rnE "^[[:space:]]*(import|from)[[:space:]]+(requests|urllib|http|socket|httpx|aiohttp|websocket|smtplib)" src/fx_monitor/execution/; then
              echo "::error::network import found in execution/ (cycle 2 is offline-only)"
              exit 1
            fi
            if [ -f src/fx_monitor/execution/demo_gateway.py ] && ! grep -q "environment=\"practice\"" src/fx_monitor/execution/demo_gateway.py; then
              echo "::error::demo gateway must pin environment=\"practice\""
              exit 1
            fi
          fi
          echo "OK: no real-money / network path in execution/"
```

2 本目・3 本目・4 本目の手順は変えない。`tests/test_safety_lint_c1.py` は変えない（4 本のままなので通る）。

**既知の事実（直さない）**: 1 本目の grep は第 1 周の前から `src/fx_monitor/live/safety_guard.py`（禁止語の一覧そのもの）に当たる（DECISIONS C1-30）。
つまりこの手順は今も CI で失敗する。「最小の変更」の指示に従い、第 2 周では除外を足さない。実装者は `bash` で 1 本目を手元で実行し、当たるのが `safety_guard.py` だけであることを報告に貼る。
扱いは司令塔が決める（C2-24）。

### 4.10 `README.md`・`.env.example`・追補

`README.md`（総括 §4.3 の 6。該当の行だけ置き換える。他は変えない）:

- 8 行目 → `- **コスト** 研究と観測の本体は 0 円・API キー不要 (Claude Code subscription 内で完結)。`
- 見出し `## 安全方針(永久不変)` → `## 安全方針 (2026-12-22 に owner が一部変更)`
- 12 行目 → `- 研究 (\`market\`／\`structure\`／\`research\`) と観測 (\`live\`／\`corpus\`／\`tools\`) の層は観測専用のまま。**隔離した \`src/fx_monitor/execution/\` に、模擬取引（過去の足の再生）、リスク管理、台帳、画面／ファイルへの通知がある。既定は dry-run で、ネットワークに触れない。**`
- その次に 3 行足す:
  - `- **本物のお金の発注経路は存在しない。** 旧アプリにも無かった。足すことは禁止 (CI が検査)。`
  - `- **デモ口座のゲートウェイはまだ作っていない** (owner の口座とトークンが要る)。外部の通知サービス、有料の API も無い。`
  - `- 2026-12-22 の変更点: 「発注・ブローカー・通知のコードは永久禁止」を owner が取り下げ、旧アプリの模擬ブローカー・リスク管理・通知を隔離フォルダに移した。`
- 14 行目 → `- \`execution/\` の外へのブローカー / 取引執行 / 通知コードの混入は CI grep で検知 → 失敗。\`execution/\` の中は「外から import されない」「本番の環境名・通信の import が無い」を CI が検査`
- 末尾に節 `## 模擬取引の再生 (execution/)` を足す: §4.8 のコマンド 3 つ、出力の読み方（1R・円の例・損益分岐の勝率）、**できないこと**（本物の発注、デモ口座、実時間の動作、スワップ、証拠金の検査、EURUSD 以外）、
  「組み込みの 3 つの規則は配管の確認用で、勝てる根拠は無い」。事実だけを書く。

`.env.example`: 冒頭の `This is an OBSERVATION-ONLY system. …` の 3 行を次に置き換える:
`# Research and observation layers are observation-only. The isolated execution/ package runs`
`# offline paper replays only (default dry-run, no network, no API key). There is no real-money`
`# order path and no demo-account gateway in this version.`
環境変数は足さない（第 2 周の `execution/` は環境変数を読まない）。

追補（**既存の文は消さない**。各ファイルの末尾、または該当の文の直後に、下の 2 行を足すだけ）:
`> 追補 (2026-12-22, owner の方針変更): 「発注・ブローカー・通知のコードは永久禁止」は取り下げられた。隔離した src/fx_monitor/execution/ の中だけが例外で、`
`> 既定は dry-run・模擬・ネットワークなし。本物のお金の発注経路は無い。この層 (この文書の対象) の決まりは変わらない。詳細: docs/CYCLE2_PLAN.md §4、docs/DECISIONS.md C2-25。`
対象: `docs/DESIGN_v2.md`（§6.1 の直後）、`docs/DESIGN_v2_addendum.md`（末尾）、`docs/doctrine_v7.md`（末尾）、`src/fx_monitor/live/__init__.py`（docstring の末尾。コードは変えない）、
`.claude/commands/royal-road-check.md`（末尾）、`docs/CYCLE1_PLAN.md`（§0 の禁止事項の直後）。`docs/SPEC.md` は変えない。

### 4.11 テスト（段階 4）

| ファイル | テスト名 | 確認すること |
|---|---|---|
| `test_risk.py` | `test_position_size_matches_legacy_formula` | `position_size(10000, 1.1000, 1.0980, 0.01) == pytest.approx(50000.0)`（100 / 0.002）。`capital <= 0`・距離 0 は ValueError |
| | `test_jpy_account_eurusd` | 円口座 1,000,000、0.5%、entry 1.1000、stop 1.0980（20 pips）、USDJPY 150 → `units == 16000`、`risk_account == pytest.approx(4800.0)`（<= 5,000） |
| | `test_usd_account_eurusd` | USD 口座 10,000、0.5%、20 pips → `units == 25000`、`risk_account == pytest.approx(50.0)` |
| | `test_rounds_down_never_up` | 乱数 200 組: `risk_account <= balance × risk_pct + 1e-9` |
| | `test_rejects_risk_over_1pct` | `risk_pct=0.011` → `rejected == "RISK_PCT_GT_MAX"`、`units == 0` |
| | `test_rejects_over_max_units` | 残高 100,000,000 円・2 pips → `"UNITS_GT_MAX"`（切り詰めない） |
| | `test_rejects_below_step` | 残高 10,000 円・50 pips → `"UNITS_LT_STEP"` |
| | `test_stop_side` | LONG で stop > entry → `"STOP_SIDE"` |
| | `test_reward_to_risk` | entry 1.1000、stop 1.0980、target 1.1040 → 2.0 |
| `test_ledger.py` | `test_chain_and_verify` | 3 行書く → `verify_chain == (True, None)`。2 行目の payload を書き換える → `(False, 2)`（seq は 1 始まり） |
| | `test_append_only_reopen` | 閉じて開き直して追記 → seq が続き、連鎖が正しい |
| | `test_reopen_broken_raises` | 壊れたファイルを開く → `LedgerError` |
| | `test_balance_and_open_positions` | RUN_START 残高 1,000,000、OPEN 2 つ、CLOSE 1 つ（pnl −4,800）→ `balance() == 995200`、`len(open_positions()) == 1` |
| | `test_no_wallclock_in_records` | 同じ入力で 2 回作った台帳ファイルがバイト単位で同じ |
| | `test_memory_ledger_writes_nothing` | `Ledger(None)` → `tmp_path` にファイルができない |
| `test_risk_gate.py` | `test_daily_loss_from_ledger` | 今日の CLOSE が r = −1, −1 → `r_today == −2.0` → `DAILY_LOSS` で止まる。昨日（NY 17:00 より前）の −1, −1 と今日 0 件 → 止まらない |
| | `test_weekly_loss` | 今週の合計 −5.0 → `WEEKLY_LOSS`。先週の損失は数えない |
| | `test_consecutive_losses_today` | 今日 −1, −1, −1 → 3 → 止まる。−1, +1, −1, −1 → 2 → 止まらない |
| | `test_all_reasons_recorded` | DAILY_LOSS と CONSECUTIVE と MAX_OPEN が同時 → `len(blocks) == 3`、`first_block == "DAILY_LOSS"` |
| | `test_spread_limit_in_pips` | 基準 0.6 pips、スプレッド 2.0（> 1.8）→ `SPREAD`。1.8 → 通る。None で `require_spread` → `SPREAD_MISSING` |
| | `test_event_block_and_unknown` | `s_event_block=True` → 止まる。None → `EVENT_UNKNOWN` が blocks に入るが `allow is True` |
| | `test_gate_can_only_hold` | `GateResult` に向き・価格のフィールドが無い（`dataclasses.fields` の名前が `allow, first_block, blocks` だけ） |
| `test_fills.py` | `test_slippage_sign` | LONG の OPEN: expected 1.10000、actual 1.10008 → `slippage_pips == pytest.approx(0.8)`。SHORT の OPEN: expected 1.10000、actual 1.09998 → 0.2 |
| | `test_to_dict_round_trip` | `to_dict()` のキーに `slippage_pips`・`latency_s`・`spread_pips` がある。JSON にできる |
| `test_sim_gateway.py` | `test_open_uses_research_costs` | 昼の足・LONG・コスト x1: `fill.actual_price − fill.expected_price == pytest.approx(0.8 × pip)`（スプレッド 0.6 + 滑り 0.2）。コスト zero なら 0 |
| | `test_no_entry_passthrough` | 週の端のトリガ → `SimResult`（`NO_ENTRY`／`WEEK_EDGE`）だけが返り、約定しない |
| | `test_poll_closes_same_as_full_sim` | 実データ H1 の 200 個のトリガ: 足を 1 本ずつ増やして `poll` した結果の (outcome, exit, pips, r) == 全データの `simulate` |
| | `test_slice_window_same_result` | `bars.slice(trig の足 − 2, …)` で呼んでも同じ結果 |
| | `test_stop_first_when_both` | 損切りと利確が同じ足 → `STOP` |
| `test_mark_loop.py` | `test_replay_reconciles` | `small_h1` 相当の CSV（境界を前に寄せたプロファイル）で `PR_LEVEL_RETEST_H1` を再生 → `reconcile` の `n_match == n_closed` かつ `n_closed >= 1` |
| | `test_one_position_at_a_time` | どの時点でも開いている位置 <= 1。重なったトリガは `SIGNAL` の `SKIPPED`／`BLOCKED`（`MAX_OPEN`）として残る |
| | `test_signal_written_before_open` | 各 OPEN の直前の行が同じ `trigger_id` の `SIGNAL`（`TAKE`） |
| | `test_daily_limit_blocks_following_signals` | `GateLimits(daily_loss_r=-1.0)` で再生 → 負けの後、同じ取引日のトリガが `DAILY_LOSS` で止まる行が 1 つ以上（無ければ手で作った足で確認） |
| | `test_replay_deterministic` | 2 回再生した台帳ファイルがバイト単位で同じ |
| | `test_replay_never_reads_after_t_to` | `t_to` より後の足を全部 +1.0 した CSV でも台帳が同じ |
| | `test_balance_feeds_sizing` | 負けの後の取引の `plan.units` が、減った残高から計算されている（`units × dist × q2a <= balance_after × risk_pct`） |
| `test_notifier.py` | `test_console_and_file` | `ConsoleNotifier(io.StringIO())` に 1 行出る。`FileNotifier` は追記で 2 行 |
| | `test_format_has_mogi_and_no_imperative` | `format_alert` の全 event の文が `[模擬]` で始まり、「買え」「売れ」「今すぐ」を含まない |
| `test_cli.py` | `test_default_is_dry_run` | `replay`（`--no-dry-run` なし、`--ledger` あり）→ ファイルができない。出力に「模擬」「本物のお金の発注経路はこのソフトにありません」「暫定」「損益分岐」「円」 |
| | `test_no_dry_run_writes_ledger` | `--no-dry-run --ledger p` → `verify` が終了コード 0 |
| | `test_lockbox_range_refused` | `--from 2026-08-01 --to 2026-09-01`（P_H1 の LOCKBOX）→ 終了コード 2、台帳なし |
| | `test_validation_range_refused_for_builtin` | `--from 2026-02-01 --to 2026-03-01` + 組み込み規則 → 終了コード 2 |
| | `test_risk_pct_over_1_refused` | `--risk-pct 1.5` → 終了コード 2 |
| | `test_mode_live_not_a_choice` | `--mode live` → argparse の終了コード 2 |
| | `test_verify_detects_tamper` | 台帳を 1 文字書き換え → `verify` が終了コード 4 |
| `test_isolation.py` | `test_nothing_outside_imports_execution` | `src/`（`execution/` 以外）と `scripts/` の全 `.py` を `ast` で読み、`fx_monitor.execution` の import（相対 import を含む）が 0 |
| | `test_single_execution_dir` | `src` の下で名前が `execution` のフォルダは `src/fx_monitor/execution` だけ |
| | `test_no_network_or_live_strings` | `execution/` の全 `.py`: §4.9 の 2 つの正規表現に当たらない。`import subprocess` も無い |
| | `test_no_forbidden_module_names` | `execution/` と `tests/execution/` のファイル名（小文字）に `live/safety_guard.FORBIDDEN_SUBSTRINGS` の語が無い |
| | `test_guard_passes_with_execution_loaded` | subprocess: `python -c "import fx_monitor.execution.cli, fx_monitor.live; fx_monitor.live.assert_safe_environment()"` が終了コード 0 |
| | `test_research_never_loads_execution` | subprocess: `fx_monitor.tools.research2_build`・`research2_report`・`research_build` を import した後、`sys.modules` に `fx_monitor.execution` で始まる名前が無い |
| | `test_workflow_patterns_unchanged` | ワークフローの `grep -rn -E "…"` は 4 本で、4 つのパターン文字列をつないだ sha256 が、`git show 786f3e0:.github/workflows/safety_lint.yml` から取った値（テストに定数で書く）と同じ。1 本目の行に `--exclude-dir=execution` がちょうど 1 回 |
| | `test_workflow_has_three_new_steps` | ワークフローに `Isolation - nothing outside execution/ imports it`・`Isolation - only one execution directory`・`Forbid real-money / network paths inside execution/` の 3 つの手順名がある |
| | `test_safety_guard_untouched` | `git diff 786f3e0 -- src/fx_monitor/live/safety_guard.py tests/test_safety_lint_c1.py` が空 |

### 4.12 完了条件（§0.5 に加えて）

```bash
python3 -m pytest -p no:warnings tests/execution tests/test_safety_lint_c1.py tests/live 2>&1 | tail -1
python3 -m fx_monitor.execution.cli rules
python3 -m fx_monitor.execution.cli replay --rule PR_LEGACY_VOTE_H1 --from 2025-01-06 --to 2025-04-07          # dry-run。出力を報告に貼る
python3 -m fx_monitor.execution.cli replay --rule PR_LEVEL_RETEST_H1 --from 2025-01-06 --to 2025-02-03 --no-dry-run --ledger /tmp/c2_paper.jsonl \
  && python3 -m fx_monitor.execution.cli verify --ledger /tmp/c2_paper.jsonl
# ワークフローの新しい 3 手順と 1 本目を手元で実行（run: の中身を bash にそのまま貼る）。1 本目は safety_guard.py だけに当たること、他の 3 つは OK と出ること
git diff 786f3e0 --stat -- .github/workflows/safety_lint.yml | tail -1      # 1 file changed
```

### 4.13 やってはいけないこと

- 本物のお金の経路、デモ口座のゲートウェイ（`demo_gateway.py`）、外部への通知、通信の import を作らない。環境変数を読まない。
- `research`・`tools`・`live` など外側から `execution` を import しない。`execution` の入口を `tools/` に置かない。
- 関門の入力を「あとで渡す」ままにしない（台帳から計算して必ず渡す）。上限枚数を超えた計算結果を切り詰めて通さない。
- 再生で LOCKBOX・（未検証の規則の）VALIDATION を読まない。
- 模擬の成績を「勝てる」と読める言い方で出さない。組み込み規則は説明用。
- lint の語の一覧・2〜4 本目の手順・`safety_guard.py`・`tests/test_safety_lint_c1.py` を変えない。

---

## 5. 段階 5 — 旧アプリとの突き合わせ（`scripts/crosscheck_legacy.py`）

### 5.1 作るファイル

- `scripts/crosscheck_legacy.py`（`src/` の外。`fx_monitor.execution` を import しない）
- `tests/scripts/__init__.py`（空）、`tests/scripts/test_crosscheck_legacy.py`、`tests/scripts/test_crosscheck_worker.py`
- 生成物: `docs/research/crosscheck_legacy.md`（実行結果。コミットする）

### 5.2 仕組み

旧アプリ（T）は pandas と、import 時に `anthropic` を要求する。この repo の `fx_monitor.live` の見張りとも同じプロセスに載せたくない。そこで **2 つのプロセス**に分ける。

```
親（python scripts/crosscheck_legacy.py [--legacy-root /home/user/youiti0925/test] [--h1 data/ohlc/yf_eurusd_h1_730d_20261222.csv]
                                        [--max-bars N] [--out docs/research/crosscheck_legacy.md]）:
    1. legacy_root/src/fx/backtest_engine.py が無い → 「旧アプリのクローンが見つかりません（<path>）。突き合わせを飛ばします。」と表示して **終了コード 0**。ファイルは書かない
    2. 足を読み、**DISCOVERY の終わりまでで切る**（P_H1.t_validation_start より前。11,544 本。VALIDATION・LOCKBOX は読まない）。--max-bars があれば先頭 N 本
    3. 切った足を一時フォルダの CSV に書き、子を起動: [sys.executable, __file__, "--worker", csv, legacy_root, out_json]
       （ここだけ subprocess を使う。scripts/ は lint の対象外）
    4. こちら側: legacy_vote.vote_series(c) と、子が返した取引ごとに research.sim.simulate を呼ぶ（下）
    5. 突き合わせの表を Markdown に書く

子（--worker。fx_monitor を import しない）:
    sys.modules["anthropic"] = types.ModuleType("anthropic")      # 偽物。通信はしない
    sys.path.insert(0, legacy_root + "/src")
    import pandas as pd；from fx.backtest_engine import run_engine_backtest
    df = CSV（列 t_utc, open, high, low, close）を UTC の DatetimeIndex に。volume 列が無ければ 0 を足す
    res = run_engine_backtest(df[["open","high","low","close","volume"]], "EURUSD=X", interval="1h", warmup=50,
                              stop_atr_mult=2.0, tp_atr_mult=3.0, max_holding_bars=48, events=(), llm_signal_fn=None,
                              use_higher_tf=False, capture_traces=True)
    out_json に書く: 足ごとの {ts, technical_only_action, final_action}（res.decision_traces の trace.decision から）、
                    取引ごとの {side, entry, exit, entry_ts, exit_ts, bars_held, exit_reason}（res.trades）、res.run_metadata の約定の前提
    import に失敗したら {"error": "<例外の文>"} を書いて終了コード 0（親は「旧アプリを読み込めません: …」と表示して飛ばす）
```

計画者の確認（2026-12-23）: 偽の `anthropic` を入れれば import でき、600 本で 8.9 秒（約 15 ms/本）、取引 3 件、`decision_traces` 550 件。11,544 本で約 3 分の見込み。

### 5.3 比べるもの

**(A) シグナル**（足ごと）: T の `technical_only_action`（BUY / SELL / HOLD）と、この repo の `vote_series().action`（+1 / −1 / 0）。足 50 以降。
一致の数・不一致の数・不一致の最初の 20 件（時刻、T の値、こちらの値）。期待は完全一致（式が同じ）。不一致があれば理由を調べて書く（直すのは `legacy_vote.py` の移植の誤りの時だけ。T は変えない）。
`final_action` が `technical_only_action` と違う足の数（T の関門・型・上位足の確認が止めた数）も数える。

**(B) 取引**（T の取引ごと）: T の ENTRY の足（`entry_ts`）で、こちらに仮のトリガを作る
（`Trigger(kind="LEGACY_VOTE", tf="H1", k=その足, side=…, stop=c ∓ 2.0 × ATR, atr_pips=この repo の ATR, timeout_t=t_close + 48×3600, …)`）。
`simulate(h1, trig, exit_by_id_c2("P_H1","X_HA20_30"), ZERO_COST, pip, cost_tag="zero")` と比べ、1 件ずつ分類する:

| 分類 | 条件 |
|---|---|
| `SAME` | 決済の理由が同じ（stop↔STOP、take_profit↔TARGET、max_holding↔TIMEOUT）で、損益（pips）の差が 2.0 pips 以内 |
| `ENTRY_PRICE` | 理由は同じだが損益の差が 2.0 pips 超（T は **シグナルの足の終値**で約定、こちらは **次の足の始値**） |
| `EXIT_REASON` | 決済の理由が違う |
| `NO_ENTRY_HERE` | こちらは約定しない（週の端・窓）。T は約定する |
| `WEEKEND_HERE` | こちらは金曜の強制決済（`WEEKEND`）。T は週末をまたいで持つ |

2.0 pips は「ENTRY の足 1 本の値動きの目安より小さい差」として先に決めた値（[C2決定] C2-26）。結果を見て変えない。

**報告に必ず書く「違いの一覧」**（突き合わせの結果に関係なく、全部）:

1. 約定: T はシグナルの足の終値、こちらは次の足の始値（T `backtest_engine.py:201-215` の `fill_model: close_price`）。
2. コスト: T は 0（スプレッド・滑りなし、と T 自身が申告）。こちらはこの突き合わせでは 0 に合わせ、研究では仮定のコストを入れる。
3. ATR: T は `ewm(alpha=1/14, adjust=False, min_periods=14)`（T `risk.py:22-25`）、こちらは窓（週末）の足を除いた Wilder の ATR。損切り・利確の幅が少し違う。
4. 損切りと利確が同じ足: どちらも損切りを優先（T `backtest_engine.py:786-795`）。同じ。
5. 窓: T は窓を飛び越えても損切りの価格で決済、こちらは足の始値（不利な方）で決済。
6. 期限: T は 48 本目の終値、こちらは `TIMEOUT`（48 本）。週末: こちらは金曜に強制決済・週の端では入らない。T は持ち越す。
7. T は同時に 1 つしか持たない。こちらは全部の行を残し、重なりに印を付ける。
8. T の最終判断には、型・上位足・リスク関門・（偽の）LLM の助言の鎖が入る。こちらの `LEGACY_VOTE` は 4 指標の多数決だけ。
9. T のシグナルは「状態」（BUY が続く足は全部 BUY）、こちらのトリガは「立ち上がり」（変わった足だけ）。
10. 期間: 発見期間まで。T の数字は T の資金・複利の計算を含むので、損益率ではなく pips で比べる。

### 5.4 テスト

| ファイル | テスト名 | 確認すること |
|---|---|---|
| `test_crosscheck_legacy.py` | `test_skips_gracefully_without_clone` | `--legacy-root /nonexistent` → 終了コード 0、出力に「旧アプリのクローンが見つかりません」、`--out` のファイルができない |
| | `test_classify` | 分類の関数に手で作った組を渡す: (stop, STOP, 差 0.5) → `SAME`、(stop, STOP, 差 3.0) → `ENTRY_PRICE`、(take_profit, STOP) → `EXIT_REASON`、こちら `NO_ENTRY` → `NO_ENTRY_HERE`、こちら `WEEKEND` → `WEEKEND_HERE` |
| | `test_never_reads_validation_or_lockbox` | 足を切る関数: 返った足の最後の終値時刻 < `P_H1.t_validation_start` |
| | `test_script_does_not_import_execution` | スクリプトの本文に `fx_monitor.execution` が無い |
| `test_crosscheck_worker.py` | `test_end_to_end_small` | クローンがあれば（無ければ `pytest.skip`）`--max-bars 800` で実行 → 終了コード 0、Markdown に「違いの一覧」の 10 項目と (A)(B) の表。シグナルの一致率を出力から読み、**値そのものは assert しない**（一致率が 100% でなければ報告に書く） |
| | `test_worker_no_fx_monitor` | 子の関数の本文（`--worker` の分岐）に `fx_monitor` の import が無い（`ast` で確認） |

### 5.5 完了条件

```bash
python3 -m pytest -p no:warnings tests/scripts 2>&1 | tail -1
python3 scripts/crosscheck_legacy.py --out docs/research/crosscheck_legacy.md      # 約 3〜5 分。出力の末尾を報告に貼る
git -C /home/user/youiti0925/test status --short | wc -l                           # 0（旧アプリの中に何も書いていない）
git add scripts/crosscheck_legacy.py tests/scripts docs/research/crosscheck_legacy.md
```

### 5.6 やってはいけないこと

- 旧アプリのフォルダに書かない（`__pycache__` も作らない: 子は `sys.dont_write_bytecode = True` を最初に置く）。
- 一致させるために、こちらのシミュレータ（`research/sim.py`）や T の引数を変えない。違いは「違い」として書く。
- VALIDATION・LOCKBOX の足で突き合わせない。
- 突き合わせの結果を「旧アプリは勝てる／勝てない」の根拠にしない（コスト 0・終値約定の数字）。

---

## 6. できないと判断したもの・縮めたもの（第 2 周）

| 事柄 | 扱い |
|---|---|
| 区分 A・B のイベント | 申告できる完全な表が無い。区分 S だけを測る。A・B に依存する因子は作らない（C2-10、C2-11） |
| スワップ（金利） | モデルに入れない。1 泊 0.5 pips の悲観側の感度を 1 つ出すだけ（C2-09） |
| W1 の ATR・SMA75、D1 の EMA200 | 本数が足りない。W1 は SMA20 を使い、ATR は 2025-07 まで None（C2-18） |
| P_M5 の「新しい発見」 | 発見期間は第 1 周で見た 8 週間。再利用と明記し、新しい確認は検証期間だけ（§0B.2） |
| P_H1 の LOCKBOX の純粋さ | 同じ暦の期間の 5 分足を第 1 周で見ている。申告して、P_M5 の結果を P_H1 の候補選びに使わない（§0B.2） |
| `LEGACY_VOTE` の検定 | 発見期間で約 54 件。「参考」の欄だけ。候補にしない（§0A.3） |
| 斜めのネックライン、平行移動の相棒の線（設計 §8.4.4）、包絡線（§8.4.3）、owner 線の 120・240 本の窓（§8.4.1 G1b） | 第 2 周では作らない。ネックラインは水平（控えめな側）（C2-15、C2-27） |
| 三尊の検出器の移植元 | T には無い（名前の文字列だけ）。この計画が規則を決めた（C2-15） |
| デモ口座のゲートウェイ、外部の通知、ケリーの枚数、証拠金の検査、EURUSD 以外の換算 | 作らない（指示・C2-20） |
| CI の 1 本目の lint が `safety_guard.py` に当たって失敗する件 | 第 1 周の前からの状態。最小変更の指示に従い直さない。司令塔の判断待ち（C2-24） |
| T の仮説 R1〜R5・R7・R9〜R11（総括 A32） | 他市場のデータ・似た形の検索が要る。第 3 周以降。R6・R8 だけ探索として表示（§3.4） |
