# slant_lines - 観測専用 / READY通知不可 / 売買未使用
Slanted lines only. Pictures and description. No entries, no trades, no profit numbers.
USDJPY FXCM M1, 2022-02-11..2024-01-31. Run: `python -B code/pics.py`, `python -B code/tables.py` (under 1 min each, 2 processes).
Sees: H4 candles, H4 swing points (2x, 3x ATR), daily swing points, H4 ATR. Grey horizontal L1+L2 only in ALL_*.
Does not see: channel (parallel) lines, rising-highs / falling-lows lines, triangles as a shape, trend direction, necklines, candle shapes, news.

Files: code/slant.py, pics.py, tables.py; tables/summary.csv, random.csv, legs.csv, lines_S1/S2/S3.csv;
pictures ../../docs/research/round128/ (S1_01..10, S2_01..10, S3_01..10, ALL_01, ALL_05, ALL_09).

## Rules
- S1: line through 2 known H4 swing lows (2x ATR), 2nd higher, no close below it in between; falling mirrored. S2: 3x ATR points. S3: daily points.
- Usable from the bar after the 2nd point became known. Break = K28. Broken: dashed until a close back, at most 120 bars. 3rd point within 0.25 ATR: thick, "3点".
- Numbers: ASSUMPTIONS.csv. Materials say 3+ points (doctrine 280), so a thin 2-point line is only a candidate. Owner rule K17 is met by 1 / 1 / 0 lines.

## Existing slanted code (none reused)
- src/fx_monitor/research/owner_line.py: calls detect_extreme_anchored_trendline on the last 60 bars; one upper and one lower line at bar k. No life over time.
- src/fx_monitor/research/c2/lines.py: those owner lines plus "P3" lines through confirmed pivot pairs with N touches, body-violation count, placebo twins. Built per bar for a factor study; no broken/dashed life.
- src/fx_monitor/live/structure_detector.py: enumerate_trendlines (all pairs with 3+ pivots within tolerance) and extreme-anchored line. Geometry on pivots only: candle bodies not checked, known-at-time depends on the caller.
- research_pdca/scene3/code/core.py slanted: K17-type (lowest low / highest high of 300 bars, 20+ bars, 2+ touches), steepest of each side, events up to bar t. Sound idea, very few lines; used by royal_sma/code/common.py.
- research_pdca/deck_wave/code/slant.py: M211 break-and-return entries on the structure_detector line (entry logic mixed in; header read only). deck_draft/five/five.py: rising line through the last two confirmed troughs, inside an entry rule.

## Numbers (S1 / S2 / S3)
- Lines 179 / 103 / 21. Per month 7.6 / 4.4 / 0.9. S2 lines identical to an S1 line: 66 of 103.
- Alive at once median (max): 10 (15) / 7 (12) / 2 (6). Within 3 ATR of price: 2 (7) / 1 (6) / 0 (3). Bars with none within 3 ATR: 21% / 39% / 75%.
- Touches 419 / 249 / 55; per line 2.34 / 2.42 / 2.62.
- Bounce-broke: 219-200 (52.3%) / 138-111 (55.4%) / 32-23 (58.2%). Before break 46 / 49 / 56%; after break 64 / 71 / 64% (no random comparison for this split).
- Random (near): bounce 54.9 / 56.2 / 56.1%. Drawn lines did not hold better than random lines.
- Lines that got a 3rd point: 15 / 9 / 5.
- Big legs (107) with a line at the start: 24 / 19 / 12; all three 33. Random near: 29 / 21 / 5; all three 42 (35-49).
- Of 84 legs with no horizontal line, now with a slanted one: 17 / 12 / 6; all three 23. Random near: 22 / 16 / 3; all three 31 (25-38). Legs 1-5 (Feb-Apr 1 2022) still have none.
- So S1/S2 do not sit at leg starts more than random lines; S3 does (12 vs 5, 0.2% of draws) but it is 21 lines, leg starts are hindsight, and three methods were looked at.
- 2022-03-09..03-23 (115 to 119): 50 of 60 bars have no S1 line within 3 ATR; S2, S3 none at all.
- Known-at-time check: data cut at 4 places and rebuilt - same lines, break bars and 3-point marks.

## Eye check (all 33 opened before the "3点" text was added; AI's eye, not the owner's)
Not yet like a hand-drawn chart. Lines mostly touch the right lows and highs; far too much is left on screen.
S1 by strip
1: rising lines from late March sit where a person would draw them, 1-3 yen under price. Missing: anything 3/9-3/23. Line 1 and the flat line 2 are trivial. OK count (8).
2: May falling line 13 good. Too many: rising lines 5,7,8 broken then dashed up to 136; nobody would draw those. Missing: a line under the 6/1-6/9 rally.
3: 26, 30, 3-point rising 22 good. Too many (25); long dashed fans after breaks; 24, 29, 31, 35 too small.
4: long rising 40 / 45 and falling 50 good. Missing: any line close under 10/10-10/21 except 47. 44 (flat) is a horizontal line in disguise.
5: far too many (33), unreadable; falling 69, 77 and 3-point 17 are drawable, the rest mostly noise.
6: too many (35). 101, 110 fine. 76/dashed thick leftovers cross everything.
7: June rising 127 (many stops) and 133 very good; 100 good. Lower half: far rising lines nobody uses.
8: 140, 142, 137 follow the August rally well - the best S1 strip. Broken dashed lines 120-136 extra.
9: 155, 157 good; 148 dashed shoots off chart. Missing: line under 11/6-11/13.
10: 3-point falling 167 very good; 170, 174 good; 165 good. Several 2-day lines (168, 176, 178) nobody would draw.
S2 by strip
1: too few in the rally (line 4 only, from 4/6). 2: clean, 6 and 8 good; misses June. 3: 16, 19, 22 good; dashed fan in late July. 4: fairly clean; 25, 30, 32 good.
5: much better than S1; 38, 40 good. 6: 46 and 3-point 30 good; 49, 51 tiny flats. 7: 60, 64 good; nothing under late June. 8: 71, 74 good; clean.
9: 84, 82 good; 86-89 cross each other, two too many. 10: 95 (3-point), 99 good; clean.
S3 by strip
1: none (too few). 2: 1 ok, 2 far. 3: 4 ok; 5, 6, 3 far under price. 4: 10 ok; 7 odd. 5: 12 very good. 6: nothing near price. 7: 11 very good; 15 ok. 8: 16 ok, nothing under the August rally. 9: 19 very good. 10: 21 very good, 16 ok.
S3 lines are the ones a person would agree with most, but far too few to give a waiting place.
Combined: strip 1 readable (S2 nearly repeats S1); strip 5 unreadable; strip 9 crowded.

## Defects
1. The one-way move is only half solved: a line needs two swing lows, so the first leg (3/9-3/23) has none, and accelerating moves leave lines behind.
2. Broken dashed lines run far from price and fill the screen (close-back rule + 120 bars).
3. Too many S1 lines; 2-point lines are only candidates by the materials, and 3-point lines are rare.
4. No channel line, so no line above a rally or below a fall, and triangles / wedges are not recognised (K38, M212-M216).
5. S3 draws a daily line with H4 break tests; a daily close rule may differ.
6. S2 mostly repeats S1.
7. No independent checker has read this code.
Next (not done): show only solid lines plus broken ones near price; add the parallel line; ask the owner which numbered lines are wrong (K21).
