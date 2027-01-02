# situation2: long approach, position in range, clock, big bar. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md (written before any split; not changed). No separate checker.
Run in code/: python -B situ2.py (readings; needs entry3 scratchpad caches) ; python -B tally2.py (passes, shuffle) ; python -B extra.py (after-results check and picture).

Sees: the PREREG readings at the entry. Does not see: waves, Fibonacci, slanted lines, news calendar, candle shape at entry, combinations of readings (except against x large).

## Result
110 combinations, 21 pass. Label shuffle: mean 13.0, 95th percentile 20, share >= 21 is 0.044. Time-shift shuffle (added after results): mean 13.0, share 0.031.
By family: A 13 of 45 (chance 5.4), B 4 of 10 (1.2), C 4 of 50 (6.0), D 0 of 5 (0.5).
Designer's case (hard move against the trade before the first bottom): for E1 it is WORSE than the other trades at 3 / 6 / 24 h.
Better side positive in all four cells: only C2 Friday x E3-MM (1 / 3 / 11 / 9 trades). Full list: tables/report_lines.txt, passfail.csv, shift_check.txt.
Picture: docs/research/round131/situation2_passes.png (7 of the 21).

## Cut-off check
10 entries per size (seed 123), readings rebuilt from bars cut at the entry: identical. Line-frame ATR comes from the cached signal (not rebuilt here).

## Defects
1. Data reused many times; this is the second split of the same trades (70 + 110 combinations).
2. Passes are not independent: 9 of 21 are E1-MM, and dir / size / hard at 3, 6, 24 h overlap. E1 is not in the materials.
3. E3 small cells have 1-11 trades; 6 combinations have an empty side.
4. Net pips are not scaled by volatility. Big bar is not a news calendar.
5. All entry3 defects inherited (stops under 3 pips at tiny, etc.).
