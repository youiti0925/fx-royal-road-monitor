# Sources read (triple_dir)
Read: CLAUDE.md; docs/LESSONS.md (as loaded, sections 1-9); materials/CORE.csv rows below; run_cut2 (README, PREREG, rc2.py, check.py, report.py, pics.py); run_cut/code/rc.py; entry3/code (e3.py, build.py);
confirm_line_shape (README, code/period.py; NOT its trade files); wave_marks (README, code/marks.py read, not imported); zone_year2/check/own.py; scene4/code/core.py.
Not read: the owner's slides / PDFs themselves, owner_messages.txt, LEDGER.md (only via CORE.csv rows). No later-period data or trade files.

## CORE.csv rows, in full

### K08 (forbid, step 2, origin owner)
requirement: Never enter against the higher-timeframe direction: higher timeframe up means buys only, down means sells only.
quote: 上位足に逆らわない / 大体よくトレンドから逆に入るってすごいね / 上位足が上昇トレンド → 下位足では『買い』のみを狙う / 上位足が下降トレンド → 下位足では『売り』のみを狙う
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 30; research_pdca/materials/owner_messages.txt line 600; docs/doctrine_v7.md line 206,207 (LEDGER L0906); owner_messages M128; LEDGER L0109 L0119 L0120 (C14: owner words outrank the old sample)
check: Count of entries against the higher-timeframe direction is printed and is 0.

### K09 (must, step 2, origin owner)
requirement: The flow is higher -> middle -> lower timeframe: the lower-timeframe pattern is searched only where the higher timeframe has reached its own pullback zone or support/resistance; a lower-timeframe signal alone is not a reason.
quote: 5. MTFは上位足に逆らうかどうかを見るだけでなく、上位足→中位足→下位足の流れになっているか / 上位足のサポート/レジスタンス / 上位足のフィボゾーン到達 → 下位足にズームしてダブルトップ等のネック割れを発火点に使う
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 29,173; docs/doctrine_v7.md line 209 (LEDGER L0906 L0918); LEDGER L0111 L0116 L0367
check: For each entry the higher-timeframe zone or level that was reached is named and drawn; entries with none are 0.

### K11 (show_owner, step 2, origin doctrine)
requirement: The material contradicts itself on a higher timeframe that is a range (one place: skip; another: proceed when daily is a range and 4-hour is one-directional): the owner must choose.
quote: 上位足がレンジ → トレード見送り(MTF整合不能) / 両方向が一致(またはd1がレンジで h4が一方向)のとき以降の手順を進める
source: docs/doctrine_v7.md line 208,264; LEDGER CONFLICT C2, L0121 L0123
check: Owner decision record; until then entries with a ranging higher timeframe are reported in a separate group.

### K12 (show_owner, step 2, origin owner)
requirement: The material does not say which timeframe rules when the higher timeframes disagree, nor which timeframes count as "higher" for the timeframe traded: the owner must decide.
quote: 上位足の方向
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 28 (LEDGER L0906); LEDGER SILENT S10, CONFLICT C3, L0126
check: Owner decision record; until then candidates with disagreeing higher timeframes are reported in a separate group.

### K13 (must, step 3, origin owner)
requirement: Market structure is classified by Dow theory from confirmed swing highs and lows (HH, HL, LH, LL) into uptrend, downtrend or range on each timeframe, and the swings used are drawn.
quote: 3. ダウ理論で相場構造を見る / 上昇トレンド / レンジ / 上昇=HH(高値更新)とHL(押し安値切り上げ)の連続。下降=LH(戻り高値切り下げ)とLL(安値更新)の連続。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 33,38,40; docs/doctrine_v7.md line 400 (LEDGER L0907); LEDGER L0127 L0128
check: Sample charts show the labelled swings; the code location of the classifier is given.

### K14 (threshold, step 3, origin doctrine)
requirement: A trend continues until the last pullback low (or last rally high) is broken by a candle body close; a wick alone is not a break.
quote: ラスト押し安値 / 構造崩壊 / 押し安値(LHL)/戻り高値(LLH)を実体で割らない限り現トレンド継続 / ヒゲのみの抜けは崩れと見なさない。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 42,44; docs/doctrine_v7.md line 268,396 (LEDGER L0907); LEDGER L0127 L0129 L0258
check: Code uses close price (not high/low) for the structure-break test; a test case with a wick-only pierce stays "trend intact".

### K16 (show_owner, step 3, origin doctrine)
requirement: Which swing size (2-2, 5-5 or 10-10 candles) is the Dow swing on each timeframe is not stated, and old app and this repo used different definitions: the owner sees sample charts of the swings and decides.
quote: スケールは micro(2-2)、swing(5-5)、major(10-10) の3段階で定義。
source: docs/doctrine_v7.md line 436; LEDGER CONFLICT C12, L0274
check: Owner decision record with the swing size per timeframe.

### K29 (must, step 5, origin owner)
requirement: The triple confluence is tested exactly as written in the material: the three axes are (A) Fibonacci 50-61.8% zone, (B) lower-timeframe reversal pattern, (C) support/resistance flip line; generic substitutes are not allowed under that name.
quote: 資料どおりにトリプル根拠を試して / トリプル根拠(フィボゾーン × 反転パターン × レジサポ転換)が揃う『特異点』だけを狙う。
source: research_pdca/materials/owner_messages.txt line 692; docs/doctrine_v7.md line 10; owner_messages M156; LEDGER L0002 L0226 L0227
check: Each of the three axes has its own code location and its own drawn mark on the sample charts.

### K30 (threshold, step 5, origin doctrine)
requirement: Axis count decides: 1 axis or fewer = stay out, 2 axes = candidate with smaller size, 3 axes = main entry; results are reported separately per axis count.
quote: `1軸以下`: 見送り / `2軸`: ダブル根拠 = 候補(ロット控えめ) / `3軸`: トリプル根拠 = スナイパーエントリー(本命ロット)
source: docs/doctrine_v7.md line 108,109,110; LEDGER L0227 (merged doctrine-075) L0230
check: Per-entry axis count column (0-3) with the three yes/no answers; entries with count 0-1 are 0; report tables are split by count.

### K33 (must, step 5, origin doctrine)
requirement: Axis B: a lower-timeframe reversal pattern (double top/bottom, triple top/bottom, head-and-shoulders, inverse head-and-shoulders) counts only when it is completed by a body close through its neckline; a pattern candidate without the neckline break is not an axis and not an entry.
quote: ネックライン抜け / 下位足の反転パターン(ダブルトップ/ボトム、トリプル、三尊、逆三尊) / 実体クローズでブレイクされて初めて成立とみなす。
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 71; docs/doctrine_v7.md line 104,392 (LEDGER L0909); LEDGER L0249 L0335 L0250; CONFLICT C24 (flag and triangle are called reversal in one place and continuation in another; the axis itself names only these four shapes); old app agrees: test_rr docs/DESIGN.md §9.3 line 854 「三山候補だけでは SELL せず、ネックライン割れ後のみ」 (LEDGER L0336)
check: Axis B is true only when the code finds both the pattern points and a later body close beyond the neckline; sample charts mark pattern points, neckline and the breaking candle.

### K40 (must, step 6, origin owner)
requirement: Entry needs a lower-timeframe reversal candle that appears inside the higher-timeframe reason zone; reaching the zone alone is not an entry.
quote: 6. 下位足でエントリー確認を行う / 上位足の根拠ゾーンで下位足の反転が出ているか / ライン付近でのローソク足反応
source: research_pdca/materials/drive/owner_10steps_テキスト.txt line 58,75,85 (LEDGER L0908 L0910); LEDGER L0235 L0239
check: Each entry names the confirming candle (time, type) and the zone it was in; entries without one are 0.

### K51 (show_owner, step 8, origin owner)
requirement: The material holds three different lists of what must line up (the triple: 3 axes; the doctrine 5 axes; the 8 items of the owner 10-step text, which does not mention Fibonacci or the triple at all) and does not say how they combine into the final decision: the owner must decide.
quote: トリプル根拠と組み合わせて最終判断。 / が同じ方向に揃っているか確認する。
source: docs/doctrine_v7.md line 336; research_pdca/materials/drive/owner_10steps_テキスト.txt line 117 (LEDGER L0913); LEDGER CONFLICT C28, SILENT S24, L0227 L0350
check: Owner decision record; until then the three counts are reported side by side and not merged into one score.
