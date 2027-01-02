# sma_ride: ride on the moving average only, on / off / the other way. EXPERIMENT, study_gate not passed
USDJPY, 2022-02-11..2024-01-31 (used many times; nothing here confirms anything). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
**Sees:** bar close, SMA20, SMA75 (C: its slope; +box: a known H4 box). **Does not see:** lines, wave shape, higher frames (except the box), news, time of day, swap. No stop, no target.

## Numbers (18 rows x 2 years = 36 cells; every cell, one line each: tables/rows.md, CSV rows.csv)
- Pips positive: 20 of 36. Positive in both years: 6 of 18 rows (B M15, B+box M15, B H4, B+box H4, C H4, C+box H4).
- Beats buy-and-hold: 5 of 36, all year 1. Year 2: none (hold +1688).
- Beats random flips at p<0.05: 3 of 36 (chance: about 1.8), all year 1; p<0.01: 0. Year 2: 0.
- Win rate 20.9% to 62.5%. Without the 10 largest rides every one of the 36 cells is negative.

## Rows without the box (rides, W-L, win rate, pips, yen at 10,000 units)
- A M15 Y1: 2925, 662-2263, 22.6%, -1403, -140,310 / Y2: 3031, 634-2397, 20.9%, -4924, -492,370
- B M15 Y1: 395, 133-262, 33.7%, +869, +86,910 / Y2: 377, 134-243, 35.5%, +1430, +143,030
- C M15 Y1: 2048, 525-1523, 25.6%, +370, +37,030 / Y2: 2082, 503-1579, 24.2%, -2191, -219,090
- A H1 Y1: 672, 166-506, 24.7%, +2167, +216,660 / Y2: 677, 163-514, 24.1%, +56, +5,610
- B H1 Y1: 93, 35-58, 37.6%, -224, -22,370 / Y2: 102, 36-66, 35.3%, -341, -34,140
- C H1 Y1: 468, 124-344, 26.5%, +171, +17,090 / Y2: 489, 143-346, 29.2%, -322, -32,240
- A H4 Y1: 154, 33-121, 21.4%, -52, -5,190 / Y2: 174, 41-133, 23.6%, -435, -43,500
- B H4 Y1: 17, 10-7, 58.8%, +3083, +308,340 / Y2: 22, 7-15, 31.8%, +93, +9,320
- C H4 Y1: 98, 29-69, 29.6%, +1417, +141,740 / Y2: 117, 37-80, 31.6%, +720, +72,000

## Where money is made and lost
- Made in a few long rides, lost in many short ones. A H1: median winner held about 20 h, median loser 2 h.
  A H1 Y1: 672 rides +2167; top 10 = +3313, the other 662 = -1146.
- Cost: about 1.3 pips a ride. A M15: about 2,900-3,000 rides a year, cost 3847 / 4080 pips (Y1 before cost +2444, after -1403; Y2 already -843 before cost).
- Owner's theory "lose in back-and-forth, win in waves":
  - Short-ride losses vs long-ride wins fits it in shape, but that shape comes with any follow-the-average rule.
  - Known-box time (about 10% of the time) does NOT show it: rows without the filter made money inside the box in 10 of 18 cells, lost in 8.
  - Stepping off in known boxes helped 8 of 18 cells, hurt 10.
  - The box is known late (range_fix: often after half or more of it), so this is a weak test. The hindsight box stretches were not counted.
- Pictures (one window each, not evidence): A H1 wave 3 weeks: 35 rides inside, +127 pips, while price rose several yen.
  A H1 back-and-forth: 35 rides, -231. B H4 rode through both (one -39 flip in the box window).

## What the numbers do and do not show
- Do show: counted exactly as asked, "20 vs price" (A) flips very often and is eaten by cost on M15; the slower cross (B) flips far less.
- Do not show: that any row works. Year 1 was one huge rise and fall; year 2 results are smaller and none beats random or hold.
  B H4 is 17 and 22 rides: far too few. The 36 cells overlap heavily.
- Random comparison is always in the market; C and +box rows are not, so their p is not like for like.
- Max drawdown is minute-by-minute, open rides included (hold: 2467 Y1, 1162 Y2; rows: 599 to 5199).
- Swap is not counted (a long earns, a short pays; matters most for hold and long H4 rides).

## Checks / not checked
- code/check.py: separate plain loop over bars reproduces rides and pips of all 36 cells (0 mismatches; PREREG addendum).
  It shares the bar builder, data loader and box list. Random draws, box split, drawdown not independently rechecked. No separate reviewer.

## Files
- tables/rows.md, rows.csv (all columns: avg win/loss, cost, before cost, worst, drawdown, per week/day, top 10, box split, hold, random)
- tables/months.csv, hold.csv, rides.csv.gz
- docs/research/round108/contact_sheet.png (+ A_H1_wave/box.png, B_H4_wave/box.png)
- Run (code/): python -B pics.py; python -B count.py; python -B check.py
