# zone_shape: every M5 double bottom / top, by its place in the R3x / R2x wave. 実験 (EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B zs.py ; zs_pics.py ; zs_check.py (need the cached small_world.pkl, e3_sig_small.pkl, tiny world in the scratchpad).
**Sees:** H4 wave (direction, start, 78.6% void), M5 double bottom/top, neckline break, place of the second bottom in the wave, old band (as a label). **Does not see:** daily frame, flip line by itself, shape of the wave, ranges, news / intervention, time of day, week close.

## Funnel (tables/signals.csv, funnel.csv)
M5 doubles 2,934. Signals E2a 1,377 / E2 560 / E1 3,579 (old band-required 94 / 47 / 206).
R3x E2a: no wave 30, against 682, past 78.6 or <0 2; in bands 0-38 452, 38-50 72, 50-61.8 65, 61.8-78.6 74; blocked 29/2/6/0; trades 626.

## Zone 50-61.8 (trades, W-L, net pips; year1 / year2 / both)
- R3x E2a: 24 7-17 +237 / 35 8-27 +617 / 59 15-44 +854. 0.58 a week. Without top 5: +44. Random p 0.012.
- R3x E2 : 13 6-7 +204 / 15 6-9 +592 / 28 12-16 +796. 0.27 a week. Without top 5: +42. p 0.011.
- R3x E1 (AI assumption): 49 14-35 +409 / 67 17-50 +274 / 116 31-85 +684. 1.14 a week. p 0.129.
- R2x E2a: -78 / +154 / +76. R2x E2: -48 / +121 / +74. R2x E1: +150 / -204 / -53.
Better than each other band in both years: YES for R3x (E2a, E2, E1), NO for R2x (all). Zone-minus-rest shuffle p (R3x): 0.001 / 0.006 / 0.022; uncorrected.
p < 0.05/90 and both years positive: none. Other cells: tables/rows.csv, report_lines.txt, zone_tests.csv.

## Pictures (docs/research/round142/zone_1..8.png): R3x E2a zone, every 7th of 59. AI's eye; owner has not judged
Pullback buy / rally sell: yes 1, 2, 5, 8; arguable 6, 7; no 3 (the wave is the 2022-09-22 intervention spike), 4 (two-week range). Results: 1 win (#5), 7 losses.
Changed after the first look: only the bottom/top text labels moved apart.

## Defects
1. The zone result rests on a few big trades (top 5 = 810 of 854; one, 2023-12-13 sell, +347).
2. Holds only for R3x. R3x was fixed after looking at this same data.
3. Actual loss is larger than the planned "負けたら" (exit on close, then next open); necklines 2-5 pips are near the cost.
4. Intervention spikes and ranges are measured as waves (pictures 3, 4).
5. Entries just before the week close are allowed (picture 3).
6. One open trade per wave lets a shallow trade block a zone trade (6 of 65 E2a).
7. Third-ground (band) counts are too small to read (R3x E2a 5, E2 2).

## Check (tables/check.txt)
20 random trades rebuilt with later data removed (shape, wave, band flag, exit): 0 mismatches. Old band objects come from the cached world. run_cut2 small RC+N reproduced trade by trade first.
