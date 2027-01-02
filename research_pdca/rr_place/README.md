# rr_place: enter only when the target place is 2x or more farther than the stop place. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results).
Run in code/: python -B run.py SIZE (big, small, tiny; needs entry3's cached worlds in the scratchpad), report.py, check.py, pics.py.
**Sees:** horizontal lines, double bottom/top at them, the entry trigger, two target places, the 2x width rule. **Does not see:** waves, Fibonacci, higher-timeframe direction, confirmation-candle size, news, indicators, other shapes, slanted lines.

## Result (all cells: tables/report_lines.txt, rows_*.csv, halves_*.csv, trades_*.csv)
- Reproduced entry3 E2-MM and E3-Q7, all sizes, all years.
- No taken x plain row (24) is distinguishable from chance (rule: p < 0.05/24 and both years positive). Smallest p with more than 2 trades: small E3 x T1, 11 trades, 5W 6L, +471 pips, p 0.028, year 1 -74.
- Plain exit: "taken" beats "refused" (average pips) in both years in 0 of 24 size x entry x target. With the BE variant (NOT in the materials): 5 of 24, several on a handful of trades.
- Most trades: tiny E1 x T1 938 trades, 112W 826L, -1,746 pips; small E1 x T1 146, 14W 132L, -849; big E1 x T1 38, 2W 36L, -807.
- Pictures docs/research/round132/taken_1..8.png: all 8 stopped out. AI's eye on the target place: natural #1 #2 #6, borderline #4, too far for the shape or unnatural #3 #5 #7 #8 (#8 is the tip of one spike). Owner has not judged.
- Cut-off check: 20 entries identical (tables/check.txt).

## Defects
1. E1 is an AI assumption (against CORE K33); the pictures are all E1 because it has the most taken trades.
2. The T1 line is often weeks old and far beyond the scale of the shape (median reward-to-risk up to 10).
3. T2 (nearest of all known swings) is very close, so T12 takes very few trades; the reading is the AI's and no other was tried.
4. No time exit: positions cross weekends; gaps make losses larger than the stop width (picture 3: 17 -> -39 pips).
5. Tiny-size stops of a few pips are close to the cost (about 1.1 pips).
6. Trade counts are far below the owner's targets for every taken list except tiny (small wants several a day; best small 0.29/day).
7. Random baseline matches holding time, which depends on the outcome.
