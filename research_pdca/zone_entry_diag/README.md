# zone_entry_diag: where in the pullback the entry happens, and what the wave is. 実験 (EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B zd.py ; check.py ; pics.py ; extra_after_results.py (need the cached worlds in the scratchpad).
**Sees:** H4 wave, M5 double bottom/top, neckline break, place of the second point, the labels below. **Does not see:** daily frame, lines, news, time of day, ranges.
Numbers: tables/report_lines.txt (all cells), trades_flags.csv (per trade). Reproduced E2a zone 59 / +854, E2 zone 28 / +796. Check: 20 random trades with later data removed, 0 mismatches.

## Part 1 (E2a zone)
- d1 spike wave: 15 trades +452 / other 44 trades +402. Does not mark the losers.
- d2 deeper-before or not-deepest: 49 trades +811 / other 10 trades +43 (1 win). Does not mark the losers; it describes almost every trade.
- Added after results: deepest point since the wave end: median 69%; 38 of 59 had already passed 61.8, 13 passed 78.6. Median 160 hours between wave end and entry. So the usual "zone" entry is price coming back up through the zone days later, not the first arrival.

## Part 2
- E2a zone: 38 of 59 are fast losers (lose within 12 M5 bars); 14 runners (+20 or more).
- Passed the preset separation test: S1 break margin > 0.3 ATR (zone fast-loser share 53% vs 89%; all-depth 64% vs 83%, but net +271 vs +230: share only, not money). S2/S3 next bar went further (known only after E2a's entry; numbers still use E2a's price). S7 retest held (all-depth only; after entry; partly built in).
- Did not: break bar body, neckline distance, reversal candle, d1, d2.
- "Closed back through the neckline" is the exit itself, not a finding.

## Pictures (docs/research/round145/losers.png, runners.png). AI's eye; owner has not judged
Runners: the two points sit at the end of a sharp move (the extreme of the picture) and the break is made by large bars. Losers: often a shallow shape inside drifting price; the break barely clears the line. Not all (losers 4-6 are also near the extreme). Several runners look like announcement bars (from memory, not checked).
Changed after the first look: title line breaks on the sheets only.

## Defects
1. Same data as every earlier study; 216 split cells, 30 split tests, p uncorrected.
2. S1 is partly mechanical: an entry barely past the line is exited more easily.
3. Flags only label existing trades; the one-open-per-wave list was not rebuilt.
4. d1 attributes H4 pushes by running extreme; d1/d2/retest definitions are AI assumptions (ASSUMPTIONS.csv).
5. 12 pictures are few; the eye comparison is not a test.
