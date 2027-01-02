# 旧アプリ（test_rr）が描くチャートと判定

旧アプリのコードは一切変更せず、こちらの1分足bidから作った1時間足・15分足を入力しただけです。画像は旧アプリ自身が出力したSVGと、それをそのままPNG化したものです（自作の描画はありません）。

## 実行条件

- 入口: `run_engine_backtest(decision_profile=royal_road_decision_v2_integrated, integrated_balanced)` → `render_visual_audit_mobile_single_file`
- 時刻: 2022-03から7か月おきの月の第1火曜 13:00 UTC（直前に確定した足は12:00-13:00）。結果では選んでいません。EURUSD / USDJPY / GBPUSD 各8件。
- 足: 1時間足560本（約1か月強）と同じ期間の15分足。560本を超えると旧アプリの描画では最新の足が右端からはみ出し、600本を超えると斜め線の位置もずれるためです。
- 参考に、旧アプリのバックテスト既定の180日分で判定だけも出しました（各項の「180日版」）。
- 上位足は旧アプリが内部で1時間足を日足にまとめて判定します（560本だと日足は三十数本）。

## 動かなかった・入力がなかった部分

- 経済指標カレンダー、マクロデータ、ニュース、手描きの線は与えていません（該当パネルは警告か空欄）。
- 統合判定のうちフィボ・サポレジ評価・移動平均・RSI・BB・MACD・ダイバージェンスの各軸は「利用できません」になります。`backtest_engine` が `audit_panels` を統合判定に渡さないためで、旧アプリのままの挙動です。
- LLM（anthropic）は呼んでいません。importに必要なためパッケージだけ一時フォルダに入れました。
- 詳しいHTMLパネル（文章の一覧）は `research_pdca/trendfirst/oldapp/out/*.html` にあります。

## 画像を見るときの注意（旧アプリ側の描画の癖）

- 縦軸の数字は左端が欠け、長いラベルは重なります。波形のみの図は右端と下の帯が切れることがあります。
- 構造ライン STL は左端の短い線になりがちです（短い区間内の番号を、図全体の番号として描いているように見えます）。
- 図のどこにも上位足トレンドの表示はありません。

## 一覧（判定は旧アプリの出力そのまま）

| # | 通貨 | 日時(UTC) | 上位足(日足) | 波形候補（方向） | エントリー状態 | 判断 | 180日版の判断 |
|---|---|---|---|---|---|---|---|
| 1 | EURUSD | 2022-03-01 13:00 | DOWNTREND | ダブルトップ候補（SELL） | READY | SELL | SELL（上位足 DOWNTREND） |
| 2 | EURUSD | 2022-10-04 13:00 | RANGE | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 3 | EURUSD | 2023-05-02 13:00 | UPTREND | 下降三角形候補（SELL） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 4 | EURUSD | 2023-12-05 13:00 | UPTREND | 下降フラッグ候補（SELL） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 5 | EURUSD | 2024-07-02 13:00 | DOWNTREND | 上昇ウェッジ候補（SELL） | HOLD | HOLD | HOLD（上位足 DOWNTREND） |
| 6 | EURUSD | 2025-02-04 13:00 | RANGE | 下降ウェッジ候補（BUY） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 7 | EURUSD | 2025-09-02 13:00 | VOLATILE | 上昇ウェッジ候補（SELL） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 8 | EURUSD | 2026-04-07 13:00 | DOWNTREND | ダブルボトム候補（BUY） | WAIT_BREAKOUT | HOLD | HOLD（上位足 DOWNTREND） |
| 9 | USDJPY | 2022-03-01 13:00 | RANGE | 下降フラッグ候補（SELL） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 10 | USDJPY | 2022-10-04 13:00 | RANGE | 上昇三角形候補（BUY） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 11 | USDJPY | 2023-05-02 13:00 | UPTREND | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 12 | USDJPY | 2023-12-05 13:00 | RANGE | 対称三角形候補（NEUTRAL） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 13 | USDJPY | 2024-07-02 13:00 | RANGE | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 14 | USDJPY | 2025-02-04 13:00 | RANGE | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 15 | USDJPY | 2025-09-02 13:00 | UPTREND | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 16 | USDJPY | 2026-04-07 13:00 | UPTREND | 上昇三角形候補（BUY） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 17 | GBPUSD | 2022-03-01 13:00 | DOWNTREND | 上昇三角形候補（BUY） | HOLD | HOLD | HOLD（上位足 DOWNTREND） |
| 18 | GBPUSD | 2022-10-04 13:00 | RANGE | 上昇フラッグ候補（BUY） | HOLD | HOLD | HOLD（上位足 DOWNTREND） |
| 19 | GBPUSD | 2023-05-02 13:00 | UPTREND | 下降フラッグ候補（SELL） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 20 | GBPUSD | 2023-12-05 13:00 | RANGE | 上昇三角形候補（BUY） | HOLD | HOLD | HOLD（上位足 UPTREND） |
| 21 | GBPUSD | 2024-07-02 13:00 | DOWNTREND | 逆三尊候補（BUY） | HOLD | HOLD | HOLD（上位足 DOWNTREND） |
| 22 | GBPUSD | 2025-02-04 13:00 | RANGE | 下降フラッグ候補（SELL） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 23 | GBPUSD | 2025-09-02 13:00 | RANGE | ダブルトップ候補（SELL） | HOLD | HOLD | HOLD（上位足 VOLATILE） |
| 24 | GBPUSD | 2026-04-07 13:00 | DOWNTREND | ダブルボトム候補（BUY） | WAIT_BREAKOUT | HOLD | HOLD（上位足 DOWNTREND） |

## 1. EURUSD 2022-03-01 13:00 UTC

![main](EURUSD_20220301_1300_main.png)

波形のみ: [EURUSD_20220301_1300_wave.png](EURUSD_20220301_1300_wave.png) / SVG: [EURUSD_20220301_1300_main.svg](EURUSD_20220301_1300_main.svg), [EURUSD_20220301_1300_wave.svg](EURUSD_20220301_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: ダブルトップ候補 `double_top` 区間=micro 状態=neckline_broken 方向=SELL
- 波形由来の線: WP1 1.12465, WP2 1.12330, WNL1 1.11905, WSL1 1.12392, WTP1 1.11345
- 構造ライン: SNL1(entry_trigger) 1.11905, SIL1(stop_candidate) 1.12392, STP1(target_candidate) 1.11345, STL1(top_structure_line) 斜め ／ 水平サポレジ帯 3本 ／ 数値斜め線 3本
- エントリープラン: READY 方向=SELL 入=1.11601 損切=1.12392 利確=1.11345 RR=2.3
  - 理由: トリガーライン WNL_derived 突破 + リターンムーブ確認 + 確定足 (small_bear) + RR=2.30。SELL エントリー条件を満たしています。
  - 待つもの: 条件は揃っています。実取引前に最終確認 (レンジ拘束 / 経済指標 / セッション) を済ませてください。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 PASS
- 判断: **SELL**（SELL_INTEGRATED、side_bias=SELL）
- 止めた理由: なし
- 旧アプリの説明文: SELL integrated decision (mode=integrated_balanced). PASS axes: wave_pattern, wave_lines. cautions: dow_structure_warn, invalidation_rr_warn, macro_warn, daily_roadmap_warn, symbol_macro_briefing_warn.
- 180日版: 判断 SELL、波形 ダブルトップ候補（SELL）、上位足 DOWNTREND

## 2. EURUSD 2022-10-04 13:00 UTC

![main](EURUSD_20221004_1300_main.png)

波形のみ: [EURUSD_20221004_1300_wave.png](EURUSD_20221004_1300_wave.png) / SVG: [EURUSD_20221004_1300_main.svg](EURUSD_20221004_1300_main.svg), [EURUSD_20221004_1300_wave.svg](EURUSD_20221004_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 0.98183。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=medium 状態=neckline_broken 方向=BUY
- 波形由来の線: WBR 0.99346
- 構造ライン: SNL1(entry_trigger) 0.99346 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 VOLATILE

## 3. EURUSD 2023-05-02 13:00 UTC

![main](EURUSD_20230502_1300_main.png)

波形のみ: [EURUSD_20230502_1300_wave.png](EURUSD_20230502_1300_wave.png) / SVG: [EURUSD_20230502_1300_main.svg](EURUSD_20230502_1300_main.svg), [EURUSD_20230502_1300_wave.svg](EURUSD_20230502_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.09768。
- 波形: 下降三角形候補 `descending_triangle` 区間=micro 状態=neckline_broken 方向=SELL
- 波形由来の線: WUP 1.10356, WLOW 1.09643, WBR 1.09480, WSL1 1.10000, WTP1 1.08767
- 構造ライン: SIL1(stop_candidate) 1.10000, STP1(target_candidate) 1.08767, SNL1(entry_trigger) 1.09480 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降三角形候補（SELL）、上位足 UPTREND

## 4. EURUSD 2023-12-05 13:00 UTC

![main](EURUSD_20231205_1300_main.png)

波形のみ: [EURUSD_20231205_1300_wave.png](EURUSD_20231205_1300_wave.png) / SVG: [EURUSD_20231205_1300_main.svg](EURUSD_20231205_1300_main.svg), [EURUSD_20231205_1300_wave.svg](EURUSD_20231205_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: 下降フラッグ候補 `bearish_flag` 区間=short 状態=forming 方向=SELL
- 波形由来の線: WBR 1.08040
- 構造ライン: SNL1(entry_trigger) 1.08040 ／ 水平サポレジ帯 0本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降フラッグ候補（SELL）、上位足 UPTREND

## 5. EURUSD 2024-07-02 13:00 UTC

![main](EURUSD_20240702_1300_main.png)

波形のみ: [EURUSD_20240702_1300_wave.png](EURUSD_20240702_1300_wave.png) / SVG: [EURUSD_20240702_1300_main.svg](EURUSD_20240702_1300_main.svg), [EURUSD_20240702_1300_wave.svg](EURUSD_20240702_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 1.07764。
- 波形: 上昇ウェッジ候補 `rising_wedge` 区間=short 状態=forming 方向=SELL
- 波形由来の線: WUP 1.07264, WLOW 1.06660, WBR 1.07099, WSL1 1.06962, WTP1 1.06495
- 構造ライン: SIL1(stop_candidate) 1.06962, STP1(target_candidate) 1.06495, SNL1(entry_trigger) 1.07099, STL1(downtrend_resistance) 斜め ／ 水平サポレジ帯 3本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇ウェッジ候補（SELL）、上位足 DOWNTREND

## 6. EURUSD 2025-02-04 13:00 UTC

![main](EURUSD_20250204_1300_main.png)

波形のみ: [EURUSD_20250204_1300_wave.png](EURUSD_20250204_1300_wave.png) / SVG: [EURUSD_20250204_1300_main.svg](EURUSD_20250204_1300_main.svg), [EURUSD_20250204_1300_wave.svg](EURUSD_20250204_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.03494。
- 波形: 下降ウェッジ候補 `falling_wedge` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WUP 1.03512, WLOW 1.02716, WBR 1.03201, WSL1 1.03114, WTP1 1.03997
- 構造ライン: SIL1(stop_candidate) 1.03114, STP1(target_candidate) 1.03997, SNL1(entry_trigger) 1.03201, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 2本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降ウェッジ候補（BUY）、上位足 VOLATILE

## 7. EURUSD 2025-09-02 13:00 UTC

![main](EURUSD_20250902_1300_main.png)

波形のみ: [EURUSD_20250902_1300_wave.png](EURUSD_20250902_1300_wave.png) / SVG: [EURUSD_20250902_1300_main.svg](EURUSD_20250902_1300_main.svg), [EURUSD_20250902_1300_wave.svg](EURUSD_20250902_1300_wave.svg)

- 上位足トレンド: VOLATILE ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: 上昇ウェッジ候補 `rising_wedge` 区間=medium 状態=forming 方向=SELL
- 波形由来の線: WUP 1.17364, WLOW 1.15740, WBR 1.16127, WSL1 1.16552, WTP1 1.14503
- 構造ライン: SIL1(stop_candidate) 1.16552, STP1(target_candidate) 1.14503, SNL1(entry_trigger) 1.16127 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇ウェッジ候補（SELL）、上位足 VOLATILE

## 8. EURUSD 2026-04-07 13:00 UTC

![main](EURUSD_20260407_1300_main.png)

波形のみ: [EURUSD_20260407_1300_wave.png](EURUSD_20260407_1300_wave.png) / SVG: [EURUSD_20260407_1300_main.svg](EURUSD_20260407_1300_main.svg), [EURUSD_20260407_1300_wave.svg](EURUSD_20260407_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 1.15756。
- 波形: ダブルボトム候補 `double_bottom` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WB1 1.15340, WB2 1.15240, WNL1 1.15478, WSL1 1.15202, WTP1 1.15716
- 構造ライン: SNL1(entry_trigger) 1.15478, SIL1(stop_candidate) 1.15202, STP1(target_candidate) 1.15716, STL1(bottom_structure_line) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: WAIT_BREAKOUT 方向=BUY 入=- 損切=1.15202 利確=1.15716 RR=1.72
  - 理由: 波形 (double_bottom) を認識中ですが、トリガーライン WNL_derived (1.15478) は未突破です。
  - 待つもの: トリガーライン WNL_derived (1.15478) の上抜けと確定足を待ちます。
- ブレイク品質ゲート: 全体 BLOCK ／ 上位足一致 BLOCK
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: rr_below_2.0, wnl_not_broken, p0_plan_wait_breakout, p0_breakout_quality_block
- 旧アプリの説明文: HOLD: rr_below_2.0, wnl_not_broken, p0_plan_wait_breakout, p0_breakout_quality_block. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 ダブルボトム候補（BUY）、上位足 DOWNTREND

## 9. USDJPY 2022-03-01 13:00 UTC

![main](USDJPY_20220301_1300_main.png)

波形のみ: [USDJPY_20220301_1300_wave.png](USDJPY_20220301_1300_wave.png) / SVG: [USDJPY_20220301_1300_main.svg](USDJPY_20220301_1300_main.svg), [USDJPY_20220301_1300_wave.svg](USDJPY_20220301_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 115.78。
- 波形: 下降フラッグ候補 `bearish_flag` 区間=micro 状態=neckline_broken 方向=SELL
- 波形由来の線: WBR 114.710
- 構造ライン: SNL1(entry_trigger) 114.710, STL1(downtrend_resistance) 斜め ／ 水平サポレジ帯 2本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降フラッグ候補（SELL）、上位足 UPTREND

## 10. USDJPY 2022-10-04 13:00 UTC

![main](USDJPY_20221004_1300_main.png)

波形のみ: [USDJPY_20221004_1300_wave.png](USDJPY_20221004_1300_wave.png) / SVG: [USDJPY_20221004_1300_main.svg](USDJPY_20221004_1300_main.svg), [USDJPY_20221004_1300_wave.svg](USDJPY_20221004_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 144.792。
- 波形: 上昇三角形候補 `ascending_triangle` 区間=micro 状態=neckline_broken 方向=BUY
- 波形由来の線: WUP 144.936, WLOW 144.155, WBR 144.936, WSL1 144.546, WTP1 145.717
- 構造ライン: SIL1(stop_candidate) 144.546, STP1(target_candidate) 145.717, SNL1(entry_trigger) 144.936, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 0本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇三角形候補（BUY）、上位足 VOLATILE

## 11. USDJPY 2023-05-02 13:00 UTC

![main](USDJPY_20230502_1300_main.png)

波形のみ: [USDJPY_20230502_1300_wave.png](USDJPY_20230502_1300_wave.png) / SVG: [USDJPY_20230502_1300_main.svg](USDJPY_20230502_1300_main.svg), [USDJPY_20230502_1300_wave.svg](USDJPY_20230502_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 133.884。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=short 状態=forming 方向=BUY
- 波形由来の線: WBR 137.244
- 構造ライン: SNL1(entry_trigger) 137.244 ／ 水平サポレジ帯 0本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 UPTREND

## 12. USDJPY 2023-12-05 13:00 UTC

![main](USDJPY_20231205_1300_main.png)

波形のみ: [USDJPY_20231205_1300_wave.png](USDJPY_20231205_1300_wave.png) / SVG: [USDJPY_20231205_1300_main.svg](USDJPY_20231205_1300_main.svg), [USDJPY_20231205_1300_wave.svg](USDJPY_20231205_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: 対称三角形候補 `symmetric_triangle` 区間=micro 状態=forming 方向=NEUTRAL
- 波形由来の線: WUP 147.451, WLOW 146.458, WSL1 146.954
- 構造ライン: SIL1(stop_candidate) 146.954 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, p0_no_trigger_line, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, p0_no_trigger_line, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 対称三角形候補（NEUTRAL）、上位足 VOLATILE

## 13. USDJPY 2024-07-02 13:00 UTC

![main](USDJPY_20240702_1300_main.png)

波形のみ: [USDJPY_20240702_1300_wave.png](USDJPY_20240702_1300_wave.png) / SVG: [USDJPY_20240702_1300_main.svg](USDJPY_20240702_1300_main.svg), [USDJPY_20240702_1300_wave.svg](USDJPY_20240702_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 161.121。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WBR 161.690
- 構造ライン: SNL1(entry_trigger) 161.690, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 UPTREND

## 14. USDJPY 2025-02-04 13:00 UTC

![main](USDJPY_20250204_1300_main.png)

波形のみ: [USDJPY_20250204_1300_wave.png](USDJPY_20250204_1300_wave.png) / SVG: [USDJPY_20250204_1300_main.svg](USDJPY_20250204_1300_main.svg), [USDJPY_20250204_1300_wave.svg](USDJPY_20250204_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 155.01。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WBR 155.064
- 構造ライン: SNL1(entry_trigger) 155.064, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 VOLATILE

## 15. USDJPY 2025-09-02 13:00 UTC

![main](USDJPY_20250902_1300_main.png)

波形のみ: [USDJPY_20250902_1300_wave.png](USDJPY_20250902_1300_wave.png) / SVG: [USDJPY_20250902_1300_main.svg](USDJPY_20250902_1300_main.svg), [USDJPY_20250902_1300_wave.svg](USDJPY_20250902_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 147.204。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WBR 148.372
- 構造ライン: SNL1(entry_trigger) 148.372, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 UPTREND

## 16. USDJPY 2026-04-07 13:00 UTC

![main](USDJPY_20260407_1300_main.png)

波形のみ: [USDJPY_20260407_1300_wave.png](USDJPY_20260407_1300_wave.png) / SVG: [USDJPY_20260407_1300_main.svg](USDJPY_20260407_1300_main.svg), [USDJPY_20260407_1300_wave.svg](USDJPY_20260407_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: 上昇三角形候補 `ascending_triangle` 区間=short 状態=forming 方向=BUY
- 波形由来の線: WUP 159.728, WLOW 159.477, WBR 159.875, WSL1 159.603, WTP1 160.126
- 構造ライン: SIL1(stop_candidate) 159.603, STP1(target_candidate) 160.126, SNL1(entry_trigger) 159.875 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=NEUTRAL）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇三角形候補（BUY）、上位足 UPTREND

## 17. GBPUSD 2022-03-01 13:00 UTC

![main](GBPUSD_20220301_1300_main.png)

波形のみ: [GBPUSD_20220301_1300_wave.png](GBPUSD_20220301_1300_wave.png) / SVG: [GBPUSD_20220301_1300_main.svg](GBPUSD_20220301_1300_main.svg), [GBPUSD_20220301_1300_wave.svg](GBPUSD_20220301_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.3425。
- 波形: 上昇三角形候補 `ascending_triangle` 区間=short 状態=forming 方向=BUY
- 波形由来の線: WUP 1.34388, WLOW 1.32727, WBR 1.33865, WSL1 1.33557, WTP1 1.35526
- 構造ライン: SIL1(stop_candidate) 1.33557, STP1(target_candidate) 1.35526, SNL1(entry_trigger) 1.33865 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇三角形候補（BUY）、上位足 DOWNTREND

## 18. GBPUSD 2022-10-04 13:00 UTC

![main](GBPUSD_20221004_1300_main.png)

波形のみ: [GBPUSD_20221004_1300_wave.png](GBPUSD_20221004_1300_wave.png) / SVG: [GBPUSD_20221004_1300_main.svg](GBPUSD_20221004_1300_main.svg), [GBPUSD_20221004_1300_wave.svg](GBPUSD_20221004_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.11942。
- 波形: 上昇フラッグ候補 `bullish_flag` 区間=medium 状態=forming 方向=BUY
- 波形由来の線: WBR 1.12984
- 構造ライン: SNL1(entry_trigger) 1.12984, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 3本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇フラッグ候補（BUY）、上位足 DOWNTREND

## 19. GBPUSD 2023-05-02 13:00 UTC

![main](GBPUSD_20230502_1300_main.png)

波形のみ: [GBPUSD_20230502_1300_wave.png](GBPUSD_20230502_1300_wave.png) / SVG: [GBPUSD_20230502_1300_main.svg](GBPUSD_20230502_1300_main.svg), [GBPUSD_20230502_1300_wave.svg](GBPUSD_20230502_1300_wave.svg)

- 上位足トレンド: UPTREND ／ 1時間足ダウ: ダウ構造 = MIXED。トレンドが明確ではありません。
- 波形: 下降フラッグ候補 `bearish_flag` 区間=micro 状態=forming 方向=SELL
- 波形由来の線: WBR 1.24845
- 構造ライン: SNL1(entry_trigger) 1.24845 ／ 水平サポレジ帯 0本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降フラッグ候補（SELL）、上位足 UPTREND

## 20. GBPUSD 2023-12-05 13:00 UTC

![main](GBPUSD_20231205_1300_main.png)

波形のみ: [GBPUSD_20231205_1300_wave.png](GBPUSD_20231205_1300_wave.png) / SVG: [GBPUSD_20231205_1300_main.svg](GBPUSD_20231205_1300_main.svg), [GBPUSD_20231205_1300_wave.svg](GBPUSD_20231205_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 1.27245。
- 波形: 上昇三角形候補 `ascending_triangle` 区間=micro 状態=neckline_broken 方向=BUY
- 波形由来の線: WUP 1.26445, WLOW 1.26036, WBR 1.26455, WSL1 1.26240, WTP1 1.26864
- 構造ライン: SIL1(stop_candidate) 1.26240, STP1(target_candidate) 1.26864, SNL1(entry_trigger) 1.26455 ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 上昇三角形候補（BUY）、上位足 UPTREND

## 21. GBPUSD 2024-07-02 13:00 UTC

![main](GBPUSD_20240702_1300_main.png)

波形のみ: [GBPUSD_20240702_1300_wave.png](GBPUSD_20240702_1300_wave.png) / SVG: [GBPUSD_20240702_1300_main.svg](GBPUSD_20240702_1300_main.svg), [GBPUSD_20240702_1300_wave.svg](GBPUSD_20240702_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 1.27097。
- 波形: 逆三尊候補 `inverse_head_and_shoulders` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WLS 1.26332, WH 1.26530, WRS 1.26154, WNL1 1.26530, WSL1 1.26119, WTP1 1.26530
- 構造ライン: SNL1(entry_trigger) 1.26530, SIL1(stop_candidate) 1.26119, STP1(target_candidate) 1.26530 ／ 水平サポレジ帯 2本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: dow_counter_trend, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 逆三尊候補（BUY）、上位足 DOWNTREND

## 22. GBPUSD 2025-02-04 13:00 UTC

![main](GBPUSD_20250204_1300_main.png)

波形のみ: [GBPUSD_20250204_1300_wave.png](GBPUSD_20250204_1300_wave.png) / SVG: [GBPUSD_20250204_1300_main.svg](GBPUSD_20250204_1300_main.svg), [GBPUSD_20250204_1300_wave.svg](GBPUSD_20250204_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.24367。
- 波形: 下降フラッグ候補 `bearish_flag` 区間=micro 状態=forming 方向=SELL
- 波形由来の線: WBR 1.23958
- 構造ライン: SNL1(entry_trigger) 1.23958, STL1(uptrend_support) 斜め ／ 水平サポレジ帯 2本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=NEUTRAL 入=- 損切=- 利確=- RR=-
  - 理由: エントリープランの根拠が不足しています。
  - 待つもの: 波形の認識を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, p0_no_pattern_recognized, missing_pattern_levels, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 下降フラッグ候補（SELL）、上位足 VOLATILE

## 23. GBPUSD 2025-09-02 13:00 UTC

![main](GBPUSD_20250902_1300_main.png)

波形のみ: [GBPUSD_20250902_1300_wave.png](GBPUSD_20250902_1300_wave.png) / SVG: [GBPUSD_20250902_1300_main.svg](GBPUSD_20250902_1300_main.svg), [GBPUSD_20250902_1300_wave.svg](GBPUSD_20250902_1300_wave.svg)

- 上位足トレンド: RANGE ／ 1時間足ダウ: ダウ構造 = UP。反転確認価格 1.35334。
- 波形: ダブルトップ候補 `double_top` 区間=short 状態=neckline_broken 方向=SELL
- 波形由来の線: WP1 1.35307, WP2 1.35497, WNL1 1.34464, WSL1 1.35574, WTP1 1.33431
- 構造ライン: SNL1(entry_trigger) 1.34464, SIL1(stop_candidate) 1.35574, STP1(target_candidate) 1.33431, STL1(top_structure_line) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: HOLD 方向=SELL 入=- 損切=1.35574 利確=1.33431 RR=1.28
  - 理由: リターンムーブと確定足は確認できましたが、RR=1.28 が必要値 2.0 未満。HOLD。
  - 待つもの: より深い押し戻し / 戻り (RR が改善する局面) を待ちます。
- ブレイク品質ゲート: 全体 WARN ／ 上位足一致 WARN
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=SELL）
- 止めた理由: wave_lines_blocked, invalidation_rr_blocked, dow_counter_trend, rr_below_2.0, p0_plan_hold
- 旧アプリの説明文: HOLD: wave_lines_blocked, invalidation_rr_blocked, dow_counter_trend, rr_below_2.0, p0_plan_hold. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 ダブルトップ候補（SELL）、上位足 VOLATILE

## 24. GBPUSD 2026-04-07 13:00 UTC

![main](GBPUSD_20260407_1300_main.png)

波形のみ: [GBPUSD_20260407_1300_wave.png](GBPUSD_20260407_1300_wave.png) / SVG: [GBPUSD_20260407_1300_main.svg](GBPUSD_20260407_1300_main.svg), [GBPUSD_20260407_1300_wave.svg](GBPUSD_20260407_1300_wave.svg)

- 上位足トレンド: DOWNTREND ／ 1時間足ダウ: ダウ構造 = DOWN。反転確認価格 1.32852。
- 波形: ダブルボトム候補 `double_bottom` 区間=micro 状態=forming 方向=BUY
- 波形由来の線: WB1 1.32176, WB2 1.32114, WNL1 1.32421, WSL1 1.32059, WTP1 1.32728
- 構造ライン: SNL1(entry_trigger) 1.32421, SIL1(stop_candidate) 1.32059, STP1(target_candidate) 1.32728, STL1(bottom_structure_line) 斜め ／ 水平サポレジ帯 1本 ／ 数値斜め線 3本
- エントリープラン: WAIT_BREAKOUT 方向=BUY 入=- 損切=1.32059 利確=1.32728 RR=1.63
  - 理由: 波形 (double_bottom) を認識中ですが、トリガーライン WNL_derived (1.32686) は未突破です。
  - 待つもの: トリガーライン WNL_derived (1.32686) の上抜けと確定足を待ちます。
- ブレイク品質ゲート: 全体 BLOCK ／ 上位足一致 BLOCK
- 判断: **HOLD**（HOLD_BLOCKED、side_bias=BUY）
- 止めた理由: dow_counter_trend, rr_below_2.0, wnl_not_broken, p0_plan_wait_breakout, p0_breakout_quality_block
- 旧アプリの説明文: HOLD: dow_counter_trend, rr_below_2.0, wnl_not_broken, p0_plan_wait_breakout, p0_breakout_quality_block. mode=integrated_balanced.
各 evidence axis を確認して、不足条件が満たされるまで待機。
- 180日版: 判断 HOLD、波形 ダブルボトム候補（BUY）、上位足 DOWNTREND
