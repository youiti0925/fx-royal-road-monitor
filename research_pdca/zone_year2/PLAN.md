# Plan: zone-entry rows on the second year (written before any year-2 outcome was computed)

Experiment only (M230/M238/M243). Not a royal-road performance measurement; `study_gate.py` not run.
USDJPY only. Outcomes for entries 2022-02-11..2024-01-31 only. M1 files are read line by line and reading stops at the first row >= the cut.

## Rows (from the fifth experiment's big table; big = H4>M15 + H1>M15 merged, overlapping visits once)
1. E1, wave start "push", stop beyond 78.6%
2. E1, wave start "swing", stop beyond the wave start
3. E2, wave start "push", stop beyond 78.6%
4. E2, wave start "push", stop beyond the wave start
Entry code: `experiment_1y/code/more.py` `zone_entries` + `once`, unchanged.

## Years
- Y1: 2022-02-11 <= entry < 2023-02-01, bars cut at 2023-02-01 (as in the fifth experiment; must reproduce n 59/90/56/56 and pips at 0.4: +636/+472/+815/+837).
- Y2: 2023-02-01 <= entry < 2024-02-01, bars cut at 2024-02-01 (2022 data is warm-up). Halves split at 2023-08-01.

## Main test (fixed, no changes after seeing results)
Exit: stop = 1.5 x entry's stop distance, target = 20% of the entry's own target distance, no time stop. Fills as more.py (real bid/ask, spread floor 0.4 or 1.0 pips, gap at open = loss at open, same minute = loss, unresolved = open).
**Pass on Y2: win rate >= 80% AND total pips > 0, at both costs.**
Random baseline: same side, daily and 4h state agree, same entry frame, same half and UTC hour (else same half), same stop/target distances, 1000 draws, fixed seed. p = share of draws >= real.

## Exits that cannot be gamed (same rows, both years, same fills and baseline)
(i) own stop (x1) and own full target.
(ii) symmetric: stop = target = 1 x and 2 x ATR14 of the wave frame (H4 or H1, last closed bar at entry).
(iii) signed move after 1, 3, 5 trading days (same clock time, weekdays; first M1 open at/after it; bid/ask with the cost floor), in units of daily ATR14 (last closed daily bar). Not available if past the data cut.
(The definitions of "wave frame ATR" and "days" above are my choice.)

"Edge in both years" = real beats the random mean in both years with p <= 0.05 in both (win rate or total for (i),(ii); mean move for (iii)). Anything less is reported as not shown.
