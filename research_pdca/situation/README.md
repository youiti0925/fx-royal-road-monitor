# situation: does a reading of the situation at entry separate winners from losers? 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md (written before any split; not changed). No separate checker.
Run in code/: python -B situ.py (readings, about 3 min; needs entry3's scratchpad caches) ; python -B tally.py (bins, pass/fail, shuffle, picture).

Sees: the 14 readings of PREREG at the entry. Does not see: waves, Fibonacci, slanted lines, news, candle shape at entry, the multi-hour move before the pattern, combinations of readings.

## Result
70 combinations, 5 pass; shuffled labels give 8.2 on average (95th percentile 13); share of shuffles with >= 5 passes 0.90. No reading is shown to separate winners from losers.
Passes (hypotheses on reused data, not rules): 1b x E1-MM (against better), 1b x E2a-MM (against better), 1b x E3-MM (with better; rests on 1 trade in one cell), 4a x E1-MM (MACD with), 5a x E1-MM (approach with).
1b points opposite ways for different entries. tiny stays negative in year 1 on the better side of every pass.

Files: tables/readings_{small,tiny}.csv, bins.csv, report_lines.txt, passfail.csv, shuffle.txt. Picture: docs/research/round130/situation_passes.png.

## Cut-off check
10 entries per size (seed 123), readings rebuilt from bars cut at the entry: identical. (Band list, touches and role use the cached bands; entry3/check covers those bands.)

## Defects
1. Data reused many times. 2. 5b "fast" is rare (small 9 of 190 E1). 5a "against" is most trades by construction.
3. The approach window is 12 shape bars (1 hour small, 12 minutes tiny): a three-hour fall like the designer's example is not measured by it.
4. E3 / small bins are tiny (1-7 trades); 4 combinations have an empty cell. 5. Range boxes fitted in-sample on this data.
6. All entry3 defects inherited (E1 is not in the materials; stops under 3 pips at tiny). 7. K14 not applied to the Dow state. 8. "unknown" (no Dow label yet) is left out of the test.
