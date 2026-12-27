# axis_count: how many grounds were present on every existing shape trade. 実験 (study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results, not changed). No filtering.
Run in code/: python -B ax.py ; check.py ; pics.py (need run_cut2 world caches in the scratchpad).
**Sees:** shape (entry3 double bottom/top at a band), H4 Fibonacci retracement of the last leg, flip of that band, H4 L1 direction. **Does not see:** 'held twice / broken strongly' (K36), slanted lines, other shapes, news, time of day.

## Result (tables/report_lines.txt, splits.csv, trades.csv)
- Triple_dir lists reproduced trade by trade (small E1 184 / +34).
- More grounds -> better: NO in all 12 tests (6 size x entry, 2 counts). Slopes negative in both years except small E2a year 2 (+1 pip).
- A, C and direction all present: small E1 3, E2a 2, E2 1 (0.01-0.03/week), big 0. All 6 lost. Materials' B+A+C: 9 rows, all lost. Few distinct occasions.
- A present: small E1 14 of 184, big 1 of 48, 0 of 21, 0 of 12. Retracement >= 100%: small E1 59 of 184.
- Cut-off check: 20 of 20 identical (tables/check.txt).
- Cells: 288 split cells + 234 retracement-bin cells + 36 slope p-values. Trades overlap across entries.

## Pictures (docs/research/round139/, AI's eye; owner has not judged)
three_1/2: same shape on one day (E1 and E2). Leg is a fair one; the band was crossed back and forth, so 'floor -> ceiling' is weak.
three_3: clean flip; a person might start the leg at the 5/9 high (retracement still about 52%).
zero_1: no leg (start of data). zero_2: leg is stale (price went through its start); a person would not measure it. zero_3: leg spans a data hole.

## Defects
1. The leg rule often picks a small or stale leg (<0% or >=100% in 87 of 184 small E1).
2. A high/low is known only after a 2 x ATR move.
3. C has no 'held twice / broken strongly'; passes lines the price crossed many times.
4. Minute data has a hole 2023-06-30 20:58 .. 07-09 21:16 (affects earlier studies on this window too).
5. No H4 swings in the first days (no data before 2022-02-11).
6. First run wrote three output files into triple_dir/tables (imported HERE); tracked report_lines.txt restored with git, two new files removed, then re-run with the same rules.
