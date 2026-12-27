# wave_base_rate: do the waves continue after a pullback more often than chance? 実験 (EXPERIMENT; no study_gate; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. No trades, no entries, no exits. USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Rules: PREREG.md (written before results). Run in code/: python -B base.py ; pic.py ; check.py cut | null | null_repl.
**Sees:** H4 / H1 waves (5 constructions), M5 touches, H4 closes, hours since the wave end, larger-wave direction.
**Does not see:** daily frame, lines, shapes, news or intervention, time of day as a condition.
Numbers: tables/cells.csv (all cells), events.csv, dropped.csv, null_world.csv, null_world_replace.csv, check_cut.txt.
Picture: docs/research/round147/base_rate.png.

## Answers
- Continuation beats the bootstrap in BOTH years: NO cell, at p<0.05/160, at 0.05/768, and even at raw 0.05 (touch and close, all splits).
- sym0 (equal distances from the start, pure direction): 33-64% in the 40 main yearly cells, smallest p against 50% = 0.08. Not different from 50%.
- Freshness (<12 / 12-48 / >48 h) and with / against the larger wave: no effect that holds in both years.
- 768 cells; 6 with p(boot)<0.05 (12 against the flip baseline), fewer than about 38 expected by chance (cells are correlated and discrete).
- R3x touch, share vs chance, year1 ; year2: 23.6: 67/72 ; 71/70. 38.2: 50/51 ; 60/52. 50: 29/35 ; 50/34 (p 0.044). 61.8: 11/21 ; 29/19.
- The zone_first hint came with a formula baseline and wick-vs-close. Bootstrap chance here (about 51% at 38.2, 35% at 50) is close to that formula;
  the excess seen in R3x is year 2 only.

## Defects
1. Null worlds (no memory) read 1-3 points BELOW bootstrap chance on average (touch -2.9 shuffled, -1.1 drawn with replacement; 3 worlds each,
   cells highly correlated, so it may be noise; cause not found). A few points of real tendency cannot be ruled out. The second null (with
   replacement) was added after seeing the first, not in PREREG.
2. Small samples for the big waves (R3x: 18-56 per level-year). Only a large effect (roughly +20 points) could have been seen there.
3. Only the year's drift is in the baseline; volatility at the touch is not matched (random days of the same year).
4. Levels already touched before the wave was watched are dropped (dropped.csv; most for Z2). Events across rules overlap; rules are not independent tests.
5. The picture's example starts its H1 window by a price match (drawing only).
6. 2023-06-30..07-09 minute data hole (known from earlier studies).

## Check
20 random events rebuilt with all later data removed: 0 mismatches (tables/check_cut.txt).
