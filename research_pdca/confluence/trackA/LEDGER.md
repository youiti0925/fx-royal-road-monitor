# Track A ledger (append only). Data: development only, before 2024-01-01.

2022-23 and parts of 2024-26 were seen in earlier studies of other rules; gotobi is known on all of 2015-23.

| id | time_utc | script | sha | cell | purpose | n | win | be | net03 | net08 | net15 | t | seen_before | note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E0 | design | - | - | - | diagnostic | - | - | - | - | - | - | - | n | copied from DESIGN section 7: design-time quality check parsed 2023 files whole (locked rows 2024-01-01..05 read into memory, stopped by assert before output); second script read timestamps only |
| A001 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L7 | 12985 | 60.0 | 49.3 | +6.19 | +5.69 | +4.99 | +15.11 | n | synthetic data plant0 |
| A002 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L7 | 11543 | 60.6 | 48.9 | +7.33 | +6.83 | +6.13 | +16.07 | n | synthetic data plant0 |
| A003 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 1577 | 48.3 | 50.1 | -1.90 | -2.40 | -3.10 | -1.18 | n | synthetic data rw0 |
| A004 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 1563 | 49.5 | 51.0 | -1.90 | -2.40 | -3.10 | -1.18 | n | synthetic data rw0 |
| A005 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 259 | 44.0 | 48.4 | -2.97 | -3.47 | -4.17 | -1.08 | n | synthetic data rw1 |
| A006 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 0 | - | - | - | - | - | - | n | synthetic data rw1 |
| A007 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 3142 | 49.7 | 49.9 | -0.11 | -0.61 | -1.31 | -0.56 | n | synthetic data rw2 |
| A008 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 3242 | 48.8 | 50.6 | -1.29 | -1.79 | -2.49 | -1.63 | n | synthetic data rw2 |
| A009 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 1201 | 49.2 | 51.0 | -1.36 | -1.86 | -2.56 | -1.15 | n | synthetic data rw3 |
| A010 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 861 | 48.0 | 49.9 | -1.64 | -2.14 | -2.84 | -1.26 | n | synthetic data rw3 |
| A011 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 628 | 51.8 | 50.9 | +1.22 | +0.72 | +0.02 | +0.33 | n | synthetic data rw4 |
| A012 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 773 | 49.7 | 51.1 | -1.85 | -2.35 | -3.05 | -0.73 | n | synthetic data rw4 |
| A013 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 0 | - | - | - | - | - | - | n | synthetic data rw5 |
| A014 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 3 | 33.3 | 36.4 | -1.60 | -2.10 | -2.80 | -0.09 | n | synthetic data rw5 |
| A015 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 2953 | 48.4 | 50.0 | -1.65 | -2.15 | -2.85 | -2.01 | n | synthetic data rw6 |
| A016 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 2934 | 48.9 | 49.7 | -0.98 | -1.48 | -2.18 | -1.18 | n | synthetic data rw6 |
| A017 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 498 | 48.2 | 49.9 | -1.04 | -1.54 | -2.24 | -0.73 | n | synthetic data rw7 |
| A018 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 1620 | 50.4 | 50.6 | -0.14 | -0.64 | -1.34 | -0.13 | n | synthetic data rw7 |
| A019 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 436 | 48.4 | 49.3 | -0.77 | -1.27 | -1.97 | -0.56 | n | synthetic data rw8 |
| A020 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 357 | 49.3 | 50.5 | -1.04 | -1.54 | -2.24 | -0.51 | n | synthetic data rw8 |
| A021 | 2026-12-23T15:46 | wf.py+report.py | d4062df | LOG S10 real | leak test L6 | 2784 | 49.4 | 49.6 | -0.23 | -0.73 | -1.43 | -0.40 | n | synthetic data rw9 |
| A022 | 2026-12-23T15:46 | wf.py+report.py | d4062df | GBM S10 real | leak test L6 | 1424 | 50.4 | 50.8 | -0.42 | -0.92 | -1.62 | -0.27 | n | synthetic data rw9 |
| A023 | 2026-12-23T16:09 | wf.py+report.py | d4062df | LOG S10 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5042/0.5042/0.5025 |
| A024 | 2026-12-23T16:09 | wf.py+report.py | d4062df | LOG S15 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5099/0.5101/0.5088 |
| A025 | 2026-12-23T16:09 | wf.py+report.py | d4062df | LOG S07 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5113/0.5112/0.5093 |
| A026 | 2026-12-23T16:09 | wf.py+report.py | d4062df | GBM S10 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5095/0.5099/0.5054 |
| A027 | 2026-12-23T16:09 | wf.py+report.py | d4062df | GBM S15 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5140/0.5135/0.5130 |
| A028 | 2026-12-23T16:09 | wf.py+report.py | d4062df | GBM S07 | leak test L3 | - | - | - | - | - | - | - | n | AUC only: 0.5176/0.5174/0.5154 |
| A029 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 | primary | 61 | 42.6 | 55.2 | -6.74 | -7.24 | -7.94 | -1.76 | n | gates failed: A1 A2 A3 A4 A5 A6 A7 A8 |
| A030 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 time | control | 368 | 48.1 | 50.8 | -1.79 | -2.29 | -2.99 | -0.84 | n |  |
| A031 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf00 | control | 0 | - | - | - | - | - | - | n |  |
| A032 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf01 | control | 0 | - | - | - | - | - | - | n |  |
| A033 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf02 | control | 189 | 47.1 | 51.2 | -2.89 | -3.39 | -4.09 | -1.14 | n |  |
| A034 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf03 | control | 2301 | 50.8 | 50.9 | -0.03 | -0.53 | -1.23 | -0.04 | n |  |
| A035 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf04 | control | 253 | 48.6 | 50.0 | -0.96 | -1.46 | -2.16 | -0.36 | n |  |
| A036 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf05 | control | 250 | 47.6 | 49.9 | -1.55 | -2.05 | -2.75 | -0.78 | n |  |
| A037 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf06 | control | 138 | 45.7 | 49.5 | -2.51 | -3.01 | -3.71 | -1.04 | n |  |
| A038 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf07 | control | 422 | 46.2 | 49.8 | -3.15 | -3.65 | -4.35 | -1.38 | n |  |
| A039 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf08 | control | 1233 | 47.2 | 50.8 | -2.49 | -2.99 | -3.69 | -2.03 | n |  |
| A040 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf09 | control | 0 | - | - | - | - | - | - | n |  |
| A041 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf10 | control | 810 | 51.7 | 50.4 | +0.78 | +0.28 | -0.42 | +0.68 | n |  |
| A042 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf11 | control | 530 | 47.4 | 51.3 | -2.61 | -3.11 | -3.81 | -1.34 | n |  |
| A043 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf12 | control | 0 | - | - | - | - | - | - | n |  |
| A044 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf13 | control | 605 | 53.9 | 50.2 | +2.61 | +2.11 | +1.41 | +1.45 | n |  |
| A045 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf14 | control | 1399 | 48.4 | 50.1 | -1.07 | -1.57 | -2.27 | -1.24 | n |  |
| A046 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf15 | control | 0 | - | - | - | - | - | - | n |  |
| A047 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf16 | control | 0 | - | - | - | - | - | - | n |  |
| A048 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf17 | control | 597 | 50.4 | 50.7 | -0.17 | -0.67 | -1.37 | -0.11 | n |  |
| A049 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf18 | control | 464 | 53.7 | 49.7 | +3.64 | +3.14 | +2.44 | +1.32 | n |  |
| A050 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S10 shuf19 | control | 926 | 48.7 | 50.5 | -1.45 | -1.95 | -2.65 | -0.83 | n |  |
| A051 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S15 | primary | 0 | - | - | - | - | - | - | n | gates failed: A1 A2 A3 A4 A5 A6 A7 A8 |
| A052 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S15 time | control | 581 | 55.1 | 47.8 | +2.57 | +2.07 | +1.37 | +2.20 | n |  |
| A053 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S07 | primary | 0 | - | - | - | - | - | - | n | gates failed: A1 A2 A3 A4 A5 A6 A7 A8 |
| A054 | 2026-12-23T17:04 | wf.py+report.py | d4062df | LOG S07 time | control | 76 | 47.4 | 61.0 | -5.51 | -6.01 | -6.71 | -2.21 | n |  |
| A055 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 | primary | 1152 | 52.1 | 50.2 | +1.10 | +0.60 | -0.10 | +0.92 | n | gates failed: A2 A3 A5 A6 A7 |
| A056 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 time | control | 0 | - | - | - | - | - | - | n |  |
| A057 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf00 | control | 12 | 41.7 | 56.1 | -7.42 | -7.92 | -8.62 | -1.18 | n |  |
| A058 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf01 | control | 672 | 48.7 | 51.0 | -1.50 | -2.00 | -2.70 | -1.01 | n |  |
| A059 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf02 | control | 0 | - | - | - | - | - | - | n |  |
| A060 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf03 | control | 2703 | 48.4 | 49.9 | -1.10 | -1.60 | -2.30 | -1.48 | n |  |
| A061 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf04 | control | 0 | - | - | - | - | - | - | n |  |
| A062 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf05 | control | 203 | 51.2 | 49.5 | +1.25 | +0.75 | +0.05 | +0.44 | n |  |
| A063 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf06 | control | 1513 | 48.9 | 50.8 | -1.32 | -1.82 | -2.52 | -1.26 | n |  |
| A064 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf07 | control | 62 | 30.6 | 53.5 | -14.96 | -15.46 | -16.16 | -3.53 | n |  |
| A065 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf08 | control | 215 | 47.0 | 49.6 | -2.06 | -2.56 | -3.26 | -0.81 | n |  |
| A066 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf09 | control | 274 | 49.3 | 51.4 | -1.63 | -2.13 | -2.83 | -0.49 | n |  |
| A067 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf10 | control | 76 | 53.9 | 48.8 | +3.63 | +3.13 | +2.43 | +0.77 | n |  |
| A068 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf11 | control | 335 | 43.9 | 51.6 | -5.55 | -6.05 | -6.75 | -2.42 | n |  |
| A069 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf12 | control | 0 | - | - | - | - | - | - | n |  |
| A070 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf13 | control | 1528 | 49.5 | 49.9 | -0.29 | -0.79 | -1.49 | -0.51 | n |  |
| A071 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf14 | control | 0 | - | - | - | - | - | - | n |  |
| A072 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf15 | control | 384 | 44.5 | 51.5 | -5.98 | -6.48 | -7.18 | -2.56 | n |  |
| A073 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf16 | control | 0 | - | - | - | - | - | - | n |  |
| A074 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf17 | control | 284 | 48.6 | 50.6 | -1.28 | -1.78 | -2.48 | -0.71 | n |  |
| A075 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf18 | control | 497 | 48.9 | 50.1 | -1.05 | -1.55 | -2.25 | -0.58 | n |  |
| A076 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S10 shuf19 | control | 515 | 48.0 | 50.1 | -1.95 | -2.45 | -3.15 | -0.72 | n |  |
| A077 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S15 | primary | 1275 | 49.6 | 48.8 | +0.29 | -0.21 | -0.91 | +0.30 | n | gates failed: A1 A2 A3 A5 A6 A7 A8 |
| A078 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S15 time | control | 2183 | 49.5 | 47.0 | +1.07 | +0.57 | -0.13 | +1.05 | n |  |
| A079 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S07 | primary | 0 | - | - | - | - | - | - | n | gates failed: A1 A2 A3 A4 A5 A6 A7 A8 |
| A080 | 2026-12-23T17:04 | wf.py+report.py | d4062df | GBM S07 time | control | 0 | - | - | - | - | - | - | n |  |
| A081 | 2026-12-23T17:04 | leak.py labels | d4062df | labels (all rows) | diagnostic | 995450 | - | - | - | - | - | - | n | mid-price gross, both sides, real data 2015-23: S10 -0.0005 R, S15 +0.0022 R, S07 -0.0012 R; second implementation 0 mismatches on 2000 rows x 3 |
| A082 | 2026-12-23T17:04 | synth.py calib | d4062df | planted drift (USDJPY synthetic) | diagnostic | - | - | - | - | - | - | - | n | synthetic only: aligned gross R at k=0.0005/0.001/0.002 = +0.068/+0.146/+0.313; k=0.001 used |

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
