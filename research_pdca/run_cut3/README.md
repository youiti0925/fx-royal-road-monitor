# run_cut3: the 2x room test (K56) put back against the near exit (neckline). 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B rc3.py SIZE (big, small, tiny; needs the entry3 caches), report.py, pics.py, check.py SIZE N.
**Sees:** entry3's lines and shapes, neckline, next opposite band / nearest known swing of the line timeframe (entry test only), swing lows / highs after entry, W 24 h approach, F3 best open profit.
**Does not see:** higher-timeframe direction, waves, Fibonacci, candle patterns, slanted lines, news, time of day, momentum other than F3.

## Result (all cells: tables/report_lines.txt, rows_*.csv, halves_*.csv, trades_*.csv)
- run_cut2 RC+N reproduced trade by trade, 3 sizes x 3 entries (small E2 47 / +252, tiny E2 238 / -517).
- K-taken beats K-refused (average pips) in both years: 0 of 9 size x entry.
- 54 row cells: positive in all four half-years none; distinguishable from chance none; p < 0.05 in 1 (small E3 refused; about 3 expected by luck).
- Small E2a: RC+N 94t +176, K 50t -73, refused 44t +249. Small E2: 47t +252, K 17t +86, refused 30t +167.
- Cut-off check: 20 trades identical (tables/check.txt).

## Pictures (docs/research/round135/run_cut3_1..8.png): would a person look at that place? AI's eye, owner has not judged
Yes: #2 #7. Arguable: #3 #4 #5 #6. No: #1 #8 (price had already traded well beyond that swing before entry).

## Defects
1. The planned loss is not what is lost: small E2a K, 44 of 45 losses were larger than the risk used (median risk 3.1, average loss 7.3): close-based exit, next-open fill.
2. T2 takes the nearest of ALL known swings: no age limit, already-broken swings count.
3. Neckline often within a pip or so of entry (tiny E2a K: 117 of 185 with risk_neck <= 1.5); the 0.5 ATR floor is an AI assumption.
4. Against the far backstop stop, few K trades have 2x room (small E2a 6 of 50).
5. Entries in the last minutes before the weekend close are allowed (picture 8: -29 on the Monday gap).
6. Counts are far below the owner's targets except tiny (small E2a K 0.10/day).
7. All of K except the 2.0 is an AI reading; exits are AI assumptions. entry3 / run_cut / run_cut2 defects inherited.
