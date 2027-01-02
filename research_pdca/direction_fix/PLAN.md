# Faster big-trend filter: plan, written before any result of this folder was computed

**Experiment** (M230/M243), exploratory: the 20-day average was picked in `big_trend/` after seeing 9 rules on these same
two years. `study_gate.py` not passed, pictures not approved. USDJPY, results only 2022-02-11..2024-01-31, data < 2024-02-01
(`own.load()`). y1 to 2023-01-31, y2 from 2023-02-01. No parameter or filter is changed after results are seen.

## Exactly three big-trend filters (state per side; closed bars only; no others, no other lengths)
- F0 (old): daily and H4 swing states (5/5) both say the side.
- F1: last closed NY-day bar's close above (buy) / below (sell) the SMA of the last 20 daily closes.
- F2: F1 and the last closed H4 bar's close vs its 20-bar SMA say the same side; else no trade.
Daily/H4 bars = clean v2 (Friday-17:00 bucket dropped).

## Part 1
F0 turns = F0 becomes the opposite of the last side it held (flat in between ignored; first side excluded). "Late" =
fill price minus the lowest low (mirrored) since F0 last held that side. The 6 largest are drawn. F1 mark = first change of
F1 to that side after the extreme. The level the daily rule was waiting for is drawn.

## Part 2 (only the filter changes)
Entries: clean v2 G, entry2 A1 A4 B1 B2 C D1 D4 E, and entry2's daily F1, F2 (written here **dF1, dF2** so they are not
confused with filters F1, F2). The wave frame's own direction requirement stays: G: wave frame (H1 or H4) swing state;
D1: H1 state; D4: H4 state; dF1, dF2: daily swing state. A, B, C, E have none. Under F0 every candidate is exactly as
originally defined (so dF1/dF2 under F0 need the daily state only) and must reproduce `entry2/tables`.
Readings, random (1000 M15 bars, same side, same year, same filter incl. wave-frame requirement, seed 3), costs:
`entry2/PLAN.md` unchanged. Per month = year pips / (days / 30.44), beside 1,100 (M260). Max drawdown = closed trades.
G also: strict "random early bar after the touch" (run5: every eligible bar of the same visit and year, taken with the
up-candle's own frequency, first hit; 1000 draws, seed 1).

## Part 3
Same entries. No target. Stop = invalidation place - (spread + 1 pip). Exit when the filter's state (without wave-frame
requirement; dF under F0: daily state) is no longer the side. One lot at a time over both sides. +0.5 pip, bid/ask, no swap.
Measured like `big_trend` (marked on H1 closes). Beside it: simply holding the filter's position (F0 = big_trend R3, F1 = R6,
F2 computed the same way; dF under F0 also R1).

## Cells and flags
Cells = 11 entries x 3 filters x 2 years x 4 readings (symmetric own / 20 / 40, chart) = 264, of which 176 are new (F1, F2).
Flag (per entry x filter, 33, 22 new) = symmetric (own distance) win share above the same-filter random mean in BOTH years
AND chart-place pips > 0 in BOTH years. Chance = share of random draws meeting the same rule, summed. Part 3 has no flag.
