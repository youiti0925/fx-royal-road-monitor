# Wave quality: do the visible faults cost money? (written before computing; experiment, not a study of record)

Data: USDJPY, entries 2022-02-11..2024-01-31 only, nothing on/after 2024-02-01 (own.load). M243 development years.
`study_gate.py` is not passed. Detector `zone_year2/check/own.py` (E2, s786) imported unchanged.
Outcomes: 1 min delay, +0.5 pip, stop wins a shared minute, R = pips / |fill - stop|, open at data end = last close.

## Exits
- E_frozen: stop C - 1.5(C-L), target C + 0.2(end - C).
- E_extreme: same stop, target = wave end.
- E_sym: stop and target = 1 x ATR14 of the wave frame (last closed bar), measured from the fill.

## Properties (all known at the signal bar close)
wave_bars (start bar to end bar, wave frame) | height_pips | height_atr | depth = (end-C)/(end-start)
(bins <50, 50-61.8, 61.8-78.6, >=78.6) | hours_since_end | target_pips | target_spread (spread at entry minute) |
stop_target = stop pips / target pips | signal_range_atr (M15 signal bar range / ATR14 of the bar before) |
bigger_low: the latest confirmed 10/10 swing low before the end bar is lower than the start (and the move of 50%).

## Splits (13, fixed; no other cuts)
Median (both years pooled; low = <= median): wave_bars, height_pips, height_atr, depth, hours_since_end, target_pips,
target_spread, stop_target, signal_range_atr. Fixed: wave_bars < 6, wave_bars < 10, bigger_low yes/no, depth >= 61.8.
(13 splits x 3 exits = 39 comparisons.)
Flag = difference of average R (group A - group B) has the same sign in year 1 and year 2. By chance about half
are flagged, so also: permutation p of the pooled difference (10000 shuffles within year) and the number of flags /
flags with p<=.05 expected from shuffling whole outcome rows within year (keeps correlation between splits).
Also the same on excess R = entry R - mean R of all eligible bars inside the same visit (random-entry baseline).

## Obvious wave
Start = latest confirmed 10/10 swing low (wave frame) before the end; end = as frozen (highest from start, forming bar
included); at the zone touch require end bar - start bar >= 10 and height >= 3 x wave ATR14, else that end is skipped.
Direction rule, visit, entry, exits, dedup unchanged. Report entries/week, the three exits per year, random in-visit.

## Pictures
6 shortest and 6 longest waves of the frozen entries (ties: earlier date), before-picture only, docs/research/round80/.
