# range_fix3: recogniser E2 (low and long band) and "price is not going anywhere" measures
Recognition and pictures only; no trade outcomes; study_gate not passed. USDJPY bid 2022-02-11..2024-01-31; holdout/old files not opened. No separate checker.
Sees: closes, highs, lows, ATR14, small turns, SMA20/75 (measures only). Does not see: lines, order of swings, news.
Run (code/): run.py, pics.py, verdicts.py. range_fix2 imported read-only. Pictures: docs/research/round110/ (e2_h4_01..03, e2_d_01, c_h4_1..2).

## Designer's claim (tables/claim_check.csv)
H4 whole E boxes: height <=6, crossings >=6, |drift| <=0.25 keeps 11/11 RANGE and rejects 14/14 NOT. Correct.
Daily D1 (RANGE) fails: crossings 5. Margins are tiny (ASSUMPTIONS.csv). Fitted in-sample.

## E2 (counts.csv, boxes.csv, lateness.csv, verdicts.csv)
- H4 13 boxes, 22% of bars inside (7.5% after known). Daily 1 box.
- Designer-AI eye: H4 range 7 / unclear 5 / not 1. Daily unclear 1.
- Lateness H4: median 70% of life over when known (E 69%); bars after known median 15 (E 14.5), quartiles 9..25. Daily: 96%, 0 bars.
- My 11 RANGE E boxes: 8 covered >=74% in hindsight, E6 / E13 / E18 not at all (my_ranges_coverage.csv).
- Without the start rule F5: 27 boxes, covers all 11 (without_start_rule.csv). Those 27 were not pictured or judged.

## Immediate measures (immediate_summary.csv, immediate_per_box.csv)
None separates RANGE from NOT. Best: N=20 net/path, box median 0.15 vs 0.24, but 13 of 14 NOT fall inside the RANGE min..max.
N=40 ratio 0.12 vs 0.17, height 6.4 vs 7.2 ATR; SMA20 and 20/75 cross counts overlap. Versus clear trends N=20 is better, still overlapping.
On the strip the ratio band is also dark in large two-way swings (2023-02..04).

## Sideways stretches E2 misses (read by eye; dates approximate) - missed_stretches.csv
04-29..05-05, 06-09..06-16, 07-14..07-21, 08-24..08-31, 09-26..10-07, 11-24..12-01 (2022); 01-05..01-12, 02-27..03-08, 05-03..05-11,
10-13..10-25, 11-27..12-05, 12-18..12-27 (2023). All 0% covered. Largest: 2022-09-26..10-07 and 2023-10-13..10-25.
