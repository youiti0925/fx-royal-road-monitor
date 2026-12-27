# Same entry rule on smaller waves (experiment, not a study of record)

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. `study_gate.py` not passed; no chart approval. Rules: `PLAN.md`.

## Answer: 0 of 18 new cells flagged. The rule does not work on smaller waves after costs.
| row | verdict | E_frozen: per day | E_frozen total R y1 / y2 (pips) |
|---|---|---:|---|
| B big (reference) | works, but ~1 a week | 0.22 / 0.30 | +4.8 / +9.7 (+766 / +811) |
| M | no | 0.93 / 0.93 | -11.8 / +1.5 (-424 / +517) |
| M without H1 waves | no | 0.99 / 0.84 | -12.4 / -3.3 (-300 / +69) |
| M' | no | 0.63 / 0.63 | -10.2 / -0.8 (+171 / +290) |
| M' without H1 waves | no | 0.70 / 0.58 | -13.9 / -3.1 (-304 / +34) |
| S | no | 2.6 / 2.9 | -43.4 / -68.6 (-574 / -1029) |
| S' | no | 1.5 / 1.2 | -21.2 / -25.8 (-208 / -566) |

- Main reading (1 min delay, +0.5 pip; S rows: next 1m bar). No new cell has total R > 0 in both years, with any exit.
  M' E_frozen has pips > 0 in both years but R < 0: closest, still not flagged.
- Without the extra 0.5 (spread still paid) no row except B has positive R in both years with any exit.
- Targets: big once a week: B 1.1 / 1.5 a week. Small several a day: only S reaches it (2.6-2.9) and it loses most.
- E_frozen small rows: win 70-78% against geometry 83-85%. B: 89-91% against 81-83%.
- Median target / stop (E_frozen): B 10-12 / 58-70 pips; M 4-6 / 29-38; S 3-4 / 17-20. Target under 3x spread: 11-19% of
  small-row trades (B 0-4%).
- 16 of the 18 cells are above the in-visit random mean in both years: the entry bar is better than a random bar, but not
  by enough to pay the costs.
- Strict reference for S rows (one more minute): worse in 11 of 12 exit-years, about equal in 1.

## How many looked at
18 new cells (6 rows x 3 exits) + 3 reference. Chance of a flag from random bars: 0.0 of 18 (random means are negative
after costs, so a random draw almost never is positive in both years). This says nothing about B, whose entry and frozen
exit were chosen on these same two years.

## Combined and compounding
Nothing flagged, so nothing is combined. B alone (R per fill-to-stop risk): growth 1% +4.9 / +10.1%, DD 1.1 / 1.5%;
2% +10.0 / +20.9%, DD 2.3 / 3.1%. Overlapping positions (max 2) treated one after another.

## Frozen rule for a one-time confirmation
None. No row deserves it.

## Why, and what could follow (not tested)
Stop, target and pullback shrink with the wave but spread and delay do not, and the win rate falls below what the
stop/target distances imply. Any next idea on small waves needs a new reason from the owner's material, not more frames.

## Files and limits
`code/gen.py` (own.py with frames as parameters), `code/run.py`. `tables/reproduction.csv`: with D/H4, H4/H1, M15 the same
visits and trades as `own.py`: 56 / 78, +815.2 / +896.7 pips, difference 0. `results.csv` (all metrics, three readings,
random mean / 95% / p), `trades_main.csv.gz`, `chance.csv`, `combined.csv`. Worst losses below -1R are gaps at the open.
Read: only fxcm_m1 2022-2024 through `own.load()`, cut at 2024-02-01. The code does not call `study_gate.require()`.

---
# The larger wave (addendum; `code/run_up.py`, tables `*_up.csv`)

## Answer: not shown to be worth anything
- L (weekly + daily): 3 trades in year 1, 8 in year 2. **No conclusion possible.** Weekly direction is first known
  2022-09-04 (no prices before 2022 opened), so it has about 21 + 52 = 73 weeks; it said "up" until 2023-01-15, then "down".
- L2 (daily + H4 direction, daily/H4 waves, H1 entry): 27 / 31 trades (0.53 / 0.59 a week). Small but countable.
- Flag rule: 2 of 10 new cells (L E_frozen, 11 trades; L2 E_hold10). A random bar in the visit gives 1.0 on average,
  P(2 or more) = 0.28. **Nothing beyond chance.**

| L2 | win y1/y2 | pips | total R | against random bar in visit, R mean |
|---|---|---|---|---|
| E_frozen | 96/81% | +720/+153 | +4.3/-1.2 | +0.6/-1.7 |
| E_sym | 52/45% | +362/-192 | -0.2/-3.8 | +1.9/-2.0 |
| E_extreme | 67/61% | +549/+914 | +3.5/+1.1 | +1.2/+2.9 |
| E_hold5 | 70/48% | +1808/+819 | +15.3/+2.8 | +16.0/+6.8 |
| E_hold10 | 59/48% | +3441/+1372 | +30.4/+2.0 | +28.7/+1.7 |

- L2 E_hold10 makes about what any bar in the same visit makes (p .42 / .47); without its best 5 trades +4.3 / -11 R.
  Random direction day (same side, same stop, same hold): +18 / +2.5 R. Trend only (any day, same side): +10 / +3.7 R.

## Reference row B with the new hold exits (the largest number seen; not a new row)
| B E_hold10 | year 1 | year 2 |
|---|---|---|
| n / win | 56 / 38% | 78 / 32% |
| pips (long, short) | +4083 (+4447, -364) | +2252 (+1492, +760) |
| total R / without best 5 | +119 / +12 | +24 / -39 |
| max drawdown R | 12 | 43 |
| random bar in visit R / direction day / trend only | +117 / +63 / +38 | -6 / +5 / +9 |
| growth at 1% (DD) | +186% (11%) | +19% (35%) |
| growth at 2% (DD) | +566% (22%) | +27% (59%) |

Year 2 rests on fewer than 5 trades; year 1 long profits came in a yen fall (116 -> 130). Up to 7 positions open at once
(treated sequentially, so real risk is higher). No swap cost. Small stops inflate R (smallest 2.8 pips; sizing as if stop
>= 20 pips: +92 / +17 R). Picked here after seeing five exits: not evidence.

## Yen trend
USDJPY 116.1 -> 130.1 (year 1), 130.1 -> 147.0 (year 2). Long/short per cell is in `results_up.csv`.
