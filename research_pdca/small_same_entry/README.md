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
