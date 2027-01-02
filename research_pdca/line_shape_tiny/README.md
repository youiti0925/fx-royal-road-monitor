# line_shape_tiny: line_shape_small with every slot one more step down. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B build.py, tally.py, lines.py, pics.py; sh run_check.sh (small.py slots() is imported; only the bars differ).
**Sees:** M15 two-touch and H1 swing horizontal lines, M1 double bottom/top at them, neckline break (or return + bounce), M15 state (noagainst only).
**Does not see:** waves, Fibonacci, flip-line requirement, RR >= 2 filter, confirmation-candle size, news, higher-timeframe wall, indicators, other shapes, slanted lines, shape width / height minimum.

## Result in short
- Small version reproduced from the same code path: breakout-mm-all 46 / +88, retest-mm-all 18 / +134.
- Breakout: 236 trades in two years (0.46 per trading day, 2.3 a week); owner wants several a day. Retest: 98 (0.19 a day).
- All 12 variants are net negative in year 1, in year 2 and together. None is positive in all four half-years. Two-year gross (before costs) is also negative in all 12.
- breakout-mm-all: 236, 134W 102L (56.8%), -721 pips (-72,111 yen); random mean -272, p 0.95. retest-mm-all: 98, 53W 45L, -144 pips, p 0.61.
- Best of the 12 both years: retest-mm-noagainst -90 pips. Cells looked at: 108 + 48 half-year cells.
- Cut-off check: 20 random entries (10 breakout, 10 retest) identical (tables/check.txt).

## All numbers
tables/report_lines.txt (plain lines), rows.csv, halves.csv, trades.csv, funnel.csv, bands.csv.

## AI's eye on docs/research/round126 (owner has not judged)
Would a person call it a double bottom/top at a line: yes close_02, 03, 05, 07, 08, 10, 12; small but acceptable 04, 09, 06 (lows only reach the edge of the line's range);
doubtful 01 (tiny pause at the top, target under 1 pip); no 11 (2.5-pip noise, under the line).
week_2022 / week_2023: many single lines close together; 4 + 2 and 3 + 1 entries in the week.

## Defects
1. Still short of the target: 0.46 a day against "several a day".
2. Target too small for the cost: breakout median distance to the measured-move target 3.8 pips against 1.16 cost and 11.4 stop; 56 of 236 targets 2 pips or less, 30 not bigger than the cost.
3. 25 of 236 breakout entries had passed the measured move before entry (no target; held to stop or M15 swing; close_02, 09).
4. Late entry: median reward/risk 0.33.
5. Not always quick: 3 breakout-mm and 19 breakout-hold trades lasted over 24 h. Stops 3 to 69 pips. No news or time-of-day filter (close_11 is 05:00 JST on a Saturday, Friday close hours).
6. About 109 bands alive at once, median width 0 (single line), widest 20.6 M15 ATR (chain linking). line_turn / watch_lines line defects inherited.
