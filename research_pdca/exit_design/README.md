# Exit design: 4 stops x 5 targets (experiment, not a study of record)

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. `study_gate.py` not passed. Rules: `PLAN.md`.
Entry = `zone_year2/check/own.py` unchanged (56 + 78). Main reading: 1 min delay, +0.5 pip, R = pips / |fill - stop|.
S1T1 reproduces the known pips (+766 / +811 after the 0.5).

## Total R, year 1 / year 2  (* = positive both years and above random mean both; ** = also p<=.05 both)
| | T1 frozen 20% | T2 extreme | T3 2x stop | T4 half+BE | T5 trail |
|---|---|---|---|---|---|
| S1 frozen | +4.8 / +9.7 ** | +6.2 / +5.6 * | +24.3 / +8.7 * | +8.0 / +6.3 ** | -1.4 / +16.2 |
| S2 pullback low | +1.8 / +15.6 * | -0.8 / +11.4 | -0.4 / +6.8 | +2.7 / -0.5 | -3.0 / +29.6 |
| S3 signal low | +3.3 / +17.8 * | +7.9 / +28.6 | +5.3 / +18.2 * | +1.9 / +2.4 * | -0.5 / +38.8 |
| S4 M15 swing | +9.7 / +1.9 ** | -11.4 / -8.1 | +17.0 / +3.2 * | +5.9 / -4.1 | -2.0 / +4.6 |

- Positive both years 11/20 (luck 4.3, 95% point 10). Good (*) 10/20 (luck 2.3, 95% 7, p .014). Strong (**) 3/20 (luck 0.04).
- T1 is the only target that is good with all 4 stops. S1 is good with T1-T4. T5 is good nowhere. Tight stop + far
  target is not a consistent winner (S2-S4 x T2/T5 are negative in one year, mostly year 1).
- Nothing reaches +35R a year in both years.

## Families (mean of cells, fixed fraction compounding, ordered by exit time)
| family | R y1 / y2 | 1% growth y1 / y2 | 2% growth y1 / y2 | worst DD 1% / 2% |
|---|---|---|---|---|
| T1, all stops | +4.9 / +11.3 | +5 / +12% | +10 / +24% | 8% / 16% |
| S1, T1-T4 | +10.8 / +7.6 | +11 / +7% | +24 / +14% | 14% / 27% |

Sizing as if the stop were >= 10 pips changes these little (`tables/compound.csv`). Smallest stop seen: 1.9 pips.
Up to 5 trades open at once (S1T3); compounding treats them one after another.

## MFE before the stop (no time limit), share reaching 1R / 2R / 3R / 5R, %
| stop | entry y1 | entry y2 | random bar y1 | random bar y2 |
|---|---|---|---|---|
| S1 | 59/48/38/34 | 60/41/36/21 | 56/44/39/35 | 53/36/29/16 |
| S2 | 55/34/29/21 | 53/37/30/18 | 52/39/34/29 | 47/32/23/15 |
| S3 | 52/38/32/20 | 56/42/33/19 | 49/35/27/20 | 46/31/25/18 |
| S4 | 59/45/34/23 | 51/36/28/19 | 51/38/30/25 | 47/32/24/17 |
No-drift, no-cost reference: 50/33/25/17. So a tight stop with a far target has only a thin edge; in year 1 random bars
reach 3R-5R as often or more (S1, S2, S4).

## Limits
- Entry E2 (and T1) were chosen on these same two years, so T1 cells are flattered; the random baseline does not correct
  for that. S1T1 gave +5.7 / +10.4 R here (before this run) and +1.25 R in 17 unseen months.
- One pair, two years, ~130 trades; wide luck range on far-target cells. No trade was open at the data end unless
  `open_at_end` in `tables/cells.csv` says so (all 0).
- Code computes outcomes without `study_gate.require()` (experiment, M243); the repo's gate test may flag it.

Run: `code/run.py` then `code/compound.py`. Tables: `cells.csv` (all metrics, random (a) rebuilt = rand_*, same stop
distance = randd_*, touch = touch_*), `trades.csv`, `mfe.csv`, `chance.csv`, `compound.csv`.
