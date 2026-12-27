# zone_shape2: does the zone_shape finding stand when nearby things are changed? 実験 (EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B z2.py ; pics.py ; check.py (need the cached worlds in the scratchpad).
**Sees:** H4/H1 wave (direction, start, 78.6% void), double bottom/top and neckline break, place of the second point in the wave. **Does not see:** daily frame, lines, shape of the wave, ranges, news, time of day, week close.

## Result (all rows: tables/report_lines.txt, rows.csv)
- Reproduced: E2a 59 / +854, E2 28 / +796.
- 11 neighbour rows: net > 0 in both years 8; median > 0: 0; net without top 5 > 0: 3; random p < 0.05: 4; p < 0.05/24: 1 (target at wave end: same 59 entries, 3 target exits).
- Several "neighbours" are mostly the same trades as the base (2.5xATR 56/58; the three exit rows 59/59; zone 45-65 holds all 59 and its other 47 trades net about +13).
- Changed entries are weak: 3.5xATR +240, zone 55-70 +313, 40-55 +187, M15 -262, M1 +190 (year 2 negative), H1 wave +283.
- Median trade is negative in every row. Base: 19/59 reached +20, 14 ended >= +20; without top 5 +44.
- Not picked: no best variant.

## Pictures (docs/research/round143/win_1..5, loss_1..5). AI's eye; owner has not judged
Nothing visible at entry time separates winners from losers. After entry: winners ran for hours, losers came back through the neckline quickly (hindsight, not a rule).

## Defects
1. Same data as before; R3x, zone and exit were chosen after looking at it.
2. One open trade per wave across all depths: a shallow trade can block a zone trade.
3. Entries around news spikes (loss_5) and across the weekend gap (loss_4) are allowed.
4. Planned loss is often a few pips, so "2x planned loss" is a low bar.
5. "Best day" uses JST entry date; 3-month blocks and target rules are AI assumptions.
6. Intervention-day exclusion drops 0 trades and does not remove waves measured from the spikes.

## Check (tables/check.txt)
20 random trades with later data removed: 0 mismatches.
