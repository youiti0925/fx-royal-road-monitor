# run_cut: run while it goes my way, cut when it turns. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B rc.py SIZE (big, small, tiny; needs the entry3 caches, see entry3/README.md), report.py, pics.py, check.py SIZE N.
**Sees:** entry3's lines and shapes, initial stop, swing lows / highs of the entry timeframe after entry. **Does not see:** higher-timeframe direction, waves, Fibonacci, RR >= 2 filter, candle patterns, momentum, news.

## Result
- Reproduced entry3 MM / Q7: 48 cells equal. All cells: tables/rows_*.csv, halves_*.csv, trades_*.csv, report_lines.txt (180 cells + 240 half-year cells).
- Nothing distinguishable from chance (PREREG rule p < 0.05/20 and both years positive: no cell).
- RC two-year net pips: big E1 -79, E2a -75, E2 -83, E3 -116; small E1 +34, E2a +339, E2 +281, E3 +90; tiny E1 -1458, E2a -1073, E2 -711, E3 -233.
- Gave back (reached 1x stop, ended a loss), same entries, RC vs HOLD: always fewer under RC (e.g. small E2 6 of 18 vs 14 of 25).
- Cut-off check: 20 RC trades, 20 staircase steps identical (tables/check.txt).

## Pictures (docs/research/round133/run_cut_1..8.png), AI's eye, owner has not judged
Staircase sits under / over the visible pullbacks. 4 of 8 (#1 3 4 5) went to the initial stop before any new low / high formed: RC did nothing there. #6, #8 thrown out by a pullback and price then went on (#8 first fell below the initial stop); #2, #7 exit before a move against.

## Defects
1. A straight move against the entry gives no new swing, so the only protection is the initial stop.
2. The level is 0.5 ATR outside the low AND needs a body close: looser than K14's plain "body below the low"; loss at exit can be beyond the level (fill at next open).
3. Exit rules, swing size, timeframe are AI assumptions (ASSUMPTIONS.csv). E1 is not in the materials.
4. One-open-per-band makes trade lists differ between exits (HOLD_on_RC_entries row gives the matched view).
5. Random baseline matches holding time, which depends on the outcome. Cost on tiny is as large as the moves. Trade counts are far from the owner's targets except tiny.
6. entry3's defects (bands, no time filter) are inherited.
