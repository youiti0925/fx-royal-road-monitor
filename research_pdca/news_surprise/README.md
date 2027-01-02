# News surprise vs forecast, USDJPY 2022-02-11..2024-01-31 (experiment; another trader's method, not the royal road)

Rules: `PLAN.md` (written before any outcome). Sources: `SOURCES.md`. Yardstick: 1,100 pips a month.
`study_gate.py` not passed, no picture approved.

**26 cells, 10 flagged (about 6.5 expected with no edge), strict 2 (both the 30-minute move, which starts before the news).**

## Data
- Actual + forecast for CPI m/m, core m/m, CPI y/y, payrolls, unemployment, ISM x2, retail x2, FOMC rate (third-party scrape of
  Forex Factory). Not obtained: core CPI y/y.
- Actuals vs ALFRED first print: 175/175 equal. CPI/jobs/retail days: all equal ALFRED. Forecasts: only 3 releases spot-checked.
- 142 releases 2022-01..2024-01; 3 have no prices (2023-07-03, 07-06, 07-07). FOMC had a surprise in 1 of 16 window meetings.

## Results (y1 / y2)
| test | surprise | comparison |
|---|---|---|
| S1 30 min hit | 80% / 76%, +1889 / +1336 pips | unconditional 49-51% |
| S1 rest of day (from min 31) | 43% / 53% | price proxy 50% / 57% |
| S1 1 day | 57% / 51%, +194 / +231 | price proxy 68% / 63%, +1122 / +1127 |
| S1 3 days | +1014 / -2071 | proxy +2094 / -202 |
| S1 5 days | +1792 / -1961 | proxy +4228 / +624 |
| S2 1d, stop p0, pips/month | 63 / 26 (44), DD 225 | proxy, same events 83 / 43 (63), DD 330 |
| S2 3d, stop p0 | 68 / -15 (26), DD 403 | proxy 73 / 28 (50) |
| S2 5d, stop p0 | 111 / -5 (52), DD 523 | proxy 166 / 39 (102) |
| S2 1d / 3d / 5d, time exit | 29 / -32 / -2 (both years) | DD 847 / 2386 / 2610 |
| S3 disagreement, surprise side wins 1d | 22% / 25%, -464 / -448 (n 9 / 12) | 3d: -540 / -935 |
| S4 surprise + 20-day rule, pips/month | 51 / 58 (55), DD 813; random p .75 / .37 | price rule alone 311 / 125 (217), DD 858 |
| S4 surprise alone | 30 / 77 (54), DD 1113 | proxy bias 89 / 50 (69); proxy + rule 125 / 40 (82) |

## Weak points
- Composite sign (equal votes) is an AI assumption. Payrolls/unemployment conflicts give "no signal" (10 of 23).
- Proxy enters at minute 31, surprise trades at minute 5 (as specified); S1 from minute 31 is the like-for-like comparison.
- S2 win rates with stop are 16-47%; several cells are negative in a year without their best trade (`tables/results.csv`).
- Trades overlap; closed-trade drawdown only. Same two years already used by earlier work; no independent check.

## Untested
Core y/y; FOMC statement / dot plot vs expectation; PPI, JOLTS, ADP; value vs previous months and Fed phase; how he weighs
conflicting releases; stock/yen side; chart places and patterns; partial exits.

## Part 0: weekdays with < 600 bars (UTC date; `tables/gap_days.csv`)
2023-07-03, 04, 05, 06, 07 (0 bars; FXCM week 27 file is header only, so the archive does not have it);
2023-12-25 (8 bars), 2024-01-01 (0): holidays.

Run: `code/gap.py`, `build.py`, `check_actuals.py`, `run.py`. Tables: `results.csv`, `flags.csv`, `trades.csv`, `signs.csv`.
