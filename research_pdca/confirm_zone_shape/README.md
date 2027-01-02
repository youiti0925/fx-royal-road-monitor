# confirm_zone_shape: one-time check on 2024-02-01 .. 2025-06-30. 実験 (study gate not passed, not the royal-road verification)
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md (not changed). Run once.

## Result of the primary Z1: FAIL (condition 1 met; 2, 3, 4 not met)
Z1 (H4 R3x wave, M5 double at 50-61.8, E2a, RC+N): 35 trades, 9 wins, 26 losses (25.7%), +92.1 pips (+9,210 yen at 10,000 units), average win 34.4 / loss -8.4,
largest loss -22.1, median -5.1, 0.51 a week (targets: big about 1 a week, small several a day). Quarters: -14.2, +190.3, +8.4, -52.2, -34.9, -5.3.
Without 5 largest -207.6. Random mean +46.9 / 95th +390.5 / p 0.367. Halves +184.5 (11 trades) / -92.4 (24). Without best day (2024-05-16, +157.9) -65.8.

Secondary (decide nothing): Z2 (exit RC) 31 trades, 13W 18L, -31.3 pips, p 0.762. Z3 (entry E2) 18 trades, 5W 13L, +98.4 pips, p 0.419.
Side rows (other depths, R2x): tables/report_lines.txt. They decide nothing.

## Sees / does not see
Sees: H4 wave direction and retracement depth, M5 double bottom/top and neckline. Does not see: horizontal lines, slanted lines, daily frame, news / intervention, time of day.

## Old-period reproduction (before the new run; tables/oldcheck.txt)
Window 2022-02-11..2024-01-31: every trade row of zone_shape identical for R3x/R2x x E2a/E2, and every band/year cell incl. random mean / 95th / p.
R3x E2a zone 59 / +854, E2 zone 28 / +796, E2a all bands 626 / +501.

## Changed lines (rule code imported, no file edited)
1. code/common.py Env.__init__ replaces zs.Env.__init__: world from a period-parameter cache, H4/H1 wave bars for the window (scene4 load_bars source), ends for the window, date asserts.
2. Loaders: confirm_line_shape/code/period.py (minutes, build, ends), unchanged; cache directory set to /dev/shm/confirm_zs.
3. Z2 only: zs.trade is wrapped so the one argument "RC+N" becomes "RC" (not a data line; needed for the PREREG's Z2).
4. Pictures: zs_pics.picture source with the title tag 【実験】 -> 【実験・確かめ】.
5. code/run.py, report.py, check.py write the tables (not zs.main / zs_check). E1 and the old-band split were not run (not in this PREREG).
Definitions the PREREG left open were written in ASSUMPTIONS.csv before the new run.

## Data holes
29 weekdays missing (2024-08-26..30, 2024-12-16..2025-01-10, 2025-06-23..26); nothing filled. Z1: no trade, shape or wave (start to entry) spans a hole.
All-band R3x E2a: no trade spans; 45 of 449 waves do. R2x E2a all bands: 1 trade spans, 40 waves do.

## Cut-off check (tables/check.txt)
20 random new-period trades (from the four RC+N lists) rebuilt without later data (shape, wave, depth, exit): 0 mismatches.

## Pictures (docs/research/round144/confirm_zone_1..8.png; every 4th of 35). AI's eye; owner has not judged
Pullback buy / rally sell: yes 3, 8; arguable 1, 4, 5, 6; no 2, 7. Results: 2 wins (5, 8), 6 losses.
2: the "wave" is the 2024-05-02 intervention crash. 7: price had already gone to about 83% of the wave (wick) before coming back into the zone.

## Defects
1. Few trades; the total is one trade (+157.9). Without it, negative.
2. A shape counts as "in the zone" even if price went deeper before it (picture 7); only H4 body closes void a wave.
3. Intervention spikes are measured as waves (picture 2).
4. Planned losses of 1-4 pips are near the cost; real losses are larger (exit on close, next open): picture 4 planned -8, lost -17.2.
5. This period was used twice before for another shape; it is not fresh.
6. Inherited from zone_shape: R3x, the exits and one-trade-per-wave are AI assumptions.
