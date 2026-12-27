# wave_pick2: R2x / R3x (void the wave on an H4 close beyond 78.6%). 実験 (study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results, not changed).
Run in code/: python -B wx.py ; pics12.py ; part3.py ; pics_trades.py ; check.py (part3 on need the run_cut2 world caches in the scratchpad).
**Sees:** H4 swings, H4 body close vs 78.6% / wave start, the shape's second bottom/top. **Does not see:** daily frame, lines, shapes of the wave itself, flat ranges, news or intervention spikes, time of day.

## Counts (tables/counts.csv; R2 / R2x / R3 / R3x)
valid 98.1 / 98.2 / 98.2 / 98.2 %; median 385 / 345 / 486 / 456 pips, 2.8 / 2.8 / 4.7 / 4.7 days; new waves a month 4.6 / 5.4 / 2.8 / 3.2; voids 0 / 54 / 0 / 32.
H1 bars past 78.6%: 8.5 / 0.6 / 7.2 / 0.4 %. In 50-61.8: 10.2 / 9.7 / 9.0 / 8.8 %.
Fix during the run: the first code dropped the start bar from every R2x/R3x wave end; corrected to do so only for counter-waves (same printed counts).

## Pictures (docs/research/round141/wave_{end,mid}_1..6.png). AI's eye; owner has not judged.
1=2022-04, 2=2022-08, 3=2022-12, 4=2023-04, 5=2023-08, 6=2023-12.
- end_1 う good; い only the last bounce. mid_1 good, both (was wrong).
- end_2 either fair. mid_2 う good; い only the 8/5 jump.
- end_3, mid_3 weak: two flat weeks, a person would say range.
- end_4 い good; う wrong (old 3/15 fall, 75% won back, under 78.6). mid_4 い fair (changed to the 4/3 fall); う fair/old.
- end_5 good, both. mid_5 direction now right, start still wrong: a person starts at 7/14; い starts 8/10, う 8/7.
- end_6, mid_6 good, both.

## Pullback ground (tables/report_lines.txt, trades.csv)
- Lists reproduced (small E1 184 / +34).
- Trades in 50-61.8 with the wave: small E1 10 of 184 (R2x -47 pips, R3x +78), E2a 5 of 94 (+118 / +198), E2 2 of 47 (+103 / +190), big 1 of 48 (R2x), 0 (all others).
- Zone better than every other band in both years: NO in all 12 lists.
- Small E1 against the wave: 102 of 184 (R2x), 99 (R3x).
- Year-2 p-values under 0.05 rest on 2 trades; year 1 is zero or worse. Not a finding.
- Cells: 288 + 36 p-values.

## Trade pictures (trade_1..4.png: small E1, R2x, zone, trades 1,3,5,7 of 10; all four lost)
In 1, 3, 4 a person would likely start the wave at an earlier, higher top; 2 is a one-day spike.

## Defects
1. The start-moving rule makes the wave short (mid_5, trade 1, 3, 4).
2. A wave under 78.6% stays however old (end_4 う).
3. No flat-range detection.
4. A swing is known only after a 2x / 3x ATR move; minute data hole 2023-06-30..07-09.
5. Using K53's 78.6% (written for the stop) to choose the wave is the designer's reading; owner not asked.

## Cut-off check (tables/check.txt)
Waves 20 times x 4 rules: 0 mismatches. 20 trades x 2 rules: 0 mismatches.
