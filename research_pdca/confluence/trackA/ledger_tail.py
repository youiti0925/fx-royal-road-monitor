import report as R
R.ledger([dict(script='leak.py labels', cell='labels (all rows)', purpose='diagnostic', n=995450,
               note='mid-price gross, both sides, real data 2015-23: S10 -0.0005 R, S15 +0.0022 R, S07 -0.0012 R; second implementation 0 mismatches on 2000 rows x 3'),
          dict(script='synth.py calib', cell='planted drift (USDJPY synthetic)', purpose='diagnostic',
               note='synthetic only: aligned gross R at k=0.0005/0.001/0.002 = +0.068/+0.146/+0.313; k=0.001 used')])
with open(R.LEDGER, 'a') as fh:
    fh.write('''
## Runs that printed no performance, failed runs
- L1/L2 (leak.py l12): first attempt of part 0 was killed for lack of memory (shared with another agent's job); a second launch hung in a wait loop and was killed; third launch ran. 20 + 20 cuts, 0 differences.
- L1 sensitivity (lead.py), L5 (l5.py), L8 (leak.py l8): no performance.

## Deviations from DESIGN.md (all decided before any real-data walk-forward result was seen, except D14)
- D1 Code, caches, venv and ledger are in trackA/ (not code/, out/, confluence/.venv, LEDGER.csv), as the task asked.
- D2 L6 random walk: every M1 mid return gets its own random sign, shared by all pairs at the same minute (design wording "per day block" would have kept intraday autocorrelation). L6 and L7 were run for shape S10 only (LOG and GBM), L7 on one seed.
- D3 L7 planted edge: state = sign of the last 8 h return at each decision time, drift 0.001 U per minute (measured +0.146 R gross on the aligned side).
- D4 SHUF: whole weeks permuted within the same calendar year (so one model per year can be shared by folds and no future year enters training). Whole pipeline including selection uses shuffled outcomes; because that often does not trade, gate A6 compares against a second reading: the shuffled models traded in the cell's own years at the cell's own top fraction. Both are printed.
- D5 L1/L2: the 40 cut times are shared by all 7 pairs; cuts drawn after 2016-06.
- D6 ATR and RSI use Wilder smoothing. ATR percentile needs at least 60 days (of 250). Bollinger width percentile: H1, past 500 bars, at least 100.
- D7 "share of other pairs' H4 states agreeing": state times the sign of the currency overlap with this pair; pairs with no shared currency count as not agreeing.
- D8 Cross-pair lead/lag: implied return = base strength minus quote strength from the other pairs, U-scaled.
- D9 Gotobi flag and Tokyo clock use the UTC date of the decision time.
- D10 LOG: one-hot for pair, weekday, slot; own Newton solver (same penalised objective as sklearn). Winsor limits from a regular subsample of up to about 200,000 training rows.
- D11 Gate t = smaller of pips-t and R-t, each the smaller of day and week clustering. Cut selection uses day-clustered t of R at 0.8 and needs mean above 0.
- D12 Row overlap weights are computed per pair, side and shape from actual holding times.
- D13 Prices/ratios clipped to +-10; RSI-50, counts, ages and clock columns are not clipped.
- D14 report.py was edited once before the first real report, only to print a note for cells without SHUF runs (design: S10 plus cells that pass the other gates; none passed).
''')
