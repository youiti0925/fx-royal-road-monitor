# SOURCES line_shape
Read: CORE.csv rows below (exact text); materials/owner_decisions.md (Q2,Q4-Q7, M164, M255-M258, M293-M296); docs/doctrine_v7.md lines 200-230 and 305-400; masterclass_technical/READING.md slides 5,7,8,12-20 (AI transcription of the owner's slides); docs/LESSONS.md; line_turn study files.
Not read: the slide files themselves, masterclass_roadmap/READING.md (only grepped), reference images, owner_messages.txt in full.

## K09 (must; owner)
requirement: The flow is higher -> middle -> lower timeframe: the lower-timeframe pattern is searched only where the higher timeframe has reached its own pullback zone or support/resistance; a lower-timeframe signal alone is not a reason.
quote: 5. MTFは上位足に逆らうかどうかを見るだけでなく、上位足→中位足→下位足の流れになっているか / 上位足のサポート/レジスタンス / 上位足のフィボゾーン到達 → 下位足にズームしてダブルトップ等のネック割れを発火点に使う
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 29,173; docs/doctrine_v7.md line 209 (LEDGER L0906 L0918); LEDGER L0111 L0116 L0367

## K10 (threshold; doctrine)
requirement: If a major daily/weekly support, resistance or round number lies directly ahead within ATR x3, do not enter (hidden wall).
quote: D1/W1 の主要ライン(レジサポ・キリ番)が直上/直下 ATR×3 以内なら強制 HOLD
source: docs/doctrine_v7.md line 31; LEDGER L0115 L0125; SILENT S3 (which ATR is not stated); CONFLICT C26 (two doctrine examples treat a round number just ahead differently)

## K22 (must; owner)
requirement: Slanted lines must actually be drawn and used: support, resistance, horizontal lines, trendlines and necklines are all part of the line analysis, not horizontal levels only.
quote: 4. ライン分析を行う / トレンドライン / ネックライン / 斜めの線引ければどこがレンジでどこがサポートかもわかるのに / **水平線と同等以上に重要**
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 48,52,53; research_pdca/materials/owner_messages_compaction_summaries.txt line 124; docs/doctrine_v7.md line 280 (LEDGER L0908); LEDGER L0167 (second-hand owner quote) L0178

## K28 (threshold; doctrine)
requirement: A line or neckline counts as broken only by a candle body close beyond it of about ATR x0.3 or more, with the next candle continuing in the same direction.
quote: ネックラインを実体クローズで抜けたか + ビルドアップ前提があるか + 次足の方向継続(フェイク除外)。実体抜けの幅は ATR×0.3 以上を目安。
source: docs/doctrine_v7.md line 316; LEDGER L0369 (C22: old app used any single close)

## K29 (must; owner)
requirement: The triple confluence is tested exactly as written in the material: the three axes are (A) Fibonacci 50-61.8% zone, (B) lower-timeframe reversal pattern, (C) support/resistance flip line; generic substitutes are not allowed under that name.
quote: 資料どおりにトリプル根拠を試して / トリプル根拠(フィボゾーン × 反転パターン × レジサポ転換)が揃う『特異点』だけを狙う。
source: research_pdca/materials/owner_messages.txt line 692; docs/doctrine_v7.md line 10; owner_messages M156; LEDGER L0002 L0226 L0227

## K30 (threshold; doctrine)
requirement: Axis count decides: 1 axis or fewer = stay out, 2 axes = candidate with smaller size, 3 axes = main entry; results are reported separately per axis count.
quote: `1軸以下`: 見送り / `2軸`: ダブル根拠 = 候補(ロット控えめ) / `3軸`: トリプル根拠 = スナイパーエントリー(本命ロット)
source: docs/doctrine_v7.md line 108,109,110; LEDGER L0227 (merged doctrine-075) L0230

## K33 (must; doctrine)
requirement: Axis B: a lower-timeframe reversal pattern (double top/bottom, triple top/bottom, head-and-shoulders, inverse head-and-shoulders) counts only when it is completed by a body close through its neckline; a pattern candidate without the neckline break is not an axis and not an entry.
quote: ネックライン抜け / 下位足の反転パターン(ダブルトップ/ボトム、トリプル、三尊、逆三尊) / 実体クローズでブレイクされて初めて成立とみなす。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 71; docs/doctrine_v7.md line 104,392 (LEDGER L0909); LEDGER L0249 L0335 L0250; CONFLICT C24 (flag and triangle are called reversal in one place and continuation in another; the axis itself names only these four shapes); old app agrees: test_rr docs/DESIGN.md §9.3 line 854 「三山候補だけでは SELL せず、ネックライン割れ後のみ」 (LEDGER L0336)

## K34 (threshold; doctrine)
requirement: Double top/bottom: the two peaks (bottoms) are at almost the same level, within about 0.5 ATR, with a clear opposite swing between them.
quote: 2山の高値差はATRの0.5倍以内が目安。 / 2山の安値差はATRの0.5倍以内が目安。
source: docs/doctrine_v7.md line 364,368; LEDGER L0251 L0252 (C8: old app used 0.6)

## K35 (show_owner; doctrine)
requirement: The material gives no numbers for head-and-shoulders (head height, shoulder symmetry) and allows the neckline to be horizontal or gently sloped without saying how sloped: the owner sees recognised examples and decides.
quote: 中央の高値(ヘッド)が左右の高値(ショルダー)より高い、3山の反転候補形。ネックラインは2つの押し安値を結ぶ。 / 反転形(ダブルトップ等)の押し安値・戻り高値を結ぶ水平または緩斜の線。
source: docs/doctrine_v7.md line 376,392; LEDGER CONFLICT C8 C9, L0254 L0335

## K36 (must; doctrine)
requirement: Axis C: a support/resistance flip line is a past support or resistance that was broken and now works in the opposite role at the same price area (held twice, broken strongly, then the old ceiling acts as floor).
quote: レジサポ転換 / レジサポ転換ライン(過去のS/Rが現在も機能する位置) / 3ステップ: ①天井に2度抑えられる ②天井を力強く突破 ③かつての天井が床に変わる。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 56; docs/doctrine_v7.md line 105,460 (LEDGER L0908); LEDGER L0329 L0330

## K37 (show_owner; doctrine)
requirement: How wide the "same price band" is for the three axes to count as overlapping is not stated: the owner must decide; no width may be invented silently.
quote: との3軸が同一価格帯で重なるか確認。
source: docs/doctrine_v7.md line 332; LEDGER SILENT S4

## K38 (must; owner)
requirement: The study states which of the owner setups it recognises and which it does not: double top/bottom, head-and-shoulders and inverse, rising/falling flag, ascending/descending/symmetrical triangle, wedge, break-and-return, second-wave entry; patterns are judged knowing the current trend.
quote: 5. セットアップを探す / 三尊 / 上昇フラッグ / ウェッジ / 第2波エントリー / 形を暗記でなく『今のトレンドがどちらか』を前提にパターン評価。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 60,63,65,70,73; docs/doctrine_v7.md line 284 (LEDGER L0909); LEDGER L0250 L0859 (C24)

## K40 (must; owner)
requirement: Entry needs a lower-timeframe reversal candle that appears inside the higher-timeframe reason zone; reaching the zone alone is not an entry.
quote: 6. 下位足でエントリー確認を行う / 上位足の根拠ゾーンで下位足の反転が出ているか / ライン付近でのローソク足反応
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 58,75,85 (LEDGER L0908 L0910); LEDGER L0235 L0239

## K41 (must; owner)
requirement: The confirmation candles recognised are stated with their definitions: pin bar, engulfing, inside bar (harami), large bullish/bearish candle, upper/lower wick.
quote: ピンバー / 包み足 / はらみ足 / 大陽線 / 前足を完全に飲み込む実体の足。 / 片側のヒゲが実体より明確に長い足。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 76,77,78,79; docs/doctrine_v7.md line 448,452 (LEDGER L0910); LEDGER L0377 L0378 L0379; SILENT S16 (how much longer a pin-bar wick must be is not stated)

## K42 (threshold; doctrine)
requirement: The confirmation candle is a body of ATR x1.0 or more in the break direction (ATR x2 or more is a power move); a long wick against the direction does not count as confirmation.
quote: ブレイク方向への中型実体足(ATR×1.0以上)が出現したか。包み足/ピンバー/パワームーブが出れば優先度上昇。逆方向の長ヒゲは確認足とは扱わない。 / 実体が長い、ATR×2 以上の中型〜大型実体足。
source: docs/doctrine_v7.md line 324,444; LEDGER L0374 L0376 (C11: old app accepted any up-close bar)

## K43 (threshold; doctrine)
requirement: Retest (second wave): after the break, price returns to the neckline and bounces, depth ATR x0.3 to 1.0, one or two returns; the study states for every entry whether it is a "breakout" or a "retest" entry.
quote: ブレイク後の戻り / ブレイク後、ネックラインまで戻って反発したか(レジサポ転換成立)。深さ ATR×0.3〜1.0、戻り回数は1〜2回が理想。 / entry_strategy を 'breakout' / 'retest' のどちらかで明示。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 72; docs/doctrine_v7.md line 320,340 (LEDGER L0909); LEDGER L0373 L0375 (C11)

## K51 (show_owner; owner)
requirement: The material holds three different lists of what must line up (the triple: 3 axes; the doctrine 5 axes; the 8 items of the owner 10-step text, which does not mention Fibonacci or the triple at all) and does not say how they combine into the final decision: the owner must decide.
quote: トリプル根拠と組み合わせて最終判断。 / が同じ方向に揃っているか確認する。
source: docs/doctrine_v7.md line 336; research_pdca/materials/drive/owner_10steps_テキスト.txt line 117 (LEDGER L0913); LEDGER CONFLICT C28, SILENT S24, L0227 L0350

## K53 (must; owner)
requirement: The stop sits where the reason for the trade breaks, according to the entry method: beyond the last pullback low/rally high (Dow), beyond the right shoulder (head-and-shoulders), at least ATR x0.5 beyond the trendline, beyond the body break of the horizontal line, beyond a body break of 78.6% (Fibonacci).
quote: 根拠崩壊ライン / 構造ベースstop / 損切りは『自分の想定した相場の根拠が完全に崩れる位置』に置く。 / "entry_method": "三尊/逆三尊ベース", "stop_placement": "右肩の山(または谷)の少し外側" / "stop_placement": "ラインの明確な外側 (ATR×0.5以上の距離)" / "stop_placement": "78.6% を実体で抜けた外側 (それ以上戻すとトレンド失効)"
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 123,126; docs/doctrine_v7.md line 213,217,218,220 (LEDGER L0914); LEDGER L0420 L0421 L0422 (C5)

## K54 (forbid; owner)
requirement: A stop that is only an ATR multiple or a fixed distance, and tuning the stop width as the main lever, are not the method.
quote: 7. ATR stop比較だけで勝てるシステムになると誤解していないか / 「このままstop幅だけ詰めるのは危険ではないか？」
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 175,246 (LEDGER L0918 L0920); 10-step text "特に確認すること" item 7 and closing questions (C5)

## K55 (show_owner; doctrine)
requirement: How far "slightly outside" is for the Dow, shoulder and horizontal-line stops is not stated: the owner must decide.
quote: "stop_placement": "直近押し安値(または戻り高値)の少し外側"
source: docs/doctrine_v7.md line 216; LEDGER SILENT S7

## K56 (threshold; owner)
requirement: Reward is at least 2 times the risk (RR 1:2 or better), computed from the entry, stop and target fixed before entry; below 2.0 there is no trade.
quote: RR 1:2以上 / 小さく負けて大きく勝つ / **rr_minimum:** 2.0 / **2.0未満なら final_status を HOLD に強制降格**
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 128,132; docs/doctrine_v7.md line 222,352 (LEDGER L0914); LEDGER L0445 (C4: earlier studies used RR 1.0 or fixed pips)

## K57 (must; doctrine)
requirement: The target is a real chart objective: the measured move of the pattern or the nearest major opposite support/resistance; it is not placed at an arbitrary distance just to reach 2.0.
quote: 利確目標 / 波形のメジャード・ムーブ、または直近の主要S/R(反対側のサポート/レジスタンスライン到達点)。RR2.0以上を満たすこと。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 130; docs/doctrine_v7.md line 348 (LEDGER L0914); LEDGER L0446

## K58 (show_owner; doctrine)
requirement: Not in the material: which target wins when measured move and nearest support/resistance differ; how an open trade is managed (partial profit, trailing, break-even, time limit); how much smaller the 2-axis lot is and the risk per trade. The owner must decide.
quote: OCO / `2軸`: ダブル根拠 = 候補(ロット控えめ)
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 129; docs/doctrine_v7.md line 109 (LEDGER L0914); LEDGER SILENT S25 S12 S8 S28 (is a 38.2% arrival with 1/3 lot part of the method?), CONFLICT C20; owner_messages M077 (LEDGER L0451)

## owner_decisions.md (verbatim table rows)
| Q6 損切り | 型の端(三尊なら右肩、ダブルなら山・谷)の少し外。「少し」= ATR の 0.5 倍 | 決定(どの足の ATR か、何本の ATR かは未決。質問の説明では「5 分足の平均値幅の半分」と書いた) |
| Q7 利確の目標が2つで違う時 | 直近の主要な線(反対側の直近の高値・安値) | 決定 |
| Q5 入る時 | 両方を別々に記録(ネックを抜けた次の足 / 戻って反発してから) | 決定 |

## Existing detectors (searched src/ and research_pdca/)
- src/fx_monitor/live/structure_detector.py detect_double_top/bottom/head_and_shoulders: pip tolerance default 1 pip at EURUSD scale, picks the best-scoring pair over the whole list, no neckline break. Not reused.
- src/fx_monitor/research/c2/patterns_c2.py detect_patterns + PatternBook: last two known peaks, ATR tolerance, close beyond neckline; tied to the c2 context/store and its own constants, no 0.3 ATR / next-candle rule. Not reused.
- research_pdca deck_wave/scene3/scene4 code/scan.py double_bottoms (CORE K33, K34) and triple2_draft finder42.py pattern_rows: tied to their own wave/zone state (leftlow, neckmax and other AI limits). Not reused.
- Used instead: a short detector in code/ls.py on the same marks B as LT (known at the time).
