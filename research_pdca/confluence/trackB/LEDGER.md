# Track B ledger (append only). Development data 2015-2023 only; 2024 and later never loaded.

Data is not clean: 2022-23 was seen by earlier studies; parts of 2024-26 were seen in studies of other rules; the gotobi effect is known on 2015-23.

| id | config | purpose | n | win / break-even % | B-ALL net 2018-23 % (0.3 / 0.8 / 1.5) | weekly t | results seen before | note |
|---|---|---|---|---|---|---|---|---|
| E0 | design-time data-quality check (copied from DESIGN) | diagnostic | - | - | - | - | n | locked rows of 2024-01-01..05 were read into memory by the designer's first script, no output |
| E1 | FRED rate download, annual means | diagnostic | - | - | - | - | n | design table confirmed to about 0.1; JPY slightly negative instead of 0.0 |
| T1 | leak L1 L2 (40 cuts x 7 pairs x 8 rules), L8, look-ahead sensitivity | leakage | - | - | no real-data performance | - | n | pass after harness fixes, see below |
| T2 | L6 random walk, 10 seeds | leakage | synthetic | - | synthetic | t from -2.19 to +1.97 | n | t<2 in 10/10 (9/10 without financing) |
| T3 | L7 planted drift 0.15 and 0.05 sigma/day | leakage | synthetic | - | synthetic | +12.15 / +4.72 | n | found |
| R1 | B-ALL, 8 rules, cost 0.3/0.8/1.5, financing base/nocredit/margin2/nofin | primary | 3257 | 45.2 / 43.6 | -4.13 / -4.87 / -5.90 | -0.32 | n | gates fail |
| R2 | single rules B1-B8 (in the same run) | description | see tables | see tables | rule standalone | see tables | n | none can be promoted |
| R3 | HOLD | control | - | - | -5.85 / -5.86 / -5.87 (standalone) | - | n | cost and margin only |
| R4 | SHUF-B first version (daily engine) | control, BUG | - | - | "actual" +42.88 against exact -4.13; percentile 100 | - | y | INVALID: B8 intraday fills and stops were priced at the start of the day (look-ahead inside the control only). Kept in tables_v1_shufbug.txt |
| R5 | SHUF-B fixed: fills shifted by whole weeks and priced at their new time, 500 repeats | bugfix, control | - | - | actual -4.13 at percentile 78.6 (82.6 market-priced on both sides) | - | y | GB4 fails |
| R6 | net pips per position divided by largest holding (was first holding) | bugfix, reporting | 3257 | 45.2 / 43.6 | pips mean -10.70 (was -9.18) | - | y | resized positions inflated pips; equity returns, win, R unchanged |
| R7 | every signal one bar older | diagnostic | - | - | -1.05 at 0.3 | -0.08 | y | no delay sensitivity worth noting |

Win and break-even are computed from equity-fraction net per closed position (all 8 rules pooled).

## Deviations from DESIGN.md and interpretations (chosen before any result unless marked)

1. Ledger is this file, not `../LEDGER.csv`; code is in `trackB/`, not `code/`; caches are npz, not parquet; system Python (numpy, pandas), no venv, no numba. Own loader (`tb.py`), not shared with track A.
2. The loader also drops the New York trading day 2024-01-01 (Sunday 2023-12-31 evening UTC).
3. Friday signals execute Sunday 20:00 New York. Read literally, the text gives the Sunday 17:00 open.
4. Weekly rules decide on every Friday date using the latest valid daily bar; size is re-checked weekly. Daily rules re-check size daily.
5. Bars: indicators from bid, returns and marks from mid. H4 bars need 120 minutes. Volatility is EWMA of squared daily returns, at least 60 observations.
6. B5: exit after 10 daily decisions; re-entry allowed after a stop. B6: 1.5 x (60-day daily std x sqrt 5); a repeat signal restarts the 3 days. B7: currency strength = mean of 63-day return / (vol x sqrt 63) over its pairs. B8: trailing stop uses the current ATR and never loosens; an opposite breakout with the daily trend flips.
7. B-ALL scaling is applied to rule returns; the cost of the rescaling itself is not charged (upper bound 0.02% over 2018-23).
8. Rates are the FRED values in `rates.csv` (JPY and AUD are OECD series carried by FRED, not central-bank files).
9. Financing is charged per calendar night on the position held at the previous 17:00 mark. No quote-currency conversion of P&L. No compounding.
10. R = position net / 0.5% of equity (one expected daily standard deviation at full size). No confidence buckets: Track B has no probability model.
11. L1/L2 use 40 cut times shared by all pairs. Harness fixes made before any performance: the comparison allows a shorter calendar only when the extra weekdays have no data before the cut; index guards for the look-ahead sensitivity run. L3, L4, L5 are model tests and do not apply (nothing is fitted).
12. SHUF-B uses one shift per repeat for all rules and pairs; wraps from each rule's first Monday. (Changed after results seen, see R4/R5.)

## Data facts found

All pairs have no data for 2023-07-03..07; AUDJPY also 2022-11-28..12-02 (`leak_results.txt`). Positions were held through these holes.
