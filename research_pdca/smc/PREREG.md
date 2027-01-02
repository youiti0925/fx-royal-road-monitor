# SMC experiment: registered before any outcome was computed (2026-12-27)
**experiment** — `scripts/study_gate.py` has not passed. Not a verification. No rule below was approved by the owner.
Computed so far: entry counts (`tables/entry_counts.csv`) and pictures (`docs/research/round104/`). No win/loss, no pips.

## Data
USDJPY, FXCM 1-minute, `own.load()` (< 2024-02-01). Entries 2022-02-11..2024-01-31. Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
Bars are bid; H4/D cut at New York 17:00; Friday 17:00 stubs dropped (as clean_v2). Data starts 2022-01-02, so daily structure has almost no warm-up.
These years have been used many times. **Nothing here can confirm anything.**

## Rules (middle reading; code/lib.py; sells are the mirror image)
Every number is an AI assumption (ASSUMPTIONS.csv).

## Fills and exits
Buy at ask / sell at bid (ask at least bid + 0.4 pip), at the first 1-minute open at or after the confirming bar's close.
Stop = box bottom − (spread + 1 pip). Exit side bid for buys, ask for sells. Stop and target in the same minute = stop.
Gap through the stop = the open. 0.5 pip extra cost. No time limit; open at end of data = closed at last price.
Fill not strictly between stop and target = no trade (counted as skipped). Same time + same side = one trade. Positions may overlap.
Target T-a = the previous swing high the origin wave broke. T-b = nearest opposing supply box / weak high above the fill (higher frame).
T-a and T-b are shown side by side; neither is chosen by numbers.

## Cells (all reported, none dropped)
Pairs D>M15, H4>M15, H1>M5.
- p9 (page 9 order): strong/weak × zone / zone+FVG / zone+FVG after stop hunt × with/without CHoCH = 36 entry rows.
- p8 (page 8 order, all on the lower frame): with/without CHoCH = 6 rows.
- p9-other-gap (box overlapped by ANOTHER momentum candle's gap; because one candle's box and gap only touch): with/without CHoCH = 6 rows.
48 entry rows × 2 targets = **96 cells**, each in 2 years.

## Comparisons
- Random entries: for each trade, lower-frame closes in the same calendar month, within ±1 hour of the same clock hour, same higher-frame bias,
  with the same stop and target distances. 200 candidates per trade, 1,000 draws. Report mean, 95th percentile, p = share of draws ≥ actual.
- Break-even win rate = mean of (stop + 0.5) / (stop + target) over the trades of the cell.
- Chance: 5% of cells reach p ≤ 0.05 with no edge at all (about 5 of 96 per year; cells share trades, so they come in clumps).
  A cell is only worth naming if it has ≥ 20 trades a year, pips > 0 and p ≤ 0.05 in BOTH years. Even then it is a lead, not a result.

## Two direct measurements of the deck's claims (no bias filter, no costs)
1. Strong holds, weak breaks (page 5): first return to each higher-frame box; which comes first, top + box height or box bottom (equal distances, 1-minute bid).
2. Stop hunt (page 2): on M5, M15, H1: line = two swing lows within 0.3 ATR. After (a) spike below and close back within 3 bars, (b) plain touch:
   from that bar's close, which comes first, +D or −D (D = 2 ATR and 4 ATR; upward = away from the line). Comparison: random lines (same offset in
   ATR units from the price at a random time, no bounces), 20 per real line, classified the same way.

## Deviation after the first outcome run (2026-12-27), disclosed
A look-ahead bug: a box was dropped from the weak list if the same momentum candle LATER became a strong box. Fixed (strong and weak are
de-duplicated separately). No rule, number or cell changed. It can move the weak rows, zone_hold and (a little) T-b.
Second fix after the first run: exact-touch ties are now counted with a 1e-9 tolerance, as `run.walk` in exit_chart does (1 row changed).
