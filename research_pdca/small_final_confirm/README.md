# E2 one-time confirmation, USDJPY 2025-07-01..2026-12-18 (実験 / EXPERIMENT)

【条件の点検】資料の必須 45 項目のうち、入っている 2・半分 14・入っていない 29。 ※全部の条件での評価ではない。
study_gate NOT passed. Not a royal-road test. Observation only, not used for trading.
Rule: ../small_final/CONFIRM_E2_PREREG.md. Outcome run once. No settings changed after seeing results.

## Headline E2+X3
- NET +29.6 pips = +2,960 yen (10,000 units).
- 44 trades, 30 wins, 14 losses, win rate 68.2%. Break-even win rate 65.0%. Avg win 7.5, avg loss 13.9 pips.
- Without best 5: -66.7 pips. Largest drawdown 112.3 pips. Worst losing run 5. Max open at once 2.
- 0.115 trades per weekday (384 weekdays); 0.146 per weekday with data (302).
- One scene per leg end: 39 trades, 27-12, 69.2%, +25.1 pips.
- Random entry: mean +55.8 (5%..95%: -98..+198), p = 0.63. Not better than random.

## Pass lines: FAIL
- Net > 0: PASS (+29.6).
- Win rate >= 60%: PASS (68.2%).
- Trades >= 50: FAIL (44). 70% win rate: NOT reached.

## Side results (context only, not the pre-registered main)
- E2+XT: +686.9 pips (+68,693 yen), 16-28, 36.4% (break-even 19.4%), without best 5 -70.9.
- E2+XM: +846.0 pips (+84,596 yen), 24-20, 54.5% (break-even 22.2%), without best 5 +88.2.
- E3+X3: cannot be computed (calendar ends 2024-01-31).
- E0+X3: -2,380.1 pips (-238,010 yen), 1751 trades, 836-915, 47.7%.
- E1+X3: -1,128.7 pips (-112,870 yen), 835 trades, 424-411, 50.8%.

## Monthly E2+X3 (pips, by entry month; months not listed = no trade)
2025: 07 +4.9, 08 +26.1, 09 +41.9, 11 +5.8, 12 +39.8
2026: 01 -3.1, 03 +9.2, 04 +15.7, 08 -13.9, 09 -69.1, 10 -28.2, 12 +0.6

## Data holes (tables/holes.csv) and skips
- 2025-07-11..07-27 (16 days), 2025-12-24..26, 2025-12-31..2026-01-02, 2026-05-01..08-09 (100 days), 2026-12-15 (1 hour).
- Every trade whose 3-day window meets one of them is skipped: 86 of 1,839 scenes, 4 of 48 E2 scenes (all 04-29/30 2026, before the 100-day hole).
- The 100-day hole was not in the rule. Indicators and directions run straight across it.
- Warm-up starts 2025-01-12 (file start) and has its own hole 2025-06-20..27. So early-period indicators are built on short data.

## Other
- US calendar ends 2024-01-31, yields file ends 2024-01. E2 uses neither.
- Cut-off check: 20 of 20 random E2+X3 trades identical with later data removed (tables/cutcheck.csv).
- Loader, period limits, the 2024-02 assert, year label and hole list are the only overrides (code/confirm.py). run.py and broad.py unchanged.
- random_baseline.csv: the empty second-year row from run.baseline() was removed (there is one period).
- This period had been used once before in another form (PREREG).
