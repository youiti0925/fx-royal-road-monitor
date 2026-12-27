# wave_pick: which wave to measure (K32). 実験 (study gate not passed, not the royal-road verification, nothing owner-approved, no trade results)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31. Rules: PREREG.md.
Run in code/: python -B wp.py ; check.py ; pics.py
**Sees:** H4 swing highs/lows, close beyond the wave start, H1 price. **Does not see:** daily frame, lines, shapes, flat ranges, time of day, news.
Panels: あ = R1 (current: last two swings), い = R2 (live leg), う = R3 (live leg, larger swings).

## Counts over 12,149 H1 bars (tables/counts.csv)
- R1: valid 59.4% (38.8% stale), median 286 pips / 1.7 days, 11.3 new waves a month. Of valid: <38.2% 27.9 (+0.6 past end), 38.2-50 18.4, 50-61.8 15.5, >61.8 35.4 (+2.2 past start).
- R2: valid 98.1%, 385 pips / 2.8 days, 4.6 a month. <38.2% 57.5, 38.2-50 12.7, 50-61.8 10.2, 61.8-100 19.2, past start 0.4.
- R3: valid 98.2%, 486 pips / 4.7 days, 2.8 a month. <38.2% 61.2, 38.2-50 11.8, 50-61.8 9.0, 61.8-100 17.7, past start 0.2.
- Cut-off check: 20 times x 3 rules, 0 mismatches (tables/check.txt).

## Pictures (docs/research/round140/wave_{end,mid}_1..6.png). AI's eye; the owner has not judged.
1=2022-04, 2=2022-08, 3=2022-12, 4=2023-04, 5=2023-08, 6=2023-12.
- end_1 う (あ stale, い only the last bounce). mid_1 all wrong: nobody draws the rise from 4/1.
- end_2 あ/い. mid_2 う.
- end_3 い/う, weak (two flat weeks). mid_3 い/う.
- end_4 い (う old). mid_4 あ.
- end_5 う (あ=い fair). mid_5 all wrong: い/う keep the 6/30 fall though 98% was taken back; あ tiny and stale.
- end_6 い/う. mid_6 あ/い.

## Defects
1. R2/R3 keep a wave until a close beyond its start, even when nearly all of it has been taken back (mid_1, mid_5).
2. R1 is stale 38.8% of the time.
3. None knows a flat range (end_3).
4. A swing is known only after a 2x / 3x ATR move.
5. Minute data hole 2023-06-30..07-09; the mid_5 wave starts at its edge.
6. No swings in the first days of the data.
7. Start-moving and after-drop rules are AI assumptions (ASSUMPTIONS.csv).
