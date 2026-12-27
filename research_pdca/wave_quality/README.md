# Wave quality: results (experiment; USDJPY, entries 2022-02-11..2024-01-31; `study_gate.py` not passed)

Rules: `PLAN.md`. Run: `code/run.py`, then `code/pics.py <tmpdir>`. Numbers are year 1 / year 2.

## Faults, 134 entries
wave < 6 bars 24 | < 10 bars 63 | target < 5 pips 23 | stop >= 4 x target 106 | larger 10/10 low below the start 75
(50% line would move a median 34 pips) | signal bar >= 2 ATR 11. Medians: 10 bars, 118 pips, depth 47%, target 11 pips,
stop 61 pips. Depth bins at the signal close: <50% 84, 50-61.8 31, 61.8-78.6 14, >=78.6 5.

## Splits (13 x 3 exits = 39)
| measure | same sign both years | by chance | of these p<=.05 | by chance (95%) |
|---|---|---|---|---|
| raw avg R | 16 | 19.4 | 0 | 1.9 (6) |
| vs random in visit | 22 | 19.6 | 3 | 1.8 (6), P(>=3)=.28 |

Frozen exit, avg R:
| | fault | no fault | p |
|---|---|---|---|
| wave < 6 bars | -0.08 / +0.05 | +0.11 / +0.15 | .25 |
| stop/target above median (lopsided) | +0.06 / +0.06 | +0.11 / +0.19 | .24 (excess .04) |
| violent signal bar (> 1.1 ATR) | +0.07 / +0.05 | +0.11 / +0.18 | .20 |
| larger low below start | +0.04 / +0.18 | +0.15 / +0.06 | sign flips |

## Obvious wave (10/10 start, >= 10 bars, >= 3 ATR)
| | n | per week | frozen R | extreme R | sym R | frozen excess/entry |
|---|---|---|---|---|---|---|
| frozen wave | 56 / 78 | 1.10 / 1.50 | +4.8 / +9.7 | +6.2 / +5.6 | +0.8 / +2.1 | +.12 / +.24 |
| obvious wave | 35 / 54 | 0.69 / 1.04 | +5.4 / +7.1 | +8.5 / -0.6 | +4.4 / +0.8 | +.12 / +.25 |

64 of 89 obvious entries share the signal bar with a frozen one. One has 9 bars (equal lows, picture-side count).
Owner's target for the big wave: once a week (M202). H4 waves alone: about 0.2 a week under either definition.

## Limits
Same two years used to choose the entry. Small groups (wave < 6: 7 in year 1). Symmetric exit averages only
+0.01 / +0.03 R over all entries: the direction edge is close to zero.

Tables: `entries.csv`, `groups.csv`, `splits.csv`, `obvious_entries.csv`, `obvious_vs_frozen.csv`.
Pictures: `docs/research/round80/waves_shortest_6.png`, `waves_longest_6.png`.
