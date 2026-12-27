# line_turn: wait at the watch_lines horizontal bands, turn from M15. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01.
Rules: PREREG.md (written before results, not changed). Run (code/): python -B check.py, pics.py, tally.py (about 1 min each).
ZT-hold +308/-235 and X0 +767/+317 reproduced. Cut-off check: 20 random entries identical (signals and targets; one empty forming bar is added at the cut so lines known at the last close exist).
**Sees:** H4 and daily swing prices (lines L1, L2), K28 break, M15 swing highs/lows, H4 state (two variants only). **Does not see:** slanted lines, necklines, chart shapes, candle shape, direction of approach to a line, Fibonacci, moving averages, news, time, swap, reward/risk minimum.

## Bands (tables/bands_summary.csv)
51 L1 + 52 L2 lines -> 70 new bands, 3.0 a month; alive at once median 17 (max 21), within 3 ATR of price median 1. 63% of band-time is a single line. Height median 0, 90th pct 17 pips, max 40 pips (1.65 ATR).

## Results, spread + 0.5 pips, 10,000 units (tables/rows.csv: 54 LT cells + 36 comparison cells; no LT cell has p < .05)
- LT-all-hold: 116 trades, 18W 98L, -941 pips, -94,117 yen (year1 +825, year2 -1,766). 1.16/week. Without top 5: -4,499.
- LT-all-tp: 116, 24W 92L, -1,310 (+314 / -1,624).
- LT-with-hold 22, -731; LT-with-tp 22, -602. LT-noagainst-hold 81, -434; LT-noagainst-tp 81, -366.
- Same period: X0 +1,084, PB1 +955, ZT-hold +73, ZT-tp +56.
- Big legs (tables/legs_summary.csv): LT-all-hold 42 of 107 (17 of the 49 ZT no_zone), ZT-hold 23. Random-start copies of the same trades reach 56 on average, so 42 is not evidence of better places.

## Pictures (docs/research/round122), AI's eye; owner has not judged
h4_01..10, m15_first_strip1/3/5/7/9 (#1, #15, #36, #65, #91), m15_loss1..3 (#20, #31, #32).
- 1: #2 #4 #5 retests of broken tops: good. 2: cluster #7-#10 on one line while price fell through; May fall and June rise not entered.
- 3: #16 good bottom; #17 #18 sell into a strong rise; the July-August fall not entered. 4: #22-#26 sell 145/145.9 repeatedly; #31 #32 one idea traded twice after a crash.
- 5: #36 #43 good; #38 stopped just before the fall. 6: many chop trades; #57 #58 buy into the March crash (twice).
- 7: #65-#67 (and #64) four tries at 133.8, all lost. 8: #77 and #80 good; #87 stopped by a wick then rose.
- 9: #103 at the 151.9 top stopped by a few pips before a 300-pip fall. 10: #113 good; #106/#107, #111/#112 doubled.

## Defects
1. Approach side is not checked: #20 lost its arrival when price ran 1 ATR above, then "arrived" again from above and sold after a 300-pip drop (stop 307 pips). 8 signals close on the wrong side of the band.
2. The turn is often far from the line: 43 of 116 signal closes are more than 1 ATR beyond the band.
3. Merging is weak: ATR at line birth leaves close lines apart (#31/#32, 141.50 and 141.76); 4 extra same-bar same-side signals.
4. The same band is re-traded after only 1 ATR of distance; losses come in runs in ranges.
5. K14 line missing at entry for 27 of 116 trades (stop only until price recovers a swing); 6 trades had no band ahead.
6. Strong one-way moves still have no band nearby.
7. All line defects of watch_lines remain (lines start late; lines did not hold better than random prices there). No separate checker.
