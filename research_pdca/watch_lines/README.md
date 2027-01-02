# watch_lines - 観測専用 / READY通知不可 / 売買未使用
Horizontal lines only. Pictures and description. No entries, no trades, no profit numbers.
USDJPY FXCM M1, 2022-02-11..2024-01-31. Run: `python -B code/pics.py`, `python -B code/tables.py` (about 1-2 min each, 2 processes).
Sees: H4 candles, H4 swing points (2x and 3x ATR), daily swing points (2x daily ATR), H4 ATR.
Does not see: slanted lines, necklines of patterns, round numbers, weekly levels, Fibonacci, trend direction, candles' shape, news.

Files: code/lines.py, code/tables.py, code/pics.py; tables/summary.csv, random.csv, legs.csv, lines_L1.csv, lines_L2.csv, lines_L3.csv;
pictures ../../docs/research/round121/ (L1_01..10, L2_01..10, L3_01..10, ALL_01, ALL_05, ALL_09).

## Three ways
- L1: two known H4 swing points (2x ATR) within 0.5 ATR, level not broken in between. Support if lows, resistance if highs.
- L2: every known daily swing high/low.
- L3: L1 with 3x ATR points.
- Life: break (K28) flips the role (dashed); a break back ends the line. A line starts on the bar after its last point became known.

## Existing line code found (none reused; this is why)
- src/fx_monitor/structure/level_sets.py `_swing_levels`: recent H4/D1 swing highs/lows as levels (last few per size), plus round numbers, prev day/week, fib, with placebo levels. No "held twice", and only the latest few pivots.
- src/fx_monitor/research/level_objects.py: per-level state machine (intact / touch / break / retest / failed / expired), tolerances and expiry from research params (not from CORE). A FAILED or EXPIRED level is dropped. Closest to K36 but built on the levels above.
- research_pdca/scene3/code/core.py `horizontal`: lines only near the current close, from swings of the last 300 bars, ranked by a touch "strength". Recognition only, no role flip history.
- research_pdca/triple2 flip pairs (used by fakeout/code/fk.py `flips`) and royal/code/grounds.py level bands: support/resistance flip test tied to their entry logic.
- Slanted, not horizontal: src/fx_monitor/research/owner_line.py and c2/lines.py (owner / P3 trendlines), scene3 `slanted`, src/fx_monitor/live/structure_detector.py.
- Old app (test_rr) wave_derived_lines: pattern necklines/stop/target only (probe: research_pdca/wave2/probe_old_app_lines.py, port wave2/code/old_port.py).
Why new code: the question needs lines with a start time and a full life over two years, built exactly as stated here. The old pieces were not audited for that; this code has not been independently checked either.

## Description (no trading). L1 / L2 / L3
- Lines made: 51 / 52 / 30. Per month: 2.2 / 2.2 / 1.3.
- Alive at once, median (max): 12 (18) / 12 (17) / 7 (13).
- Alive within 3 ATR of price, median (max): 1 (4) / 0 (5) / 0 (3).
- Touches: 142 / 135 / 67. Per line: 2.78 / 2.60 / 2.23. Never touched: 12 / 10 / 9.
- Bounced vs broke: 81-61 (57.0%) / 71-64 (52.6%) / 35-32 (52.2%).
- Random levels, same test: 57.2% (48.7-65.0) / 56.8% (47.8-64.1) / 57.6% (46.0-68.2). Drawn lines did not hold better than random prices.
- First role vs flipped: 54.4 vs 59.5 / 47.9 vs 57.8 / 51.4 vs 53.1.
- Big legs (of 107) with a line at the start: 18 / 10 / 11. Fitting role (support for up legs): same numbers.
- Random, same question: median 11 (6-18) / 13 (6-20) / 7 (2-12). Draws doing as well as real: 3.4% / 82.5% / 7.9%. Three methods looked at, hindsight leg starts: not a proven effect.
- No line from any method: 84 of 107. Of the 49 "no_zone" legs, a line existed for 8 / 4 / 5 (any method: 9).
- Ceiling: 84 of 107 legs (39 of the 49) had SOME earlier H4(2x) or daily swing point within 0.5 ATR of the start, ignoring breaks and age. The line rules throw most of these away.
- Legs with no line: tables/legs.csv (columns L1/L2/L3 = 0); the lists are also printed by tables.py. Legs 1-13 have none in any method (data starts 2022-02-11).

## Eye check (all 33 pictures opened; this is the AI's eye, not the owner's)
No method matches a hand-drawn chart yet.

L1 by strip
1: 115.8 / 114.5 / 121.2 fine. Nothing at the 125.1 top (hit once).
2: 131.3 very good (top twice, later floor). 127.5 ok. Nothing at 135.6 / 137 tops. 134.5 and 133.3 are small and short.
3: 137.6, 132.4 good. Missing 139.4 top and 130.4 bottom (once each).
4: 145 line very good (many stops). 148.4 ok. Missing 151.9 top.
5: 138, 134.5, 127.4 good. Small 129.1 line lives 3 days; nobody would draw it. Lower half a bit busy.
6: busy but mostly drawable (133.8, 135.3, 129.7). 131.85 and 130.6 dashed lines run through chop.
7: 139.5 ok; 140.4 / 140.9 near-twins, short. Missing 137.7 May top.
8: 146.5 good. Nothing at all between 138 and 144.5 during the rally (too few).
9: 148.4 good floor. 149.7, 149.3 tiny lines a person would skip. Missing 150.8, 149.2.
10: 146.5, 148.5, 140.9 good. Nothing between 141 and 146.5 on the way up.

L2 by strip
1: too few (125.1, 121.3 only; fine as far as they go). Starts very late after the turn.
2: 131.35, 126.4 good; 129.4 odd short dashed line. Missing 137 top until later.
3: 139.4, 135.6, 130.4, 131.7 sit on obvious turns; the best-looking strip for L2.
4: too many at one place: 145.9 / 145.5 / 145.1 / 145.0 (a person draws one band), 141.8 / 141.5 too. Has the 151.9 top.
5: reasonable; 138.2 good. Old lines 131.7 / 130.4 cut through the fall.
6: too few (4). Nothing at 131.8, 133.8.
7: 137.8 / 137.9 / 138.2 triple. 133.5 fine. Little inside the rally.
8: 145.07 / 145.10 / 145.48 duplicates; 137.24 / 137.77 / 138.06 also.
9: 151.72 / 151.91 / 151.94 triple; 148.8 / 148.85 and 149.1 / 149.19 twins.
10: 149.75, 146.6, 140.25, 140.95 good. Single obvious turns are there.

L3 by strip
1: identical to L1 here (some lines start later).
2: only 131.3 and 127.5: too few.
3: 137.6, 134.8 only. Too few.
4: almost empty (145.3, 137.6). The 145 line L1 has is missing.
5: 137.9, 134.6, 127.4 clean and drawable. Nothing inside 128-131.
6: 137.9, 135.3, 129.7 clean.
7: nearly empty (133.6 only new one).
8: 146.5, 144.5, 137.3: nothing in the rally.
9: 151.8, 148.8, 148.2, 148.5: the cleanest version of this strip; misses 147.4.
10: 146.5 and 148.4-148.75 good; misses the 140.9 double bottom that L1 has.

Combined (1, 5, 9): where L1 and L3 agree they are the same line. L2 adds the single big turns but also near-duplicates. Strip 5 combined is too crowded to read (25 lines).

## Defects
1. Obvious single turns (151.9, 139.4, 125.1) are absent in L1/L3: "held twice" excludes them.
2. Lines start late: median H4 bars from last point to start L1 4, L2 17.5, L3 7. The first return is often before the line exists.
3. In a one-way move there is no line near price (median within 3 ATR: 1 / 0 / 0). Horizontal lines alone do not give a waiting place there.
4. Far lines never die (16 / 16 / 12 still alive at the end), so "alive" counts overstate usable lines.
5. L2 duplicates (no merging). L1 short-lived small lines.
6. A line is one price with no width; wick spikes through it can still score green.
7. Bounce/break depends on the 1.0 vs 0.3 ATR choice; only the comparison with random under the same rule means anything.
8. Random lines are not matched on distance from price or exactly on lifetime (alive median 16 / 15 / 9 vs 12 / 12 / 7).
9. No independent checker has read this code. All numbers in ASSUMPTIONS.csv are open with the owner.
