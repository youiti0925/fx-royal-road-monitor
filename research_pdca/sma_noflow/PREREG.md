# PREREG 「実験」 — written 2026-12-27T13:35Z, before any trade was split by N1 / N2 / N3

study_gate.py has not passed and is not called. USDJPY 2022-02-11..2024-01-31, used many times before. Already seen: unfiltered old and G1a results (sma_1h); the recognition numbers and pictures of N1-N3 (tables/share_on.csv, missed_coverage.csv, verdicts.csv). Not seen: any outcome split by N.

## Rules
- N1, N2, N3: ../ASSUMPTIONS.csv, code/noflow.py, code/split.py. State is read at the close of the 1H signal candle (closed bars only). No thresholds will be changed after counting.
- Signals: "old" (sma_1h middle reading) and "G1a", exactly as coded (code of sma_1h imported read-only). Stop S1, target 1:1, fills and costs as sma_1h. No stop/target search.
- Skip = the trade is taken out of the unfiltered list (kept + removed = unfiltered). For G1a, secondary row only: skipped signals do not occupy the one-position slot, so later signals may be taken ("G1a re-selected").
- Unfiltered rows must equal sma_1h (old 142 +389 / 158 -1448; G1a 36 -89 / 35 -93), else stop.

## Fixed comparison
For each of 2 methods x 3 N, per year and both years: unfiltered, kept, removed (entries, wins, losses, win rate, pips, yen at 10,000 units).
Random baseline: remove the same number of trades at random from that year's unfiltered list (both years: same number per year), 1,000 draws, seed 111. Improvement = kept pips - unfiltered pips. Mean, 95th percentile, p = share of draws >= real improvement.

## "Helps" means all of
1. removed pips < 0 in both years;
2. removed win rate below kept win rate in both years;
3. both-years random-removal p < 0.05;
4. at least 10 removed trades in each year (fewer = "too few to tell").
6 method x N cells: by chance about 0.3 would pass test 3. Passing would only make a candidate; it confirms nothing on these years.
