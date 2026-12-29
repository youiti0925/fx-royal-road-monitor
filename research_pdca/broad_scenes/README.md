# broad_scenes (実験 / EXPERIMENT): broad scenes, every condition recorded as a fact. No outcomes, no win rates.
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md. My numbers: ASSUMPTIONS.csv. Not the royal-road verification; study_gate not used.

- 資料の必須 45 項目のうち、入っている 11・半分 26・入っていない 8（K25 K27 K39 K41 K48 K49 K50 K59）。"入っている" = recorded per scene. CONDITIONS_USED.csv.
- USDJPY 2022-02-11..2024-01-31. BIG 722 scenes (7.0 a week; target about 1). SMALL 2,990 (5.8 a weekday; target several a day).
- Scenes are not independent: BIG 722 share 179 different leg ends, SMALL 2,990 share 705 (column scene_no_same_leg_end).
- Rebuild: `cd code; python -B broad.py BIG; python -B broad.py SMALL; python -B dist.py; python -B columns.py; python -B write_conditions.py`.
  Cut-off check: `python -B broad.py BIG --cut` / `SMALL --cut` (20 of 20 identical for both).
- tables/: scenes_{BIG,SMALL}.csv, columns.csv (column -> CORE id), frequency.csv, funnel_*.csv, distribution.csv, numbers.csv, cutcheck_*.csv.
- **見ている:** 週・日・4時間・1時間の向き、波の戻り、入れ替わりの帯、帯の当たり、持ち主の斜め線、壁、きりのいい値段、5分足の二つ底・二つ天井、もうけ÷損、平均線・MACD・RSI、24時間の値幅、米の発表時刻、158-162、米日金利差、時刻・曜日。
  **見ていない:** 三尊などほかの型、狭まる形、抜けの3サイン、ローソク足の名前、日銀・日本の指標・要人発言、中銀の姿勢、ボリンジャー。

## Limits
1. The direction rule has no range state: daily is never "range", so the M164 case (daily range) cannot be separated.
2. Weekly direction is unknown in 29% of scenes (first break 2022-09).
3. Few ○ on the material's core points: zone 50-61.8 is 8% (BIG) / 9% (SMALL); three axes 8 / 1 scenes.
4. No variety: H4 (BIG) / H1 (SMALL) direction, 158-162 band (all no), Japan events (all unknown).
5. Same two years used many times; any later "best ○ group" needs a check elsewhere.
