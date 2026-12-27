# line_shape_small: LS / LS2 with every timeframe one step down. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B build.py, tally.py, check.py, lines.py, pics.py (no rule is rewritten: small.py puts H1 / H4 / M5 bars into the LS code's H4 / daily / M15 slots).
**Sees:** H1 two-touch and H4 swing horizontal lines, M5 double bottom/top at them, neckline break (or return + bounce), H1 state (noagainst only).
**Does not see:** waves, Fibonacci, flip-line requirement, RR >= 2 filter, confirmation-candle size, news, D1/W1 wall, indicators, other shapes, slanted lines, shape width / height minimum.

## Result in short
- Big version reproduced through the same slot function: LS-all-tp 12 / 9W3L / +69, LS-all-hold 12 / -923, LS-retest-mm 7 / 5W2L / +86; funnel 4944 -> 915 -> 56 -> 53 -> 22 -> 12 as before.
- Small breakout: 44-46 trades in two years = 0.09 per trading day (0.45 per week). Owner target: several a day. Retest: 17-18 trades.
- Funnel (tables/funnel.csv): 15043 M5 mark triples -> 2934 double shapes -> 204 at a band -> 201 correct side -> 86 broke the neckline -> 47 signals -> 18 retest signals.
- breakout-mm-all: 46, 30W 16L, net +88 pips (+8,848 yen), gross +146, costs 58; year1 -114, year2 +202; random p 0.40.
- breakout-q7-all +159 (p 0.27); breakout-hold-all -51 (p 0.56); breakout-tp-all +124 (p 0.21).
- retest-q7-all: 17, 9W 8L, +517 (p 0.011), but year1 -80 / year2 +596, -78 without the 5 largest, buys +617 / sells -100. One of 108 cells.
- Cut-off check: 20 random entries (10 breakout, 10 retest) identical.

## AI's eye on docs/research/round125 (owner has not judged)
A person would likely call it a double bottom/top at a line: close_01 (small), 03, 04, 05, 08, 11, 12. Small but acceptable: 07.
Doubtful or not: 02 (tops 2 bars apart), 06 (one-bar spike as first bottom), 09 (small dip in a noisy range), 10 (first bottom is a news spike bar).
Strips: 2022-06-01..10 one sell under a visible line (on H1 it looks like a second push to the high); 2022-06-11..30 two empty strips; 2023-06-01..10 three entries, not visible as doubles on H1;
2023-06-11..20 one buy off a news spike; 2023-06-21..30 empty.

## Defects
1. Still far too few: 0.09 a day against "several a day". Band condition removes 93% of shapes (2934 -> 204), the neckline rule more than half of the rest.
2. Entry is late: median reward/risk of the measured move 0.30; median stop 28 pips against a median target of about 8 pips; 13 of 40 targets are 5 pips or less.
3. 6 of 46 breakout-mm trades had the measured move passed before entry: no target, held to stop or H1 swing (close_02 held over a weekend).
4. Not always quick: median hold 0.8 h for breakout-mm but 13 h for the hold exit; 5 breakout-mm trades lasted over 24 h.
5. Stops from 8 to 153 pips (spikes make the "M5 shape" large). No news filter, no minimum width (close_02, 06).
6. The H1 swing exit can end a trade minutes after entry (close_12).
7. About 46 bands alive at once, median width 0 (single line), widest 5.9 H1 ATR (chain linking). All line_turn / watch_lines line defects inherited.
8. The owner's example of the small version ("1 h waves, 1 min entries") is lower than what was built here (ASSUMPTIONS V01).

## All numbers (tables/report_lines.txt; 10,000 units)

### breakout-hold-all
- year1: 16 trades, 3W 13L (18.8%), net -162 pips (gross -139, costs 23), -16,184 yen, avg win 75.6 / loss -29.9, median stop 24.2, median RR nan, 0.063/day 0.31/week, without top5 -355, buys 7 1W6L -146, sells 9 2W7L -16, random mean -72 p95 +587 p 0.578
- year2: 28 trades, 8W 20L (28.6%), net +111 pips (gross +142, costs 31), +11,104 yen, avg win 81.2 / loss -26.9, median stop 31.5, median RR nan, 0.109/day 0.55/week, without top5 -452, buys 16 6W10L +288, sells 12 2W10L -177, random mean +119 p95 +914 p 0.525
- both: 44 trades, 11W 33L (25.0%), net -51 pips (gross +3, costs 54), -5,080 yen, avg win 79.6 / loss -28.1, median stop 30.0, median RR nan, 0.086/day 0.43/week, without top5 -706, buys 23 7W16L +142, sells 21 4W17L -192, random mean +48 p95 +1021 p 0.559

### breakout-tp-all
- year1: 16 trades, 9W 7L (56.2%), net -122 pips (gross -97, costs 24), -12,171 yen, avg win 5.9 / loss -25.0, median stop 24.2, median RR 0.25, 0.063/day 0.31/week, without top5 -165, buys 7 4W3L -74, sells 9 5W4L -48, random mean -25 p95 +162 p 0.822
- year2: 30 trades, 23W 7L (76.7%), net +246 pips (gross +279, costs 33), +24,563 yen, avg win 16.5 / loss -19.2, median stop 30.0, median RR 0.36, 0.117/day 0.59/week, without top5 +16, buys 16 14W2L +236, sells 14 9W5L +10, random mean -18 p95 +293 p 0.081
- both: 46 trades, 32W 14L (69.6%), net +124 pips (gross +182, costs 58), +12,393 yen, avg win 13.6 / loss -22.1, median stop 27.9, median RR 0.33, 0.09/day 0.45/week, without top5 -106, buys 23 18W5L +161, sells 23 14W9L -37, random mean -43 p95 +314 p 0.208

### breakout-mm-all
- year1: 16 trades, 9W 7L (56.2%), net -114 pips (gross -89, costs 24), -11,361 yen, avg win 6.8 / loss -25.0, median stop 24.2, median RR 0.27, 0.063/day 0.31/week, without top5 -165, buys 7 4W3L -74, sells 9 5W4L -39, random mean -24 p95 +190 p 0.803
- year2: 30 trades, 21W 9L (70.0%), net +202 pips (gross +235, costs 33), +20,209 yen, avg win 19.4 / loss -22.7, median stop 30.0, median RR 0.38, 0.117/day 0.59/week, without top5 -71, buys 16 12W4L +187, sells 14 9W5L +15, random mean +35 p95 +496 p 0.304
- both: 46 trades, 30W 16L (65.2%), net +88 pips (gross +146, costs 58), +8,848 yen, avg win 15.6 / loss -23.7, median stop 27.9, median RR 0.3, 0.09/day 0.45/week, without top5 -184, buys 23 16W7L +113, sells 23 14W9L -25, random mean +11 p95 +563 p 0.399

### breakout-q7-all
- year1: 16 trades, 5W 11L (31.2%), net -185 pips (gross -161, costs 24), -18,463 yen, avg win 22.4 / loss -26.9, median stop 24.2, median RR 1.87, 0.063/day 0.31/week, without top5 -296, buys 7 2W5L -127, sells 9 3W6L -58, random mean -28 p95 +327 p 0.812
- year2: 29 trades, 14W 15L (48.3%), net +344 pips (gross +376, costs 32), +34,397 yen, avg win 50.7 / loss -24.4, median stop 30.3, median RR 1.61, 0.113/day 0.57/week, without top5 -161, buys 16 11W5L +520, sells 13 3W10L -176, random mean -14 p95 +449 p 0.105
- both: 45 trades, 19W 26L (42.2%), net +159 pips (gross +215, costs 56), +15,934 yen, avg win 43.2 / loss -25.5, median stop 29.6, median RR 1.8, 0.088/day 0.44/week, without top5 -345, buys 23 13W10L +393, sells 22 6W16L -234, random mean -42 p95 +551 p 0.271

### breakout-hold-noagainst
- year1: 13 trades, 3W 10L (23.1%), net -81 pips (gross -62, costs 19), -8,083 yen, avg win 75.6 / loss -30.8, median stop 25.0, median RR nan, 0.051/day 0.26/week, without top5 -274, buys 6 1W5L -125, sells 7 2W5L +44, random mean -50 p95 +564 p 0.534
- year2: 23 trades, 7W 16L (30.4%), net +112 pips (gross +139, costs 26), +11,242 yen, avg win 83.8 / loss -29.6, median stop 33.3, median RR nan, 0.09/day 0.45/week, without top5 -427, buys 15 5W10L +225, sells 8 2W6L -113, random mean +122 p95 +803 p 0.511
- both: 36 trades, 10W 26L (27.8%), net +32 pips (gross +77, costs 45), +3,159 yen, avg win 81.4 / loss -30.1, median stop 30.8, median RR nan, 0.071/day 0.35/week, without top5 -624, buys 21 6W15L +100, sells 15 4W11L -69, random mean +72 p95 +986 p 0.528

### breakout-tp-noagainst
- year1: 13 trades, 6W 7L (46.2%), net -136 pips (gross -115, costs 20), -13,561 yen, avg win 6.6 / loss -25.0, median stop 25.0, median RR 0.24, 0.051/day 0.26/week, without top5 -174, buys 6 3W3L -79, sells 7 3W4L -56, random mean -25 p95 +159 p 0.862
- year2: 24 trades, 20W 4L (83.3%), net +193 pips (gross +220, costs 27), +19,259 yen, avg win 13.5 / loss -19.4, median stop 31.8, median RR 0.33, 0.094/day 0.47/week, without top5 +33, buys 15 13W2L +150, sells 9 7W2L +43, random mean -16 p95 +214 p 0.067
- both: 37 trades, 26W 11L (70.3%), net +57 pips (gross +104, costs 47), +5,699 yen, avg win 11.9 / loss -23.0, median stop 30.3, median RR 0.29, 0.073/day 0.36/week, without top5 -105, buys 21 16W5L +71, sells 16 10W6L -14, random mean -41 p95 +263 p 0.293

### breakout-mm-noagainst
- year1: 13 trades, 6W 7L (46.2%), net -128 pips (gross -107, costs 20), -12,751 yen, avg win 8.0 / loss -25.0, median stop 25.0, median RR 0.26, 0.051/day 0.26/week, without top5 -174, buys 6 3W3L -79, sells 7 3W4L -48, random mean -13 p95 +199 p 0.859
- year2: 24 trades, 18W 6L (75.0%), net +168 pips (gross +195, costs 27), +16,774 yen, avg win 17.5 / loss -24.5, median stop 31.8, median RR 0.31, 0.094/day 0.47/week, without top5 -55, buys 15 11W4L +125, sells 9 7W2L +43, random mean +18 p95 +384 p 0.277
- both: 37 trades, 24W 13L (64.9%), net +40 pips (gross +88, costs 47), +4,024 yen, avg win 15.1 / loss -24.8, median stop 30.3, median RR 0.29, 0.073/day 0.36/week, without top5 -187, buys 21 14W7L +46, sells 16 10W6L -5, random mean +5 p95 +437 p 0.441

### breakout-q7-noagainst
- year1: 13 trades, 5W 8L (38.5%), net -104 pips (gross -84, costs 20), -10,363 yen, avg win 22.4 / loss -26.9, median stop 25.0, median RR 1.94, 0.051/day 0.26/week, without top5 -215, buys 6 2W4L -106, sells 7 3W4L +2, random mean -24 p95 +203 p 0.743
- year2: 24 trades, 12W 12L (50.0%), net +305 pips (gross +332, costs 27), +30,537 yen, avg win 51.7 / loss -26.2, median stop 31.8, median RR 1.75, 0.094/day 0.47/week, without top5 -179, buys 15 10W5L +435, sells 9 2W7L -129, random mean -6 p95 +415 p 0.105
- both: 37 trades, 17W 20L (45.9%), net +202 pips (gross +249, costs 47), +20,174 yen, avg win 43.1 / loss -26.5, median stop 30.3, median RR 1.89, 0.073/day 0.36/week, without top5 -283, buys 21 12W9L +329, sells 16 5W11L -127, random mean -30 p95 +454 p 0.198

### retest-mm-all
- year1: 6 trades, 3W 3L (50.0%), net -22 pips (gross -13, costs 9), -2,196 yen, avg win 9.4 / loss -16.7, median stop 17.1, median RR 0.6, 0.024/day 0.12/week, without top5 -21, buys 3 2W1L +2, sells 3 1W2L -24, random mean -10 p95 +53 p 0.644
- year2: 12 trades, 10W 2L (83.3%), net +156 pips (gross +171, costs 14), +15,641 yen, avg win 19.4 / loss -19.0, median stop 24.5, median RR 0.56, 0.047/day 0.23/week, without top5 +7, buys 6 6W0L +152, sells 6 4W2L +5, random mean -7 p95 +158 p 0.053
- both: 18 trades, 13W 5L (72.2%), net +134 pips (gross +158, costs 23), +13,445 yen, avg win 17.1 / loss -17.6, median stop 19.7, median RR 0.56, 0.035/day 0.18/week, without top5 -15, buys 9 8W1L +154, sells 9 5W4L -19, random mean -17 p95 +159 p 0.07

### retest-q7-all
- year1: 6 trades, 1W 5L (16.7%), net -80 pips (gross -72, costs 8), -7,964 yen, avg win 8.0 / loss -17.5, median stop 17.1, median RR 2.34, 0.024/day 0.12/week, without top5 -21, buys 3 1W2L -24, sells 3 0W3L -56, random mean -15 p95 +101 p 0.838
- year2: 11 trades, 8W 3L (72.7%), net +596 pips (gross +609, costs 12), +59,636 yen, avg win 82.2 / loss -20.3, median stop 24.6, median RR 2.44, 0.043/day 0.21/week, without top5 +1, buys 6 6W0L +641, sells 5 2W3L -44, random mean +23 p95 +345 p 0.003
- both: 17 trades, 9W 8L (52.9%), net +517 pips (gross +537, costs 20), +51,672 yen, avg win 73.9 / loss -18.6, median stop 20.7, median RR 2.44, 0.033/day 0.17/week, without top5 -78, buys 9 7W2L +617, sells 8 2W6L -100, random mean +8 p95 +361 p 0.011

### retest-mm-noagainst
- year1: 4 trades, 1W 3L (25.0%), net -42 pips (gross -36, costs 6), -4,206 yen, avg win 8.0 / loss -16.7, median stop 15.5, median RR 0.65, 0.016/day 0.08/week, without top5 +0, buys 2 1W1L -6, sells 2 0W2L -36, random mean -5 p95 +38 p 0.932
- year2: 9 trades, 9W 0L (100.0%), net +189 pips (gross +200, costs 10), +18,950 yen, avg win 21.1 / loss nan, median stop 27.3, median RR 0.58, 0.035/day 0.18/week, without top5 +40, buys 6 6W0L +152, sells 3 3W0L +38, random mean -1 p95 +167 p 0.031
- both: 13 trades, 10W 3L (76.9%), net +147 pips (gross +164, costs 16), +14,744 yen, avg win 19.7 / loss -16.7, median stop 22.5, median RR 0.58, 0.025/day 0.13/week, without top5 -2, buys 8 7W1L +146, sells 5 3W2L +1, random mean -7 p95 +165 p 0.071

### retest-q7-noagainst
- year1: 4 trades, 1W 3L (25.0%), net -42 pips (gross -36, costs 6), -4,206 yen, avg win 8.0 / loss -16.7, median stop 15.5, median RR 2.21, 0.016/day 0.08/week, without top5 +0, buys 2 1W1L -6, sells 2 0W2L -36, random mean -4 p95 +39 p 0.935
- year2: 9 trades, 8W 1L (88.9%), net +634 pips (gross +645, costs 11), +63,435 yen, avg win 82.2 / loss -22.9, median stop 27.3, median RR 2.44, 0.035/day 0.18/week, without top5 +39, buys 6 6W0L +641, sells 3 2W1L -7, random mean +18 p95 +341 p 0.001
- both: 13 trades, 9W 4L (69.2%), net +592 pips (gross +609, costs 17), +59,229 yen, avg win 73.9 / loss -18.2, median stop 22.5, median RR 2.44, 0.025/day 0.13/week, without top5 -3, buys 8 7W1L +635, sells 5 2W3L -43, random mean +13 p95 +328 p 0.002
