# zone_scenes (実験 / EXPERIMENT): scenes where the big conditions hold, and one sample sheet. No results.
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. Rules: PREREG.md. Numbers of mine: ASSUMPTIONS.csv.

- 資料の必須 45 項目のうち、入っている 16・半分 20・入っていない 9（K03 K25 K28 K33 K34 K38 K39 K43 K59）。CONDITIONS_USED.csv.
- Sample: ../../docs/research/zone_scenes/sample.png (2023-07-21 22:00 JST sell, first variant D scene with (c)).
- Rebuild: `cd code; python -B find.py; python -B sheet.py; python -B sheet.py --lookahead`.
- Tables: tables/funnel.csv, tables/scenes_{D,H,WD,WH}.csv (no outcome columns).
- **今の場面探しが見ている:** 週・日・4時間の向き、波の50%戻し、4時間足の帯（入れ替わり・3回以上）、1時間足の実体の抜け。
  **見ていない:** 下位足の型（二つ底・三尊など）、斜めの線、狭まる形、平均線・MACD・RSI（絵にはある）、ファンダ・指標（絵にはある）、もうけ÷損と壁（数は出すが外さない）。

## Dow label fix (code/dow.py; sheet20 is unchanged)
Cause: sheet20 confirms a swing only after a reversal of 2-3 x ATR. After large moves (ATR jumps) no swing was confirmed for 34-58 bars, the last
label stayed "HH" and the base to break stayed far away (daily 130.39). Fix: the rule the owner confirmed (M166): 5 bars each side, the trend flips on a
body close beyond the last pullback low / rally high.
s08 H1: up -> down. s09 daily: up -> down. s10 daily: up -> down.

## Counts (2022-02-11..2024-01-31, 102.9 weeks, H1 closes 12,149)
direction 3,988. Then pullback / with level / scenes / scenes with level:
D 318 / 310 / 4 / 4 (0.04 a week) ; H 867 / 471 / 36 / 22 (0.35 and 0.21 a week)
WD 330 / 330 / 3 / 3 (0.03) ; WH 500 / 500 / 6 / 6 (0.06)
Owner's targets: big wave about one a week; small wave several a day. All four are below.

## Defects
1. (c) is almost always true for D / WD / WH (a 26-week window has many bands), and the shown band can lie on the target side of the entry
   (D 1 of 4, H 3 of 22), including the sample, where it is also target 1.
2. The weekly direction stays "down" from 2023-01 while price rallied 127 -> 145, because 151.94 was not exceeded. It blocks weekly-opposite buys.
3. The zigzag of the latest leg (D / H) has the same slow confirmation as the old Dow label.
4. The trigger can close far from the zone on a large bar, giving a wide stop (up to about 255 pips in D).
