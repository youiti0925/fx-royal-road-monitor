# Confirmation on USDJPY from 2025-07-01 (experiment; `study_gate.py` not passed)

Rules: `PREREG.md` (committed c9f1a39 before any result). Run once. Permission: M263.

## Result: all FAIL (all lose money)
| shape | verdict | n | /week | win % | pips | pips/month (yardstick 1,100) | worst | max DD | w/o best 5 | long n / pips | short n / pips | random mean | p | shift mean / p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A X2 | FAIL | 60 | 0.78 | 35.0 | -1767 | -100 | -277 | 1788 | -2527 | 36 / -263 | 24 / -1504 | -990 | .887 | - |
| A X1 | FAIL | 60 | 0.78 | 35.0 | -1155 | -66 | -215 | 1196 | -1694 | 36 / -216 | 24 / -940 | -707 | .832 | - |
| B (G x F1, X2) | FAIL | 110 | 1.44 | 40.0 | -1915 | -109 | -215 | 2075 | -2777 | 81 / -587 | 29 / -1328 | -1327 | .776 | - |
| C (R6) | FAIL | 44 | 0.57 | 15.9 | -2178 | -124 | -308 | 2968 | -3713 | 22 / -191 | 22 / -1987 | -444 | .918 | +479 / .992 |

## By quarter, pips (n)
| shape | 2025Q3 | 2025Q4 | 2026Q1 | 2026Q2 | 2026Q3 | 2026Q4 |
|---|---|---|---|---|---|---|
| A X2 | -479 (6) | -117 (18) | -692 (12) | -187 (7) | +23 (4) | -313 (13) |
| A X1 | -298 (6) | -197 (18) | -325 (12) | -188 (7) | +106 (4) | -253 (13) |
| B | -686 (20) | -71 (22) | -428 (18) | -217 (14) | -112 (12) | -402 (24) |
| C | -538 (13) | -165 (5) | -49 (5) | -841 (6) | -283 (5) | -301 (10) |

A/B quarters are by entry time; C quarters are marked to market, n = holdings started.

## Random comparisons (1,000 draws)
- A, B pass rule: random M15 bar with the same direction condition (D and H4 swing states, or F1, plus the wave frame),
  keeping the real trade's stop and target distances (`entry2.evaluate`, seed 3).
- X1: PREREG names no code for X1. I used the same drawn bars with the real trade's stop, near-target and far-target
  distances, half each. Written before the run; the recomputed real X1 trades match `World.exits` trade by trade.
- Reference only, random early bar after the touch (seed 1): A X2 mean -1875, p .019; A X1 -1236, p .129;
  B -1902, p .557.
- C: same number of switches at random times (rand) and own positions shifted in time (shift), `trend.controls`, seed 1.
  Random 95th percentile: A X2 +104, A X1 +61, B -53, C +1648.

## Data
- Last bar 2026-12-18 21:59 UTC. Period used for /week and /month: 2025-07-01..2026-12-18 (76.6 weeks, 17.6 months).
- **Holes:** 2025-07-14..07-25 (10 weekdays) and **2026-05-04..08-07 (70 weekdays)** have no bars. Also no bars
  12-25 and 01-01; short days 12-24, 12-26, 12-31, 01-02.
- About 302 of 384 weekdays are present. Per month of data present (about 13.9) the losses are about 1.27x larger.
  2026Q2 and Q3 are mostly missing.
- Positions and averages run across the holes. C held one position across each: +221 (2025-07), -280 (2026-05..08).
- Warm-up (before the period) also has holes: 2023-07, 2024-08 (1 week), 2024-12-13..2025-01-12, 2025-06-20..27.
- No duplicate minutes. Median spread 0.3 pip. Swap excluded. 1m delay, +0.5 pip.
- A, B max DD is on closed trades; C is marked hourly. One C holding was open at the end (valued at the last price).

## What was touched
Code: `code/confirm.py` (`dev`, then `confirm`). No source file was edited. Replaced in memory only:
- `own.load`: year list 2022..2026 and no 2024-02 cut; `own.CUT`, `own.YEARS` = one period 2025-07-01..2026-12-19.
- `exit_chart/code/run.py`: `assert D.m.t.max() < pd.Timestamp("2024-02-01")` -> `< own.CUT`.
- `big_trend/code/trend.py`: `START, CUT = ...` -> `own.CUT`; `assert t.max() < ...` -> `own.CUT`;
  `PERIODS = {"y1":..., "y2":...}` -> `{}` (there is one period).
- `direction_fix/code/common.py`: `assert W.D.t.max() < ...` -> `own.CUT`.
- To compute only the registered exits: `v2.World.exits` skips X0 (and X1 for B); `entry2.evaluate` computes the
  chart reading only and returns the drawn bars. Only the G entries are built.

## Proof before the run (`python -B confirm.py dev`, 2022-02-11..2024-01-31, same wrapper)
A X2 52/70, +1149/+920; A X1 +963/+593; B 73/99, +1097/+1278; C +3626/+1496: exact. The early-bar random for
F0 and F1 also equals `direction_fix/tables/strict_G.csv`.

Tables: `tables/summary.csv`, `quarters.csv`, `trades_*.csv`, `holdings_C.csv`, `run_output.txt`.

## Not done
No independent check. No charts drawn. No variant, other exit or filter was run on this period.
