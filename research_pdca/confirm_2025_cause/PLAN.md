# Why the 2025-07.. confirmation failed: plan (experiment; descriptive only)

Written before any number of this study. `study_gate.py` not passed.
No new entry, exit, filter or parameter is evaluated on 2025-07+. No shape is chosen or tuned. USDJPY only.
`fxcm_m1_holdout` and `fxcm_m1_old` are not opened.

1. Quarter table 2022-02..2026-12 (original files only, not the gap fill): net move (last daily close - first daily
   open), sum of daily ranges, |net|/sum, 20-day-average crossings of the daily close, average daily range, share of
   days whose close-to-close move agrees with the 20-day side known the day before, clean v2 waves per wave frame
   (counted when first seen), half-pullback visits and the share reaching the wave extreme before the wave start
   (15m bid bars after the touch bar; both in one bar = start first), the no-skill share for the same distances
   (mean (C-a)/(z-a)), weekdays with no bars. Same measures per period.
2. Registered trade lists only: side, wave frame, month, stop/target, losing shorts against the daily chart,
   worst 10, relation to the data holes. Exit times are not in the lists; they are rebuilt by running the registered
   code unchanged and checked against the lists to 0.01 pip.
3. Missing weeks: HEAD/GET of the weekly URL in `scripts/fetch_fxcm_m1.py`; save to `data/ohlc/fxcm_m1_gapfill/`.
   No result is computed with them.
4. Compare 2024-02..2025-06 quarters with 2025-07+; read the earlier confirmation's own rules.
Pictures: `docs/research/round91/`.
