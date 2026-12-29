【条件の点検】資料の必須 45 項目のうち、入っている 10・半分 27・入っていない 8。 ※全部の条件での評価ではない。 入っていない: K25 K27 K39 K41 K48 K49 K50 K59
# broad_outcome (実験 / EXPERIMENT; not the royal-road verification; study_gate NOT passed)
観測専用 / READY通知不可 / 売買未使用. Rules: PREREG.md (written before any outcome). My choices: ASSUMPTIONS.csv. USDJPY 2022-02..2024-01, used dozens of times.

Headline exit X3 (half at target 1, stop to entry, rest at target 2), 10,000 units, after cost.
- BIG all scenes: 700 trades, 314-386, 44.9% (break-even 45.3%), -271.8 pips, -27,180 yen.
- SMALL all scenes: 2,962 trades, 1,326-1,636, 44.8% (break-even 47.8%), -3,589.2 pips, -358,915 yen.
- ○ count does not show a usable rise (BIG flat; SMALL 37% -> 50% but break-even also rises). No 70% band.
- Year-1 rule -> year 2: BIG "向き full" 48.1% (+30 pips); SMALL "助け full" 59.4% (+293 pips). A lead only.
- Many flagged facts move the win rate by moving the target distance (reward/risk, wall distance), not the money.

Rebuild: python -B code/run.py ; python -B code/run.py --check ; python -B code/chart.py
tables/: baseline, exit_reasons, per_fact, flags, flag_count, score_bands, score_trend, groups, axis_count, rule, rule_candidates_year1,
trades_{BIG,SMALL}, score_{BIG,SMALL}, skipped_holes, cutcheck. Chart: docs/research/broad_outcome/score_bands.png
Not done: the 8 missing items; trade-by-trade review (K59); any other period or pair; no sheet20-style pictures; RESULTS_LEDGER not written.
