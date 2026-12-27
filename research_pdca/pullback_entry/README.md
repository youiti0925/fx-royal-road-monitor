# pullback_entry: get on when the pullback ends. 実験 (EXPERIMENT), study_gate not passed, nothing owner-approved
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01. Rules: PREREG.md. Run (code/): python -B pics.py, then tally.py. X0 reproduces dow_ride (-1,321 / -254, +767 / +317); cut-off history gives the same positions.
**Sees:** bar close, B-size highs/lows, (PB2/3) the higher frame's highs/lows, (PB3) the previous high. **Does not see:** lines, shapes, box/range, candle shape, Fibonacci, moving averages, news, time, swap. No stop, no target.
Pictures: docs/research/round118/h1_wave.png, h1_box.png, h4_01..10.png. Numbers: tables/rows.csv (48 cells: 4 variants x 2 frames x 2 years x all/buy/sell), tables/two_years.csv.
Entry distance is measured from the first exit level (the low) to the next bar's open (bid).

## Two years added (spread + 0.5 pips; 10,000 units)
- H1 X0: 164 rides, 51W 113L, 31.1%, -1,575 pips, -157,530 yen. entry 3.15 ATR off the low. 1.6 rides/week (target small waves: several a day).
- H1 PB1: 194, 50W 144L, 25.8%, -3,634, -363,380. 2.12 ATR. 1.9/week.
- H1 PB2: 60, 20W 40L, 33.3%, -84, -8,450. 2.03. 0.59/week.
- H1 PB3: 49, 17W 32L, 34.7%, -31, -3,150. 1.97. 0.48/week.
- H4 X0: 36, 13W 23L, 36.1%, +1,084, +108,420. 3.12. 0.36/week (target big waves: 1).
- H4 PB1: 40, 13W 27L, 32.5%, +955, +95,530. 2.12. 0.40/week.
- H4 PB2: 17, 3W 14L, 17.6%, -641, -64,120. 2.11. 0.17/week.
- H4 PB3: 12, 3W 9L, 25.0%, +74, +7,400. 2.27. 0.12/week.
- Buy and hold: +3,129 (H1 window), +3,207 (H4 window). Buys carry the two-year rise: H1 buys/sells X0 +310/-1,885, PB1 +84/-3,718, PB2 +542/-626, PB3 +884/-916; H4 +1,422/-337, +1,029/-74, -297/-345, -101/+175.
- Random (matched) p, year1 / year2: H1 X0 .89/.64, PB1 .97/.94, PB2 .32/.86, PB3 .30/.85; H4 X0 .36/.52, PB1 .36/.54, PB2 .86/.53, PB3 .60/.50. Lowest cell: PB3 H1 buys year1 .028 (10 rides; 1 of 48 cells, about 2 below .05 expected by chance).

## Pictures, AI's eye (owner has not judged)
- H1 wave: PB1/PB2 get on 3/21, a little earlier than X0 (+356 vs +337). PB2 also buys a top 3/17 (-42). PB3 on later (+187).
- H1 box: PB1 is worse than X0 (buys the top 9/6 -75). PB2/PB3 never enter: they stay out.
- 01: PB1 a day earlier than X0 (+1,181 vs +1,142). PB2/PB3 miss the whole rise (daily state not known until 2022-04-28).
- 02: PB buys near the top 5/6 (-116, all three). All miss the June rise 127->134 (PB1 on only near 134). PB2/3 two rides.
- 03: PB1 good (+272 short, +517 long). PB2/3 miss the big Aug-Sep rise; PB2 buys the top 9/12 (-110).
- 04: PB1 choppy, buys near the top 10/17 (-127), on no sooner than X0. PB2 one carried ride, PB3 none.
- 05 (the problem stretch): NOT fixed. PB1 6 losses; PB2 4 losses, selling at the bottom of each bounce; PB3 1 loss.
- 06: PB1 buys a top 2/10 (-114). PB2/3 stay out until 4/17, and miss the March fall X0 took (+274).
- 07: PB1 earlier than X0 on 5/23 (+140 vs +96), buys a top 5/8 (-114). PB2/3 miss the May rise.
- 08: PB1 sells a low 7/19 (-148), buys a top 7/28 (-197). PB2/3 nearly out, miss most of August.
- 09 (flat): all PB still buy at tops (9/22, 10/18, 11/7), losses smaller than X0.
- 10: PB1 ok (+665, +304). PB2/3 +469 short, miss the January rise.

## Verdict
Waiting for the pullback, built this way, does not fix it. It gets on about 1 ATR nearer the low, but still 2 ATR or more away. PB1 is worse on H1 and no better on H4. PB2/PB3 lose less on H1 mainly by trading about 1/3 as often; no profit beyond chance, far below buy and hold.

## Defects
1. A low is known only after a 2 x ATR rise (P1): "pullback ended" is told late; in small swings that is already the top.
2. No reversal candle, lower-frame entry, line, zone or Fibonacci (K09, K24, K40, K29 not implemented).
3. Daily state needs about 2.5 months of warm-up inside the allowed data.
4. Contradicts M176 (keep looking for buys after the last low breaks).
5. H4 PB2/PB3: 8-17 rides in two years, too few to judge. without_top10 = 0 there is meaningless.
6. Exit untouched; no stop or target fixed before entry (K52, K56).
