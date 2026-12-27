# Shape D (the unchanged 2024 shape) on USDJPY from 2025-07-01. Experiment; `study_gate.py` not passed

Rules: `PREREG.md` + `PREREG_ADDENDUM.md` (committed 19d0520 before this result). D run once. Permission: M263.
Reading for every number: 1-minute delay, +0.5 pip, swap excluded. Yen = 10,000 units (1 pip = 100 yen).

## New period: entries 2025-07-01..2026-12-18
| | D (not changed) | A X2 (changed; from the first run, not re-run) |
|---|---|---|
| entries (per week) | 64 (0.84) | 60 (0.78) |
| wins / losses | 52 / 12 | 21 / 39 |
| win rate | 81.2% (distances alone give 81.3%) | 35.0% |
| pips | +17.2 | -1,766.9 |
| yen | +1,724 | -176,690 |
| worst single loss, pips | -211.2 | -276.8 |
| max drawdown, pips | 249.0 | 1,788.3 |
| longs n / pips | 39 / +188.1 | 36 / -262.7 |
| shorts n / pips | 25 / -170.9 | 24 / -1,504.2 |
| random mean / p (1,000 draws, seed 3) | -502 / .044 | -990 / .887 |
| confirm_2024 criteria (pips > 0 and p <= .05) | PASS (barely) | FAIL |

D: no unresolved trades; without the best 5, -170 pips; random 95th percentile -9. The owner's count target for big
waves is 1 a week (M202).

## Earlier periods (existing tables only)
| period | shape | entries | W / L | win % | pips | yen | worst | max DD | long n / pips | short n / pips | random mean / p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2022-02-11..2023-01-31 | D | 56 | 50/6 | 89.3 | +765.8 | +76,579 | -30.3 | 30.5 | 44 / +486.5 | 12 / +279.3 | +99 / .000 |
| | changed | 52 | 30/22 | 57.7 | +1,148.7 | +114,870 | -202.8 | 566.9 | 39 / +965.4 | 13 / +183.3 | +565 / .003 |
| 2023-02-01..2024-01-31 | D | 78 | 71/7 | 91.0 | +810.8 | +81,079 | -83.8 | 83.8 | 66 / +519.6 | 12 / +291.2 | -382 / .000 |
| | changed | 70 | 42/28 | 60.0 | +920.4 | +92,040 | -318.4 | 809.1 | 58 / +624.2 | 12 / +296.2 | +883 / .435 |
| 2024-02-01..2025-06-30 | D | 75 | 63/12 | 84.0 | +544.2 | +54,419 | -147.3 | 169.8 | 31 / +179.7 | 44 / +364.5 | -554 / .000 |
| | changed | not computed | | | | | | | | | |
| 2025-07-01..2026-12-18 | D | 64 | 52/12 | 81.2 | +17.2 | +1,724 | -211.2 | 249.0 | 39 / +188.1 | 25 / -170.9 | -502 / .044 |
| | changed | 60 | 21/39 | 35.0 | -1,766.9 | -176,690 | -276.8 | 1,788.3 | 36 / -263 | 24 / -1,504 | -990 / .887 |

- 2022-02..2024-01 are the years both shapes were chosen on; they are not tests.
- Sources: D 2022-24 = `clean_v2/tables` old X0 (same entries as own.py), changed = v2 X2; D 2024-25 = `confirm_2024/tables`.
- D pips per trade by period: 13.7, 10.4, 7.3, 0.3.

## Reading (rule written in the addendum)
D wins and A loses, so the addendum reads A's loss as caused by the changes. D itself is about break-even here
(+17 pips in 17.6 months), so D has also weakened; this run does not show why.

## Data holes
- New period: no bars 2025-07-14..07-25 and **2026-05-04..08-07 (70 weekdays)**; about 302 of 384 weekdays present.
  No D trade was held across either hole. The worst D loss (-211) was entered 2026-08-10, the first Monday after the
  long hole; I did not check how much the hole affected that wave. Warm-up holes are listed in `README.md`.
- 2024-02..2025-06 also has holes (2024-08 one week, 2024-12-13..2025-01-12, 2025-06-20..27).

## What was touched
`code/run_D.py` executes `confirm_2024/code/confirm.py` with these lines replaced in memory (no file edited, own.py
unchanged): `HERE` (output folder); the `already counted once` assert; the `own.CUT` / `own.YEARS` line; the year
list, month cut and max-date assert in `load_new`; the shape loop (twin not computed on the new period); the `cuts`
list (report segments only); the four output file names. `sys.argv` is set to `new`.

Proof (`run_D.py repro`, 2024-02-01..2025-06-30): 75 trades, +544.2; `tables/D_repro_{summary,random,trades,losses}.csv`
are byte-identical to `confirm_2024/tables`. Then `run_D.py run` once. Tables: `tables/D_*.csv`, `D_run_output.txt`.

No independent check, no charts, no other shape, exit or filter on the new period.
