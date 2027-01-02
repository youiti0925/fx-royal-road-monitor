# entry3: where to enter at the double bottom / top. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; nothing here is a confirmation). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B build.py SIZE, tally.py SIZE (big, small, tiny), report.py, pics.py, check.py SIZE N.
**Sees:** two-touch / swing horizontal lines, double bottom/top at them, the entry trigger, three targets. **Does not see:** waves, Fibonacci, flip-line requirement, higher-timeframe direction, RR >= 2 filter,
confirmation-candle size, pin bar / engulfing, news, indicators, other shapes, slanted lines, shape width / height minimum.

**E1 (enter at the second bottom) is an AI assumption, NOT in the materials for this shape. CORE K33 says a double bottom without the neckline break is not an entry.** Counted only to answer the owner's 「どれがいいの？」.

## Result (net pips, two years, 10,000 units: 1 pip = 100 yen; all cells in tables/report_lines.txt and rows_*.csv)
- big: E2a-MM +264 (p 0.096), E1-MM +110 (p 0.31), E3-MM +86, E2-MM +69; E1-N -207, E1-Q7 -862.
- small: E3-Q7 +517 (p 0.008; year1 -80, year2 +596; -78 without top 5), E2-Q7 +159, E3-MM +134, E2-MM +88, E2a-MM +59; E1-MM -242, E1-Q7 -542, E1-N -621.
- tiny: all 9 negative; least bad E3-MM -144; E1 -1,366 to -1,458.
- By the PREREG rule (p < 0.05/9 and both years positive) no entry at any size is distinguishable from chance. 81 cells + 108 half-year cells.
- Reproduced: big LS-all-tp 12 / 9W / +69, LS-retest-mm 7 / +86; small E2-MM 46 / +88, E3-MM 18 / +134; tiny E2-MM 236 / -721, E3-MM 98 / -144. My shape-function copy = LS signals at all sizes.
- Cut-off check: 20 E1 signals (7 / 7 / 6) identical (tables/check.txt).

## Pictures (docs/research/round127/shape_1..6.png), AI's eye, owner has not judged
Clear double: #3 #5. Acceptable: #1 #2 (second bottom is one spike). Doubtful: #4 (noise in a narrow range; E1 bought above the neckline), #6 (tops under the line, Friday close, held over the weekend).
After the first look only the text layout was changed.

## Defects
1. E1 is not in the materials; its reversal sign is the AI's. A different sign would give other numbers (not tried).
2. E1 tiny: 144 of 1,195 MM trades have a stop under 3 pips; cost (about 1.1 pips) is as large as the move.
3. E1 can enter already above the neckline (N has no target: 3 big, 13 small, 105 tiny trades).
4. Trade counts: small wave wants several a day (E1 small 0.38/day; only tiny E1 2.4/day); big wants about 1 a week (E1 0.5, E2 0.12).
5. No time-of-day / news filter. All band defects of line_turn / watch_lines inherited.
6. Random baseline matches holding time, which itself depends on the outcome (same as earlier studies).
