# triple_dir: Dow-state direction on the same two years. 実験 (study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Diagnosis, not a candidate. Rules: PREREG.md (written before results, not changed).
Run in code/: python -B td.py SIZE (needs run_cut2's world caches in the scratchpad), report.py, pics.py, check.py.
**Sees:** entry3's horizontal bands and double bottom/top, Dow state of H4 / H1 / daily swings (2 x ATR), staircase exit (and neckline exit for E2a/E2).
**Does not see:** K14 body-close trend break, range as its own state, Fibonacci, slanted lines, other shapes, news, time of day.

## Result (all cells: tables/report_lines.txt; rows_*.csv, halves_*.csv, trades_*.csv, wcross_*.csv)
- RC+N and RC+N+W reproduced run_cut2 trade by trade (small E2 47 / +252, small E1 184 / +34).
- "With the direction" beats "against" in BOTH years in 0 of 18 cases (2 sizes x 3 entries x D1/D2/D3). Against beats with in both years: small 2 of 9, big 6 of 9.
- Small E1: none 184t 46W +34; D1 65t 14W -347; D2 67t 15W -169; D1+D2 19t 3W -169; D3+D1 31t 7W -252; against D1 53t 14W +180; D1 none 66t 18W +201; W 56t 17W +402.
- W is not D1: of W's 56 small E1 trades 19 are with D1, 13 against, 24 none.
- 48 row cells: p < 0.05 in 2 (both W rows; about 2.4 expected by luck). Positive in all four half-years: none. Distinguishable from chance: none.
- Cut-off check: 20 trades identical (tables/check.txt).

## Pictures (docs/research/round137/triple_dir_{with,against}_1..4.png), AI's eye, owner has not judged
Label fits what is seen: with_1, with_2, with_3, against_4. Does not: with_4 (says down; a 3.7 yen rise sits right before the entry).
Doubtful: against_1, against_3 (says up; price looks sideways after a fall). against_2: H4 "down" fits, H1 "up" does not (last H1 marks are 5 days old).

## Defects
1. Swing marks lag: a mark is known only after a 2 x ATR move, so the state can describe an earlier leg (with_4, against_2).
2. State uses only the last two highs and lows; K14 is not applied.
3. Daily state is "unknown" for 10.6% of bars (no data before 2022-02-11 used).
4. D filters leave few trades (big: 0-17 per cell).
5. E1 is not in the materials; exits, N, W, swing size, which frame rules are AI assumptions. Band + double bottom/top is not the K29 triple (no Fibonacci). run_cut2 / entry3 defects inherited.
