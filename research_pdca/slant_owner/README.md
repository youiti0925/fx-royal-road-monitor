# slant_owner - 観測専用 / READY通知不可 / 売買未使用
Slanted lines by the owner's rule (CORE K17/K18/K28), known at the time. Pictures and description only: no entries, trades or profit.
USDJPY FXCM, 2022-02-11..2024-01-31. Run from `code/`: `python -B owner_pics.py` (32 pictures), `python -B owner_tables.py`.
Sees: H4 / H1 candles, swing points (2-2, 5-5, 10-10 candles) in a 60 or 120 bar window, ATR. Grey horizontal L1+L2 on H4 pictures.
Does not see: channel (parallel) lines, triangles as a shape, trend direction, higher timeframes, necklines, candle shapes, news.

Pictures in docs/research/round129: O1_60_01..10, O1_120_01..10, O2_H1_2022-06_1..3, O2_H1_2023-06_1..3, CMP_01/05/08, HOLD_01/05/08.
HOLD_* is an extra reading for comparison (not asked): a drawn line is held until K28 breaks it; a steeper one found later does not replace it.

## Numbers (tables/summary.csv): H4 60 / H4 120 / H1 60 / H1 120
- Lines 211 / 344 / 1019 / 1398. Per month 8.9 / 14.6 / 43.1 / 59.2.
- Alive at once median (max): 1 (5) / 1 (6) / 1 (6) / 1 (6).
- Bars with a line within 3 ATR of price: 48.6 / 72.2 / 58.5 / 71.8%.
- Solid life median 5 / 4 / 5 / 5 bars. Replaced by a new pair: 112/220, 195/391, 552/1082, 776/1591 appearances.
- Body crossing (no margin) 144 / 250 / 564 / 958 lines; by more than 0.3 ATR 93 / 206 / 377 / 767.
- Touches after known 171 / 290 / 853 / 1196; bounced 56.1 / 53.1 / 57.6 / 56.6% (random 54.5 / 55.6 / 55.9 / 56.3%; all inside the random 95% range).
- Big legs (107) with a line within 0.5 ATR at the start: 9 (random 10) / 8 (random 19). Of 84 with no horizontal line: 7 (9) / 5 (15).
- Hold reading, H4 60 / 120: 52 / 69 lines, 2.2 / 2.9 per month, near-price bars 34.5 / 39.9%, bounce 56.6 / 50.4% (random 53.7 / 54.2%), legs 8 (7) / 10 (9).
- Two-point S1 (slant_lines) for comparison: 179 lines, 7.6 per month, 10 alive, 79% of bars, bounce 52.3% (random 54.9%), legs 24 (random 29).
- K20 (tables/k20_per_strip.csv, k20_lost_lines.csv): lines the rule alone picks but never drawn because already broken (K28) after the end point: 57 / 127 / 15 / 37. Every H4 strip lost some; H1 2022-06 strips 1, 2 lost none at 60.
- Known-at-time check: data cut at 4 places (H4 60, H4 120, H1 60) and rebuilt: same lines, breaks, ends.

## Eye (AI's eye, not the owner's). H4 60 window
Mostly NOT like a hand-drawn chart: one trend shows as a chain of short pieces with a fan of dotted lines.
1: rally = about 20 pieces where a person draws 1-2. Flat top line 1 is good. Nothing for the 3/9-3/23 launch.
2: May falling pieces sit on the highs (one line to a person); June rally pieces very steep; line 30 flat, useless.
3: Aug-Sep rally is a chain; July converging shape not clear.
4: fairly clean: 80 under the Oct rally, 84/85 over the Nov fall (85 appears late). Nothing at the 11/11 drop.
5: late Jan has upper and lower lines (triangle sides) but many variants of each; Dec swings have none.
6: March falling 116-118 good; Feb rally ok; April pieces.
7: worst (39 lines): ladder in the May rally, fans in the June range.
8: best: Aug rally pieces share one slope and read as one line. Nothing for the July fall or September.
9: 174-177 short pieces; 178-180 nearly the same line three times; nothing for the sharp drops.
10: Dec fall about 20 red lines from one high (one line to a person). Jan rally line 207 clean.
120 window: worse (more lines, long fans; strips 5 and 10 hard to read). Better only in coverage.
H1: same pattern. 2023-06 parts 1-2 fairly readable; 2022-06 part 3 and 2023-06 part 3 are ladders.
HOLD: strips 1 and 8 look like a hand chart (3-4 lines) but miss most of the move (Aug 2023 rally only has a line far below; strip 5 keeps a stale line off screen).
Versus two-point: far fewer long stray lines across the screen (CMP 05, 08), but less coverage and more pieces; on CMP 01 the few long grey lines look more hand-drawn.

## Defects
1. Picking the steepest again at every bar makes lines swap constantly; nothing in the owner's words says when a drawn line is swapped. Needs the owner's answer.
2. Lines cannot be found until 20+ bars and 2 touches exist, so fast one-way moves have none.
3. Start fixed at the extreme: no lower line in a falling move and no upper line in a rise (no channel / one-sided triangle).
4. When the steepest is already broken, the next steepest is drawn (AI choice); this adds lines the rule alone never picks.
5. Swing points 3 bars apart can each count as a touch, so "2 touches" can be one visit.
6. Touch tolerance 0.6 ATR (lines) differs from the 0.25 ATR used to count later touches.
7. Old src/fx_monitor/research/owner_line.py passes price-pip to a function that assumes pip 0.0001: with 0.01 (USDJPY) it gives 0 lines on all H4 bars. Not fixed (outside this folder).
8. No independent checker has read this code.
