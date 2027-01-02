# sheet20 (実験 / EXPERIMENT): 20 decision pictures in the v2 format, no marks, no results
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. Rules: PREREG.md.

- Pictures: ../../docs/research/sheet20/s01.png … s20.png. Scene list: tables/scenes.csv. Computed numbers: tables/facts.csv.
- **Readers must not open** tables/outcomes_KEEP_FROM_READERS.csv, research_pdca/eye_test2 (tables/answers hold results) or zone_shape/tables.
  Copy only the 20 pictures (plus CORE.csv's 45 items) outside the repo before marking.
- Rebuild: `cd code; python -B scenes.py; python -B gen.py; python -B write_tables.py; python -B outcome.py`.
  Checks: `python -B gen.py --v2` (v2 sample scene), `python -B gen.py --lookahead s01 …`.
- 資料の必須 45 項目のうち、入っている 26・半分 15・入っていない 4(K03 K25 K39 K59)。全部の条件での評価ではない。CONDITIONS_USED.csv.
- **今の絵が見ている:** 週・日・4時間・1時間・5分の足、平均線、MACD、RSI、ダウ、戻し%、帯の当たり回数、斜めの線、二つ底/天井、米の発表時刻、10年金利。
  **見ていない:** 日銀と日本の指標、要人の発言、中銀の姿勢、通貨の強弱、ボリンジャー、狭まる形、二つ底/天井以外の形。

## Must-pass on the v2 scene (2023-09-21 20:05 UTC buy)
Same: bottoms 147.430/147.443, neckline 147.544, entry 147.604, stop 147.412, T1 147.658, T2 147.870, wall 147.87 (+26.6 pips),
daily retrace 10.2%, H1 averages 147.966/147.854, H4 line (9/1 start, 3 touches, broken 9/18), pullback 147.472.
Different:
- T2 / wall: only after adding "the band also holds a daily swing point". With "3+ touches" alone the computed target 2 is 147.75-147.82
  (highs of 9/5, 9/13, 9/18), which v2's hand pick skipped. The rule was chosen on this scene.
- Ceiling band touches 4 (v2: 5): touches closer than 4 H4 bars are counted once.
- Floor band 147.505-147.566 computed (v2 by hand: 147.43-147.50).
- v2 said no US release nearby and listed rates 4.35 / 0.64: same. The last FOMC is 9/21 03:00 JST.

## Left out compared with v2
Section ⑥ "after", section ⑦ marks and tables, judgement words in titles, the narrowing shape (v2 drew it by eye), hand-written remarks.

## Defects
1. Data start 2022-02-11: early scenes (s01-s04) have few weekly / daily bars; Dow, averages or the daily wave show "判定できない".
2. Daily / weekly and H4 / H1 Dow come from a zigzag rule of mine; it will not always match a human eye.
3. The clock in ff_usd_2022_2024jan.csv is broken for part of the rows (already noted in news_surprise/code/build.py). The pictures use
   news_surprise/data/events.csv, which build.py derived from it: dates checked against independent schedules, times are each release's usual New York time.
4. The candidates themselves come from data used many times. The 20 confirm nothing.
