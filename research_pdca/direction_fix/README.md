# Faster big-trend filter (experiment, exploratory; `study_gate.py` not passed, pictures not approved)

USDJPY 2022-02-11..2024-01-31, data < 2024-02-01. y1 / y2. Rules written first: `PLAN.md`. The 20-day average was chosen in
`big_trend/` after seeing 9 rules on these same two years, so nothing here is a confirmation.

F0 = old (D and H4 swing states). F1 = daily close vs 20-day SMA. F2 = F1 and H4 close vs 20-bar SMA agree.

## Headline
| | F0 | F1 | F2 |
|---|---|---|---|
| Flags (of 11 entries) | 0 | 0 | 1 (A1) |
| Chance would flag | 1.6 | 1.8 | 1.5 |
| Mean symmetric win minus random, points (not dF) | -1.8 / +1.7 | -0.0 / +0.5 | -2.9 / +1.1 |
| Confirmed entry G, chart pips | +1149 / +920 | +1097 / +1278 | +461 / +773 |
| G pips a month (2 yr; yardstick 1,100) | 87 | 100 | 52 |
| G max DD (closed trades) | 567 / 809 | 479 / 565 | 591 / 622 |
| G trades | 52 / 70 | 73 / 99 | 72 / 90 |
| G pips per trade | 22.1 / 13.1 | 15.0 / 12.9 | 6.4 / 8.6 |
| G symmetric win / random | 55.8/59.5, 60.0/51.7 | 54.8/56.9, 58.6/52.9 | 51.4/56.1, 55.6/51.5 |
| Just holding the filter, pips (2 yr) / max DD | 2088 / 1445 | 5122 / 858 | 2127 / 990 |

- No rescue. The one flag (F2 A1: win 60.4 vs 56.2, 57.4 vs 52.0, p .17 / .11) makes +297 / +29 pips (25 and 2 a month).
- G under F1: a little more total (+2375 vs +2069), from more trades, not better ones. Not above random in y1.
  Strict random early bar after the touch: the candle entry is not better under any filter (p .40-.999; `tables/strict_G.csv`).
- Exit on filter flip, 1 lot (`tables/flip_exit.csv`): best of 33 = B2 under F1, 5585 pips = **236 a month (21% of 1,100)**,
  max DD 854 (marked), in the market 88%, without best trade 4148. Just holding F1: 217 a month, max DD 858.
  G under F1: 216 a month, max DD 779. A1, A4 under F1: 214, 210. The entry place adds about nothing to holding.
- Best with a chart target (part 2): G under F1, 100 a month, max DD 565.

## Why the old rule is slow (`tables/late_flips.csv`, pictures `docs/research/round86/late_1..6.png`)
Its daily leg turns down only when a daily close breaks the last swing low made before the high (up: the mirror). A swing
needs 5 lower bars on each side, so a straight run leaves no new swing and the line waited for stays far behind: 311-842 pips
from the true top/bottom (median 665) in the 7 turns. The close then has to get through it. In all 7 the daily was the last
to agree, not H4. F0 median late 711 pips; first F1 change after the extreme 376 (that mark is picked knowing the extreme,
and in 2 of 7 F1 flipped back before F0 turned, so it flatters F1).

## Cells
11 entries x 3 filters x 2 years x 4 readings = 264 (176 new), plus 24 strict-G cells and 33 flip-exit rows.
Flags: 1 of 22 new entry-filter pairs; chance about 3.3.

## Unexplained / limits
- F1 sees turns sooner and holding it did better, yet random entries under it win no more often than under F0, and none of
  the 11 places beats them. The faster state has not been shown to say anything about the next tens of pips.
- Why holding F1 works (and whether it is luck: `big_trend` shift-control p .10 / .21) is not known.
- One pair, two used years; swap excluded; no independent check; no separate truncation test of the two new filters
  (they use closed bars only). Chart trades can stack (up to 3 lots); flip-exit is 1 lot.
- F0 reproduces `entry2/tables/main.csv` exactly (checked in `code/part23.py`).

Run in `code/`: `part23.py <scratch dir>`, `part1.py`.
