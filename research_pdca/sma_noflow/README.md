# sma_noflow 「実験」: does skipping "no flow now" help the SMA signals?

study_gate.py not passed, not called. USDJPY 2022-02-11..2024-01-31 (used many times). Designer-AI eye, no separate checker. No stop/target or threshold search.

## Recognition (tables/share_on.csv, missed_coverage.csv, e3_boxes.csv, verdicts.csv)
- On: N1 7.5%, N2 11.6% of H4 bars; N3 40.0% of H1 bars (flat 39.9%, tangled 1.3%).
- 12 missed stretches, >=50% of bars while known: N1 0, N2 0, N3 3. N2 painted in hindsight: 5.
- E3: 27 boxes, median 74% over when known. By eye: range 12, unclear 11, not 4.

## Trades (tables/rows.csv, random_removal.csv; unfiltered equals sma_1h)
- old: removed N1 8 (6-2, +209), N2 17 (12-5, +478), N3 0. Kept pips fall from -1,059 to -1,268 / -1,537. p = 0.90 / 0.98.
- G1a: removed N1 1 (+89), N2 2 (+159), N3 0.
- None of the 6 cells meets PREREG "helps". Removed trades were not worse than kept ones. Samples too small to say they are better.
- N3 removes nothing: flat 75 is already excluded by the signal's slope rule; tangled never coincided with a signal.

## Sees / does not see
Sees: closes, highs, lows, ATR14, small turns (E2/E3), SMA20/75. Does not see: horizontal lines as such, wave order, higher than H4, news.

## Run (code/)
pics.py; verdicts.py; split.py; trade_pics.py. Pictures: docs/research/round111/.
