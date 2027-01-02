# Second entry search (M259). Experiment; `study_gate.py` not passed, pictures not approved

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules and AI assumptions: `PLAN.md` (written first).

## Result: no second entry was found
80 candidate cells (10 x 2 years x 4 readings) plus 8 control cells. Flagged 0 of 10; chance would flag about 1.4.

y1 / y2; 1m delay, +0.5 pip. win/random = symmetric test at own invalidation distance. near v2 = share within 4h.

| | per week | near v2 % | win % | random % | chart pips | per trade | stop / target median pips |
|---|---|---|---|---|---|---|---|
| A1 break of H1 high, return | 2.05/2.17 | 12/27 | 58/52 | 57/52 | -484/-85 | -4.8/-0.8 | 67,54 / 19,16 |
| A4 same, H4 | 0.63/0.79 | 22/39 | 63/49 | 64/56 | -59/+341 | -2/+9 | 111,121 / 46,28 |
| B1 pullback turn, at once | 0.45/0.54 | 9/7 | 52/50 | 63/56 | -142/+155 | -6/+6 | 130,117 / 43,35 |
| B2 pullback turn, return | 0.53/0.65 | 22/29 | 52/44 | 61/57 | -231/+144 | -9/+4 | 139,122 / 60,43 |
| C yesterday's high | 1.18/1.42 | 17/32 | 48/50 | 57/51 | -309/-518 | -5/-7 | 56,37 / 19,17 |
| D1 rising line H1 | 0.77/0.61 | 15/41 | 56/48 | 45/44 | +284/-209 | +8/-7 | 9,8 / 37,29 |
| D4 rising line H4 | 0.43/0.31 | 18/25 | 57/69 | 44/44 | +66/-71 | +3/-4 | 7,7 / 95,65 |
| E failed break | 1.66/1.99 | 12/12 | 46/53 | 51/49 | -636/+110 | -8/+1 | 25,21 / 50,40 |
| F1 daily broken high | 0.18/0.21 | 44/64 | 56/73 | 66/57 | -595/+5 | -66/+0 | 420,280 / 147,108 |
| F2 daily half | 0.22/0.23 | 18/25 | 46/67 | 64/57 | -640/+428 | -58/+36 | 299,223 / 267,201 |
| G confirmed entry (control) | 1.03/1.34 | 100 | 56/60 | 60/52 | +1149/+920 | +22/+13 | 79,55 / 66,52 |

- G equals clean v2 X2 exactly (52/70 trades, +1149/+920): the code is calibrated.
- G itself is not above this random in y1 (random = any M15 bar with the same direction filter; v2's README used bars of the
  same visit). y1 chart random is +1017 against +1149 real.
- F holding days (median, chart exit): F1 12.5 / 3.3, F2 5.9 / 5.7.
- Targets (big about 1 a week, small several a day): none reaches several a day. Most frequent: A1 about 2 a week.
- All numbers, max drawdown, worst, R, without best 5, fixed 20/40 pips, p values: `tables/main.csv`; long/short
  `tables/sides.csv`; excursion `tables/excursion.csv`; flag rule `tables/flags.csv`; trades `tables/trades.csv`.

## Cause (excursion table)
In 4h / 24h / 72h the best move and the worst move are about the same size, and about the same as at random times with the
same direction filter. Median best/worst at 24h, y1: A1 52/43 (random 50/43), C 45/44 (50/42), E 60/44 (52/45),
B2 46/71 (52/47). So these places do not show which way price goes next. It is not only a late entry: the 4h best move is
not reliably bigger than random either. Second, in A, C, B the stop place is far (37-139 pips) and the previous extreme
near (16-60 pips). Exception: F2 24h best/worst 68/56 and 69/31 (random 53/53, 45/47), but 23 trades and y1 loses.

## Least bad two (rule in PLAN): D4, D1 (rising / falling line)
- D4: 22 / 16 entries, +66 / -71 pips a year, 18 / 25% near v2. D1: 39 / 32, +284 / -209, 15 / 41%.
- Symmetric win is above random in both years (D4 p 0.16 / 0.04), but only at its own 7-9 pip distance; at 20 / 40 pips
  it is about random. Added after results: with random bars limited to the entries' spread (<= 0.9 pip), D4 54/69 vs 44/45,
  D1 51/47 vs 43/44 (`tables/spread_check.csv`). 16-39 trades a year: not shown.
- Cards (seed 89, before-picture): `docs/research/round83/`. My view: the touch place looks sensible in about 4 of 6 each.
  D4-4, D4-6 and D1-3 are steep lines a person may not draw; D4-5 is a spike up into the line. The stop is not sensible:
  several are 0-4 pips, inside ordinary noise (D1-5 reads 0.0).

## Checks and limits
- Vector walker = `exit_chart` strict walker on 600 random trades. Truncation at 2 cut dates: 0 differences (`truncation.py`).
- One pair, two years already used; nothing is confirmed on unseen data. Random bars are not matched on hour or volatility.
- No de-overlap between setups (only identical side + bar). No parameter was changed after results.
- Run in `code/`: `entry2.py <scratch dir>`, `spread_check.py <dir>`, `cards.py <dir>`, `truncation.py <dir>`.
