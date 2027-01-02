# Exits at chart places only (experiment, not a study of record; `study_gate.py` not passed)

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules and AI choices: `PLAN.md` (written first).
Run `code/run.py`, then `code/cards.py`. Entry = `zone_year2/check/own.py` unchanged (56 + 78).
Main reading: 1 min delay, +0.5 pip, strict bid/ask. y1 / y2.

## Cells positive AND above in-visit random in both years (12 main + 8 close-based)
| unit | group | positive | good (chance mean, 95%, p) | strong p<=.05 both (chance) |
|---|---|---|---|---|
| pips | main 12 | 6 | 5: P1Q2 P2Q1 P2Q2 P2Q3 P2Q4 (2.0, 7, .17) | 2: P2Q2 P2Q3 (0.04, p .01) |
| pips | close 8 | 4 | 4: P1cQ4 P2cQ1 P2cQ3 P2cQ4 (1.1, 4, .15) | 1: P2cQ3 (0.02) |
| R | main 12 | 5 | 3: P2Q1 P2Q3 P2Q4 (1.3, 5, .21) | 0 |
| R | close 8 | 1 | 1: P1cQ4 (0.2) | 0 |

## Family: stop beyond the wave start (P2); median stop 70 / 52 pips
| cell | n | win % | pips | avg | worst | maxDD pips | R | pips w/o best 5 | random mean pips (p) |
|---|---|---|---|---|---|---|---|---|---|
| Q1 previous high | 56/78 | 59/59 | +1428/+1111 | 25.5/14.2 | -155/-318 | 567/704 | +5.1/+3.1 | +69/-64 | 901/877 (.004/.147) |
| Q2 nearer swing | 56/78 | 82/65 | +844/+218 | 15.1/2.8 | -126/-99 | 126/251 | +8.3/-1.1 | +439/-112 | 207/-273 (.000/.009) |
| Q3 half + half | 56/78 | 59/59 | +1136/+665 | 20.3/8.5 | -126/-128 | 324/416 | +6.7/+1.0 | +290/+12 | 554/302 (.000/.019) |
| Q4 hold + trail | 56/78 | 46/44 | +6101/+1327 | 109/17 | -155/-318 | 576/1249 | +104/+4 | +1224/-772 | 5573/1086 (.004/.140) |

## Read with these
- Q4's size is the 2022 rally: y1 best 5 = 4878 of 6101 pips, up to 8-10 positions open at once on one move, random
  bars get almost the same (5573). Fixed-lot drawdown here counts closed trades only.
- P3 (pullback low): negative pips in y2 in all four. Its R totals (up to +240) come from fills a few pips from the stop
  (min 3.4 pips; best single +239R). Not usable as fixed-risk sizing.
- P1 (78.6%): only Q2 and Q4 positive both years in pips; R negative for Q1-Q3.
- Skip rule (target < 2 x stop -> no entry): pips positive both years in 0 of 20 cells; R in 2 (P2Q1, P3Q4; chance 1.6).
  Entries per week y1/y2: P1 0.08-0.36, P2 0.04-0.17, P3 0.34-1.11 (P3Q1/Q4 0.87/1.11), P1c 0.10-0.42,
  P2c 0.04-0.17. Once a week is reached only near P3.
- Q2 is a real nearer swing in 75 / 77 % of entries, otherwise it equals Q1.
- P2c has no stop (none was asked): worst R -5.6 / -8.1.
- These two years already chose the entry; not unseen data. The random baseline does not correct for that.

All metrics (long/short, holding hours, losing run, R baselines): `tables/cells_all.csv`, `tables/cells_skip.csv`,
`tables/chance.csv`, `tables/trades.csv`, `tables/extra.csv` (min risk, concurrency).
Cards (P2 x Q3, seed 87, 3 buys 3 sells; 2 wins 4 losses): `docs/research/round81/`.
