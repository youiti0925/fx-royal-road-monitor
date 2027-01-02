# run_cut2: near stop at the neckline + 'no force' exits. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results; not changed).
Run in code/: python -B rc2.py SIZE (big, small, tiny; needs the entry3 caches), report.py, pics.py, check.py SIZE N.
**Sees:** entry3's lines and shapes, the neckline, swing lows / highs after entry, F1 time, F2 MACD histogram, F3 best open profit, W 24 h approach.
**Does not see:** higher-timeframe direction, waves, Fibonacci, RR >= 2 filter, candle patterns, news, time of day.

## Result (all cells: tables/report_lines.txt, rows_*.csv, halves_*.csv, trades_*.csv)
- RC reproduced trade by trade at all sizes (small E2 45 / +281, tiny E2 237 / -711).
- 84 row cells (both years), 336 half-year cells. p < 0.05 in 7 (about 4 by luck). Positive in all four half-years: none. Distinguishable from chance (p < 0.05/84, both years +): none.
- N makes the average loss smaller (small E2 19.0 -> 13.2 pips) and the win rate lower (31% -> 23%). Net: small E2 +281 -> +252; tiny E2 -711 -> -517; big E2 -83 -> -155.
- Cut-off check: 20 trades identical (tables/check.txt).

## Pictures (docs/research/round134/run_cut2_1..8.png), AI's eye, owner has not judged
A person would likely get out there: #2 #3 #5 #7 #8 (#3 #8 later than planned). Arguable: #1 (three bars, armed by a wick), #6 (price then went far the trade's way).
No: #4 (one bar, +1, armed by a 6 pip move).

## Defects
1. Exit is on a bar close and filled at the next open: loss is larger than the planned "負けたら" figure (neck exits, median overshoot: big 12, small 2.4, tiny 1.2 pips).
2. Far stop still hit intrabar on fast moves (largest losses; big E2 -129 on 2022-11-10).
3. Neck distance is tiny for many entries (tiny E2a: 281 of 615 at <= 1 pip): N and F3 then react to noise; cost about 1 pip.
4. Trade lists differ between rows (one open per band; W removes signals).
5. F1 almost never fires (RC or N exits first).
6. W cuts big-size counts to 1-9 trades. W was found on this same data (on E1 above all); its rows are not a test.
7. All exits, N, F, W are AI assumptions; E1 is not in the materials. entry3 / run_cut defects inherited. Random baseline matches holding time, which depends on the outcome.
