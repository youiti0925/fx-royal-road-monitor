# confirm_line_shape: one-time check on 2024-02-01 .. 2025-06-30. 実験 (study gate not passed, not the royal-road verification)
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md (not changed).

## Result: FAIL (all three conditions not met)
Primary C1 (small E1 + RC + N + W): 39 trades, 7 wins, 32 losses (17.9%), -348.8 pips (-34,880 yen at 10,000 units), average win 24.0 / loss -16.2, largest -33.2,
0.11 a day, 0.57 a week (target: several a day), without 5 largest -512.5, random mean -34.2 / 95th +329.8 / p 0.931, halves -96.7 / -252.2.
Side rows (decide nothing): tables/report_lines.txt.

## Sees / does not see
Sees: horizontal bands, two bottoms / tops, swing lows / highs after entry, the neckline (not for E1), the 24 h direction up to the first bottom.
Does not see: slanted lines, other shapes, Fibonacci, news, time of day, higher-timeframe waves.

## Old-period reproduction (before the new run)
Same pipeline, window 2022-02-11..2024-01-31: worlds and signals identical to run_cut2's caches (code/same.py); every trade row of run_cut2 identical for small (1,948) and tiny (12,717)
(code/oldcheck.py): small E1 RC+N+W 56 / +402, small E2 RC+N 47 / +252, tiny E2 RC+N 238 / -517. Big size was not rebuilt (not needed).

## Lines changed from run_cut2 (data window only; trade / run / frame / flow / signals / slots are imported unchanged)
1. own.load(): years and stop month come from the period.
2. scene4 load_bars(): same source; T1 = data end, own = that loader.
3. small.m5_bars(): same source; own = that loader ("5min" -> "1min" for tiny, as tiny.m1_bars does).
4. World: the minute-price lines of ride.World / zt.ZTWorld are copied, because their constructors stop on any other period.
5. small.ends(): T0 / MID_Y / T1 -> lo / mid / hi.
6. rc2.main() copied into code/count.py: loading, the two date asserts, ends(), half-year table -> calendar quarters, file names, only the PREREG rows on the new period,
   and the run_cut comparison block removed (old window is compared in code/oldcheck.py instead).
7. Cache directory: /dev/shm/confirm_ls (the /tmp volume filled during the run; only new_tiny had to be built again, before any count).
8. check.py: run_cut2's with the same period changes, without the E3 branch.

## Run (in code/)
python -B period.py {old|new} {small|tiny}; count.py PERIOD SIZE; oldcheck.py; report.py; pics8.py; check.py SIZE N

## Pictures (docs/research/round136/confirm_line_shape_1..8.png; fixed every 4th of 39): all 8 are losses (the 7 wins did not fall on the rule's numbers)

## Defects
1. Data holes: 29 weekdays missing (2024-08-26..30, 2024-12-16..2025-01-10, 2025-06-23..26). Lines and shapes are built across them.
2. W cuts C1 from 149 trades (-10.3) to 39 (-348.8): the filter that looked good on the old 2 years did the reverse here.
3. E1 is not in the materials (CORE K33 says the opposite). Exits, N, W, F3 are AI assumptions. run_cut2 defects inherited.
4. 9 of 39 trades were ahead by at least the risked amount at some point and still ended as losses.
