# Blind rebuild 2 from rule_spec/RULE.md (written before opening any reference file)

Trades: P1 (2022-02-11..2023-01-31) 56, P2 (2023-02-01..2024-01-31) 78, P3 (2024-02-01..2025-06-30) 75.
Lists: tables/trades_P{1,2,3}.csv (signal time, side, frame, wave start/end, entry d0/d1, stop, target).
Pips: NOT computed. study_gate.require() refuses (no PREREG, OWNER_APPROVAL, FIDELITY, SOURCES, ASSUMPTIONS).
Section J exits are written in code/results.py but have never run past the gate (untested).

## Where the rule does not say (literal reading taken)
1. (27, 28) The rule does not say whether "old end bar" on a flip is the end bar before or after this bar's update. Used: after.
2. (48, 54) The rule does not say whether a wave whose visit ended by death is used up. Used: yes.
3. (14, 15, 60) The rule does not say what to do if ATR is "none" at a signal bar. Used: no trade.
4. (7, 11) The rule does not say how a 4h/daily bar end is converted on a DST switch. Used: next New York wall-clock boundary.
5. (J) The rule does not say which "entry time" a trade list shows. Listed: signal time and both entry-minute times.
6. (4, 5) The rule gives different read ends per period. Used literally: P1, P2 read to 2024-02-01; P3 to 2025-07-01.
7. (38, 39) The rule does not say again that troughs in 39 must be "known" ones (37). Used: known only.
8. (61) The rule does not say whether the visit end keeps extending after a failed signal. It has no effect (66).

## Comparison (added after the lists above were written; no code in rebuild.py changed)
Matched 56/56, 78/78, 75/75 (same signal time, side, frame). Missing 0, extra 0.
P1, P2 reference files hold no prices: stop/target not checkable there.
P3: wave start/end, signal close, entry (both delays), touch end, visit end identical 75/75.
P3 stop/target: equal to the reference after rounding to 3 decimals (see the last run of code/compare.py).
Pips: not compared (gate refuses).

## Sentences to fix in RULE.md
- 62: add "計算は丸めません。confirm_2024 の trades.csv に書く損切り・利確は小数 3 桁に丸めた表示です。"
- 27/28: add "新しい端の足を探す『古い端の足』は、この足で端を延ばした後の端の足です。"
- 48: add "訪れが『波が死んだ』で終わった波も使用済みです。"
- 60: add "ATR が「なし」の合図の足では、その訪れは取引なしです。"
- K: add which variant the reference lists are: zone_year2 の行 "E2 push s786"。
