# Waiting orders instead of market orders (experiment; `study_gate.py` not passed, pictures not approved)

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules: `PLAN.md` (written before any outcome).
y1 = to 2023-01-31, y2 = from 2023-02-01. Owner's yardstick: 1,100 pips a month.

## Answer
1. **A waiting order does not beat the confirmed market entry.** Base waves (H4+H1):
   | 50%, E1 (both years) | trades | pips | per trade |
   |---|---|---|---|
   | waiting order | 138 | +2026 | +14.7 |
   | market after the signal bar (confirmed) | 113 | +2198 | +19.4 |
   | market at the close of the touch bar | 133 | +2186 | +16.4 |
   - Same visits only: waiting order better by +2.4 to +9.2 pips a trade (mean +5.0, base cells) than the signal entry.
   - But it also takes every visit that never turned up (12-13 a year at 50% E1: -14 / -38 pips a trade), which cancels it.
   - Per trade the signal entry is higher in 7 of 8 base exit-years; on total pips it is 4 to 4.
2. **No smaller frame survives.** M15 and M5 lose in both years, all levels and exits. M30 E1 is + in y2 only
   (+565 / +614), - in y1 (-950 / -907). Waiting orders help by about 0-3 pips a trade there, not enough.
3. **Best: base, 50%, E1:** +1253 / +772 pips = **107 / 64 a month (10% / 6% of 1,100)**. 1.2 / 1.4 trades a week.
   Win 56 / 57% (break-even 45 / 51%). Max drawdown closed 483 / 1104, marked on 1m 615 / 1178. Worst -285 / -394.
   Max 2 positions. **Without the best 5 trades: -170 / -398.** Buys carry it (+1686 of +2026).

## Flags
16 cells, 2 flagged (base 50% E1, base 61.8% E1), 0.58 expected by chance (the two share waves, so not independent).
Weak: in y2 base 50% E1 is not clearly above random A (+10.3 vs +7.2 a trade, p .26). With the symmetric exit
(SYM) the 50% level is not above a random depth A in y1 (+19.7 vs +29.1, p .75) and barely in y2 (p .40).
Random B (touched visits only) is biased low (it knows price reached the level), so A is the one to read.

## Adverse selection
- Visits never filled: base 0-2.9% (0-2 a year); M30 1-3%, M15 2-6%, M5 3-5%. Those would have been mostly winners
  (73-100%); e.g. M5 about +150..+340 pips a year missed at E1. Small.
- The larger effect is the other side: filled orders whose visit never gave a turning bar lose (base 50% E1 win 46 / 25%).
  Which visit will turn is not known when the order is placed.

## Cost sensitivity (best cell, y1 / y2)
base +1253 / +772; stop slip 1.5: +1225 / +742; fill-through 0.5: +1225 / +680; 1.0: +1142 / +680;
fill at the ask open on a gap (alternative): +1273 / +790.

## Checks
- Truncation at 2 cut dates (base, M15, 50%): 0 differences in orders and touches (`code/checks.py`).
- MKT_signal reproduces clean v2: 112 of its 113 entries are v2 entries (v2 has 122; fills and costs differ slightly).

## Choices made here (AI, not from the owner's material)
M30 frame mapping; order updated at entry-frame closes (M5/M1 for small frames, not M15); touch-then-cancel is final;
random B; no target in the fill minute.

## Files
`code/run.py <base|M30|M15|M5>`, `report.py`, `checks.py`, `cards.py`. `tables/`: `main.csv` (all metrics, per day/week,
share of placed orders filled 4-12%), `random.csv`, `adverse.csv`, `paired.csv`, `sensitivity.csv`, `flags.csv`,
`trades_*`. Pictures: `docs/research/round87/` (6 cards of base 50% E1, seed 91, before and after).
Read: fxcm_m1 2022-2024 cut at 2024-02-01 only.
