# tp_places: take profit at a chart place (previous higher-frame high/low). 実験 (EXPERIMENT), study_gate not passed, nothing owner-approved
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01. Rules: PREREG.md (written before any result). Run (code/): python -B pics.py, then tally.py.
**Sees:** dow_ride's small highs/lows, previous H4 (H1 rides) / daily (H4 rides) highs/lows since 2022-02. **Does not see:** slanted lines, patterns, measured move, round prices, RR minimum, older history, news, swap.
Pictures: docs/research/round117/ (h1_202203, h1_202309, h4_01, h4_04, h4_05). Numbers: tables/exits.csv, control.csv, rides.csv.

## Verdict
- Against the control R: no exit does better than chance (0 of 16 main cells p < 0.05; 0 of 32 with the other pairing). H1 and H4 year 2: below all 1,000 draws. H4 year 1: inside the draws.
- R is not a fair control: it chooses only among moments that turned out to be in profit, and gets off in far more rides (about 70 of 81 on H1 year 1) than a level is reached (38). So 'below R' does not show that the places are worse than random places. A fair control (random level at the same distance) was not run.
- Against X0: H1 all four exits lose less in both years, still a loss. H4 year 1 all four above X0, year 2 all four below. No exit beats X0 in all four cells.

## Numbers (rides, wins-losses, win rate, pips, yen at 10,000 units, avg win / loss, given back)
- X0 H1 Y1: 81, 25W 56L, 30.9%, -1,321 pips, -132,120 yen, avg 124.9 / -79.4, given back 11,175
- X0 H1 Y2: 83, 26W 57L, 31.3%, -254 pips, -25,410 yen, avg 117.2 / -57.9, given back 8,773
- X0 H4 Y1: 16, 6W 10L, 37.5%, +767 pips, +76,680 yen, avg 440.8 / -187.8, given back 5,028
- X0 H4 Y2: 20, 7W 13L, 35.0%, +317 pips, +31,740 yen, avg 271.8 / -121.9, given back 4,141
- P1-full H1 Y1: 81, 48W 33L, 59.3%, -704 pips, -70,370 yen, avg 46.4 / -88.8, given back 5,126; p vs R 1.000
- P1-full H1 Y2: 83, 58W 25L, 69.9%, -44 pips, -4,440 yen, avg 30.4 / -72.4, given back 2,513; p vs R 1.000
- P1-full H4 Y1: 16, 9W 7L, 56.2%, +1,422 pips, +142,240 yen, avg 275.6 / -151.2, given back 2,020; p vs R 0.799
- P1-full H4 Y2: 20, 12W 8L, 60.0%, -297 pips, -29,720 yen, avg 69.8 / -141.8, given back 1,456; p vs R 1.000
- P1-half H1 Y1: 81, 30W 51L, 37.0%, -1,012 pips, -101,245 yen, avg 79.5 / -66.6, given back 8,150; p vs R-half 1.000
- P1-half H1 Y2: 83, 33W 50L, 39.8%, -149 pips, -14,925 yen, avg 64.7 / -45.7, given back 5,643; p vs R-half 1.000
- P1-half H4 Y1: 16, 6W 10L, 37.5%, +1,095 pips, +109,460 yen, avg 411.6 / -137.5, given back 3,524; p vs R-half 0.799
- P1-half H4 Y2: 20, 9W 11L, 45.0%, +10 pips, +1,010 yen, avg 144.9 / -117.7, given back 2,798; p vs R-half 1.000
- P2 H1 Y1: 81, 39W 42L, 48.1%, -716 pips, -71,570 yen, avg 62.6 / -75.2, given back 6,253; p vs R-half 1.000
- P2 H1 Y2: 83, 50W 33L, 60.2%, -56 pips, -5,585 yen, avg 38.9 / -60.6, given back 3,147; p vs R-half 1.000
- P2 H4 Y1: 16, 7W 9L, 43.8%, +937 pips, +93,750 yen, avg 327.6 / -150.6, given back 2,937; p vs R-half 0.922
- P2 H4 Y2: 20, 11W 9L, 55.0%, -185 pips, -18,530 yen, avg 94.5 / -136.0, given back 1,885; p vs R-half 1.000
- P3 H1 Y1: 81, 41W 40L, 50.6%, -617 pips, -61,695 yen, avg 58.5 / -75.4, given back 7,185; p vs R-half 1.000
- P3 H1 Y2: 83, 46W 37L, 55.4%, -198 pips, -19,820 yen, avg 36.7 / -51.0, given back 4,681; p vs R-half 1.000
- P3 H4 Y1: 16, 8W 8L, 50.0%, +1,431 pips, +143,050 yen, avg 315.2 / -136.4, given back 3,188; p vs R-half 0.372
- P3 H4 Y2: 20, 9W 11L, 45.0%, -233 pips, -23,340 yen, avg 104.7 / -106.9, given back 2,473; p vs R-half 1.000

## Control (mean of 1,000 draws; 5th..95th percentile of pips)
- R H1 Y1: 70W 11L, 86.3%, +3,095 pips (+2,393..+3,830), +309,530 yen, avg 61.0 / -105.8, given back 3,761
- R H1 Y2: 68W 15L, 81.9%, +2,686 pips (+2,126..+3,248), +268,570 yen, avg 58.2 / -84.8, given back 3,571
- R H4 Y1: 12W 4L, 75.0%, +1,900 pips (+990..+2,784), +190,029 yen, avg 226.8 / -205.4, given back 2,015
- R H4 Y2: 14W 6L, 70.0%, +1,240 pips (+613..+1,866), +124,006 yen, avg 153.8 / -152.1, given back 1,964
- R-half H1 Y1: 33W 48L, 40.9%, +887 pips (+536..+1,255), +88,705 yen, avg 99.8 / -50.5, given back 7,468
- R-half H1 Y2: 36W 47L, 43.4%, +1,216 pips (+936..+1,497), +121,580 yen, avg 89.3 / -42.3, given back 6,172
- R-half H4 Y1: 6W 10L, 39.7%, +1,334 pips (+878..+1,775), +133,355 yen, avg 398.2 / -122.9, given back 3,522
- R-half H4 Y2: 10W 10L, 48.0%, +779 pips (+465..+1,092), +77,873 yen, avg 199.7 / -109.3, given back 3,052

## Targets
- H1 Y1: had a target 69/81, reached 38, second reached 19, break-even exits (P3) 21; median distance 1.51 ATR; nearer than 1 ATR 23; rides without a target made +498 pips
- H1 Y2: had a target 83/83, reached 59, second reached 45, break-even exits (P3) 41; median distance 1.24 ATR; nearer than 1 ATR 38; rides without a target made +0 pips
- H4 Y1: had a target 14/16, reached 9, second reached 3, break-even exits (P3) 4; median distance 2.33 ATR; nearer than 1 ATR 3; rides without a target made +1,083 pips
- H4 Y2: had a target 20/20, reached 12, second reached 8, break-even exits (P3) 5; median distance 1.34 ATR; nearer than 1 ATR 7; rides without a target made +0 pips

## What the pictures show (opened by the AI; no separate checker)
- Some levels are where a person might take profit (H1 short, 2023-09-01: the spike down filled 145.17 and reversed sharply; the low was about 144.4).
- Many are too near: hit within the first bar or so (e.g. H1 9/11 short, H1 9/6 long). A person would probably skip such a place or not enter.
- Some are far or never reached (H4 2023-01 long, 135.58), and some are very old (an Oct 2022 high used in Sep 2023).
- Strong new highs (March-April 2022): no level, so nothing changes (H4 +1,142 pips ride, H1 +337). Where a level exists, a big ride is cut early (H4 9/2022: +813 becomes +488 with half).

## Defects
1. The control R is biased in its favour (see Verdict).
2. Only highs/lows since 2022-02 are known; older daily highs (e.g. around 2015) are missing, so 'no level' in 2022 is partly artificial.
3. 'Nearest' was used, not 'most recent'; weak small highs count the same as major ones; many targets are under 1 ATR.
4. RR 1:2 minimum (material) not applied. Measured move not tested.
5. Limit fills assume the minute high/low is enough (no margin). No swap.
6. H4 has 16-20 rides a year; a few rides decide the totals.
7. Pictures: the shading is the uncut two-year ride, labels use the per-year rides.
