# 手順 DO(K44 の残り):指標を止めて、数える表を作り直した

実験。観測専用 / READY通知不可 / 売買未使用。勝ち負けは計算していない。コード `code/step_do_k44.py`、表 `tables/step_do_k44.csv.gz`。

## 結果
- 線 300 行(種 44。落ちた行も含む 2,693 行から)、三角の今の形 106 行、三角の確かめ後 93 行+確かめ無し 13 行、主/重ね 2,799 行:違う行 0。指標の関数が呼ばれて止まった回数 0。
- 比べた列:向き・入る時刻・入る値段・損切り・利確(線はほかに e2_status と「表に入る/落ちる」)。確かめ後は「確かめ」で始まる列の全部。主/重ね は数える組(行の値は表の値)。
- 数える 89 行は、見つけた三角 446 行のうち「確かになって 2 倍以上」(`step_cx2_tri_confirmed` の 確かめ_2倍以上=○)。上の 93 行は前の数え方の 106 行のうち確かになった物で、別の集まり。重なりは 58 行、残り 31 行は下の「続き」で試した。

## 止め方
- 渡すのは 4 本値と ATR だけの入れ物(`step_be_k44.stripped`)。1 分足は値段の列を直接読む。
- 名前が指標の関数(一覧は下の出力)、pandas の ewm、rolling の mean・std・var を「呼んだら例外」に差し替えた。sys.modules に入らないモジュールも、持っている側からたどって差し替えた。
- わざと呼ぶと 3 つ(ewm、rolling mean、gen.py の macd_rsi)とも例外になった(`merge` の出力の最後)。

## 呼ばれた関数(113、24 ファイル。「名前:行」)
この中の行に rsi・macd・bollinger・平均線・移動平均・sma・ema・ewm・rolling の平均/ばらつき・market_state・ma_side・k45・indicator の語は 0 件。
- research_pdca/upper_fix/code/upper.py — pivots_k:208
- research_pdca/v4/code/v4.py — m:153
- research_pdca/v6/code/v6h.py — local:22, f:24, line_of_side:32, f:35, <lambda>:60, classify:63, <lambda>:69, pattern_at:88, f:89
- research_pdca/v7_items/code/items.py — side_of:38, given_line:59, now64:451, _after_break:682, <lambda>:686
- research_pdca/v7_reading/code/read.py — __init__:27, m:30, n_at:34, prep:41, pivots:60, f:62, side:66, prev5:174, state_of:400, slant_entry:437, slants:448, add_pattern_lines:465, <genexpr>:470, <lambda>:475, overlap:478, pattern_first:487, shared:496, <genexpr>:498, pattern_pairs:501, pattern:513, touches:518
- research_pdca/v7_reading/code/test_read.py — load:20
- research_pdca/v7_scenes/code/build.py — read_csv:90
- research_pdca/v7_scenes/code/items45.py — row_line:64, <genexpr>:74
- research_pdca/v7_scenes/code/scenes.py — pivot_i:47, load:187
- research_pdca/v7_scenes/code/step_av_table.py — start_of:37, broken_mask:42
- research_pdca/v7_scenes/code/step_ba3_table.py — line_fn:26, <lambda>:30, <lambda>:31, swing_stop:34, beyond_after:50, pivots_alive:60, _tables:125
- research_pdca/v7_scenes/code/step_ba_table.py — source:31, crossings:71, load:168
- research_pdca/v7_scenes/code/step_be_k44.py — stripped:45
- research_pdca/v7_scenes/code/step_bj_e2.py — frame:18, piv_hi:23, piv_lo:27, touch_start:31, e2_find:36, push_stop:95, <genexpr>:100, one:111, <lambda>:117, <lambda>:118
- research_pdca/v7_scenes/code/step_bj_table.py — rows_of:20, arrays:26, scene:31, <lambda>:34, m1_pivot:39, signs:62, <genexpr>:65, <lambda>:66, <genexpr>:67, <genexpr>:87, price_cols:99
- research_pdca/v7_scenes/code/step_bl_table.py — <lambda>:19, arrays:22, targets:27, <lambda>:30, <genexpr>:33, trade:40, <lambda>:43
- research_pdca/v7_scenes/code/step_bn_events.py — exit_time:140, holding:152, <genexpr>:163, <lambda>:164
- research_pdca/v7_scenes/code/step_cv_build.py — <lambda>:24, rd:27, stop_at:48
- research_pdca/v7_scenes/code/step_cx2_tri_confirmed.py — apex_index:27, find:32, <lambda>:35, confirmed:45, price:59
- research_pdca/v7_scenes/code/step_cy_build.py — walls:22, <lambda>:24, nearest:34, <genexpr>:36, <lambda>:36
- research_pdca/v7_scenes/code/step_db_tri.py — line:26, <genexpr>:29, order:36
- research_pdca/v7_scenes/code/step_do_k44.py — same:75, line_rows:81, tri_now:86, <genexpr>:114, <genexpr>:130, <genexpr>:134
- research_pdca/v7_stops/code/stops.py — dw_swings:75, <genexpr>:79
- scripts/picture_gate.py — check:8

## 差し替えた指標の関数(どれも上の呼ばれた関数に無い)
- research_pdca/missing_items/code/items.py:439 indicators
- research_pdca/missing_items/code/items.py:450 market_state
- research_pdca/missing_items/code/items.py:465 ma_side
- research_pdca/missing_items/code/items.py:473 macd_votes
- research_pdca/missing_items/code/items.py:479 k45
- research_pdca/sheet20/code/gen.py:124 macd_rsi
- research_pdca/sheet20/code/gen.py:400 macd_words
- research_pdca/sheet20/code/gen.py:412 ma_side
- research_pdca/v7_checks/code/checks.py:223 k45
- research_pdca/v7_checks/code/checks.py:236 indicator_item
- research_pdca/v7_checks/code/checks.py:462 indicator_hits
- src/fx_monitor/research/c2/profiles.py:100 compute_indicators
- src/fx_monitor/research/context.py:100 compute_indicators
- src/fx_monitor/structure/indicators_series.py:100 compute_indicators
- src/fx_monitor/structure/indicators_series.py:36 sma
- src/fx_monitor/structure/indicators_series.py:45 ema
- src/fx_monitor/structure/indicators_series.py:61 rsi_wilder

## 続き(`code/step_do_k44b.py`、`tables/step_do_k44b.csv.gz`。止め方は同じ。止まった回数 0)
- 三角 446 行の「確かめ」で始まる列を全部作り直した:違う行 0。数える 89 行は 89 行とも入っていて違う行 0(前の 93 に入っていた 58、今回初めて 31)。
- 三角を見つける所(`step_bl_scan.scan`、M15・M5)を指標を止めて 2 か月回した:2022-09 は 34 個、2023-05 は 14 個。表のその月の行と数が同じで、表に無い 0、見つからない 0、見つけた時刻・何本前・名前・上下の線の始点の値段が違う物 0。
- 線の残り 2,393 行を全部作り直した(前の 300 と合わせて 2,693 行全部):違う行 0。

## 回していない所(未確認)
- 三角を見つける所は、上の 2 か月の外の月は回していない(コードに指標の語は字で探して無い)。
- 上流の表(場面の一覧、step_ba3 の t7・s6、step_bn_events の抜けた時刻と線の名前)は作り直していない。
- 別の人の書き方での点検はしていない。最初の実行は「1 分以内」を超えた物がある(最長およそ 100 秒。3 本は時間切れになり、小さく分けて回し直した)。続きの実行は各 1 分以内。
