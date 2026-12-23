# PDCA ledger: SWEEP and ORB (EURUSD)

Every countermeasure ever tried (kept or dropped) is appended here with cause, TRAIN and TEST numbers
before/after, and the decision.  TRAIN 2022-2023 (causes searched only here), TEST 2024-01..2025-06
(re-measure), CONFIRM 2025-07.. (locked, not opened).

Countermeasures tried so far: 8 (R1-S1, R1-S2, R1-O1, R1-O2, R2-S1, R2-S2, R2-O1, R2-O2; the combined runs are not counted as new tries)

## Baseline (reproduced unchanged; `python research_pdca/code/run_base.py`)

Choices where the specification was silent:

- Previous day = previous 17:00 NY day with at least 720 minutes of quotes, only if at most 4 calendar days earlier (no reference across a missing week; a stub day is not a reference day).
- Previous close-to-close direction = sign(close D-1 minus close D-2), bid; zero or unknown = no ORB trade.
- SWEEP: first qualifying event per level per day, searched inside 07:00-15:59 UTC only; both levels may trade; positions may overlap.
- SWEEP target distance must be >= 0.5 x risk measured from the actual entry quote; ORB target = entry +/- 1R from the actual entry quote.
- ORB: the first H1 close outside the range decides; if it disagrees with the previous day there is no trade that day. Needs >= 5 Asian H1 bars.
- Entry skipped if the next 1-minute bar is more than 60 min after the signal close, or the fill is already beyond the stop.
- Timeouts exit at the open of the first bar at/after the deadline; week end exits at the close of the week's last bar.
- Target fills at the target price (no gap improvement). Trading week = Sunday 17:00 to Friday 17:00 NY.
- Win = net pips > 0. Profit factor, drawdown and streaks are in trade entry order. R includes the cost.
- Random baseline: same period, hour, side, stop/target distances and exit rule; 1000 draws.

Verifier note (Base check, 2026-12-23): independent code (`code/verify/indep.py`) reproduced every trade of the
operator's first baseline exactly (768 of 768). One defect was found and fixed in `code/methods.py`: days with almost no
quotes (2023-12-25 93 min, 2024-01-01 32 min, 2025-06-27 86 min) were used as "previous day". They are now excluded
(MIN_DAY_MINUTES = 720). Effect: SWEEP TEST 167 -> 166 trades, mean R -0.050 -> -0.053; SWEEP TRAIN statistics and all
ORB statistics unchanged. The week of 2025-06-23 holds only 86 minutes and is now listed in `out/gap_audit.md` as
near-empty (the first audit missed it). This is a correction of the baseline, not a countermeasure (count stays 0).
The tables below are the corrected baseline.

### SWEEP baseline (cost 0.3 pips unless stated)

| statistic | TRAIN | TEST |
|---|---|---|
| n | 265 | 166 |
| trades/month | 11.0 | 9.2 |
| win rate % [Wilson 95] | 36.2 [30.7, 42.2] | 41.0 [33.8, 48.6] |
| break-even win rate % | 39.4 | 43.2 |
| avg win R / avg loss R | 1.54 / 1.00 | 1.33 / 1.01 |
| mean R [month boot 95] | -0.079 [-0.267, +0.123] | -0.053 [-0.247, +0.130] |
| mean pips [month boot 95] | -0.03 [-3.05, +2.83] | +0.12 [-3.14, +3.04] |
| total R | -21.0 | -8.8 |
| profit factor (pips) / (R) | 1.00 / 0.88 | 1.01 / 0.91 |
| max losing streak | 14 | 14 |
| worst trade R | -1.07 | -1.06 |
| max drawdown R | 34.8 | 22.3 |
| trades < -1.2R | 0 | 0 |
| median stop pips | 17.7 | 13.0 |
| exits stop/target/time/week | 163/83/4/15 | 96/61/5/4 |
| year 2022: n, mean R, mean pips | 128, -0.091, -0.39 | - |
| year 2023: n, mean R, mean pips | 137, -0.068, +0.32 | - |
| long: n, win %, mean R | 135, 34.1, -0.143 | 86, 41.9, -0.047 |
| short: n, win %, mean R | 130, 38.5, -0.013 | 80, 40.0, -0.059 |
| cost 0.0: mean R / mean pips / win % | -0.058 / +0.27 / 36.2 | -0.027 / +0.42 / 41.0 |
| cost 0.3: mean R / mean pips / win % | -0.079 / -0.03 / 36.2 | -0.053 / +0.12 / 41.0 |
| cost 0.8: mean R / mean pips / win % | -0.114 / -0.53 / 36.2 | -0.095 / -0.38 / 41.0 |
| random entries: mean R / percentile of actual | -0.027 / 28 | -0.066 / 55 |
| signals -> skipped | 304 -> {'target_too_close': 39} | 183 -> {'target_too_close': 17} |
| year 2024: n, mean R, mean pips | - | 122, +0.047, +2.14 |
| year 2025: n, mean R, mean pips | - | 44, -0.330, -5.49 |

### ORB baseline (cost 0.3 pips unless stated)

| statistic | TRAIN | TEST |
|---|---|---|
| n | 204 | 132 |
| trades/month | 8.5 | 7.3 |
| win rate % [Wilson 95] | 52.9 [46.1, 59.7] | 54.5 [46.0, 62.8] |
| break-even win rate % | 51.1 | 51.0 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.92 / 0.96 |
| mean R [month boot 95] | +0.034 [-0.055, +0.126] | +0.067 [-0.051, +0.174] |
| mean pips [month boot 95] | +0.75 [-1.76, +3.53] | +1.02 [-1.53, +3.40] |
| total R | +6.9 | +8.8 |
| profit factor (pips) / (R) | 1.07 / 1.08 | 1.12 / 1.15 |
| max losing streak | 5 | 6 |
| worst trade R | -1.05 | -1.05 |
| max drawdown R | 10.8 | 8.5 |
| trades < -1.2R | 0 | 0 |
| median stop pips | 21.4 | 15.9 |
| exits stop/target/time/week | 83/91/30/0 | 54/66/12/0 |
| year 2022: n, mean R, mean pips | 96, +0.033, +2.48 | - |
| year 2023: n, mean R, mean pips | 108, +0.034, -0.78 | - |
| long: n, win %, mean R | 104, 52.9, +0.020 | 71, 62.0, +0.183 |
| short: n, win %, mean R | 100, 53.0, +0.048 | 61, 45.9, -0.068 |
| cost 0.0: mean R / mean pips / win % | +0.049 / +1.05 / 52.9 | +0.088 / +1.32 / 54.5 |
| cost 0.3: mean R / mean pips / win % | +0.034 / +0.75 / 52.9 | +0.067 / +1.02 / 54.5 |
| cost 0.8: mean R / mean pips / win % | +0.008 / +0.25 / 52.5 | +0.032 / +0.52 / 53.8 |
| random entries: mean R / percentile of actual | -0.035 / 85 | -0.047 / 93 |
| signals -> skipped | 204 -> {} | 132 -> {} |
| year 2024: n, mean R, mean pips | - | 100, +0.087, +1.42 |
| year 2025: n, mean R, mean pips | - | 32, +0.005, -0.21 |

## Round 1 analysis note (analyst, TRAIN 2022-2023 only; TEST and CONFIRM not read)

Scripts: `code/analysis_r1/` (a_features, b_sweep_path, c_sweep_entry, d_orb_path, e_sweep_combo, f_rules, g_residual); outputs: `out/analysis_r1/`.
This note does not change "Countermeasures tried so far": nothing here has been re-measured on TEST yet.

How much was looked at (chance warning): 42 entry-time features per method (84 binned tables, about 330 bins; about
17 bins would exclude zero at 95% by chance alone), about 180 SWEEP rule/exit/entry variants and about 80 ORB variants.

Proposed for re-measurement (exact text in the round-1 analyst output):

| id | method | cause (TRAIN evidence) | rule change | TRAIN before -> after (n, win % vs break-even %, mean R) |
|---|---|---|---|---|
| R1-S1 | SWEEP | stop under 12 pips sits inside the noise at a watched level: 65 trades, 13.8% wins, -0.507 R, negative in 8 of 8 quarters, 86% stopped | skip if entry-to-stop distance < 12.0 pips | 265, 36.2 vs 39.4, -0.079 -> 200, 43.5 vs 41.0, +0.060 |
| R1-S2 | SWEEP | a poke of under 7 pips is not a sweep: 134 trades, 26.9% wins, -0.309 R, negative in 7 of 8 quarters; mean R rises step by step with the pierce | pierce threshold 1.2 -> 7.0 pips (first bar that pierces >= 7 and closes back) | 265, 36.2 vs 39.4, -0.079 -> 161, 47.2 vs 40.2, +0.170 (with R1-S1: 157, 47.1 vs 40.3, +0.166) |
| R1-O1 | ORB | stop at the range midpoint is inside the normal retest: 30 of 83 stopped trades (36%) reached the 1R target before 16:00 anyway; mean R rises with stop depth 0.25/0.5/0.75/1.0 = -0.018/+0.034/+0.090/+0.152 | stop = far side of the Asian range, target 1R on the new risk | 204, 52.9 vs 51.1, +0.034 -> 204, 59.3 vs 49.3, +0.152 |
| R1-O2 | ORB | first break only at 11:00 leaves under 4 hours and enters into the US data window: 11 trades, -0.468 R (weak: n = 11) | signal bars 07:00-10:59 only | on top of R1-O1: 204, +0.152 -> 193, 60.6 vs 48.7, +0.180 |

Screened on TRAIN and NOT proposed (recorded so nothing is silently dropped):

- SWEEP exits: target 0.75R/1R/1.5R/2R, target capped at 1R/1.5R/2R/3R, timeouts 2/4/8/12 h, exit at 16/18/20/21 UTC, stop to entry after +0.75R/+1R/+1.5R. All within about +/-0.06 R of each other on the filtered set; the exit is not where SWEEP loses.
- SWEEP wider stops (bar extreme +5/+8/+12 pips, at least 0.8-1.5 ATR, at least 12/15/18 pips): -0.009 to -0.064 R, still negative; skipping beats widening.
- SWEEP entry: limit at the level / 25% / 50% toward the stop / 3 or 5 pips better (60 and 240 min), entry 5/15/30 min later with or without confirmation: -0.13 to +0.03 R; the missed trades were the good ones (+0.31 to +1.1 R).
- SWEEP filters: trade with the previous day's direction (+0.131, n 80, 3.3/month, carried by 2 of 8 quarters), entry hour >= 13 (2023 negative), weekday, H4/D1 trend, ATR percentile, signal-bar body, spread: not stable across the two years or too few trades.
- SWEEP spread: median 0.2 pips in every hour; cost is 0.02 R per trade, not the cause (zero-cost mean R is still -0.058).
- ORB skip Monday: -0.294 R (n 38) with the midpoint stop, but +0.078 R with the far-side stop, so it was the same tight-stop loss; not proposed.
- ORB targets 0.5R/0.75R/1.5R/2R, exits 13:00-21:00, stop at the signal bar extreme, retest limit entries, Asian width, ATR percentile, H4 against: no stable gain beyond R1-O1, or fewer trades for the same result. The intrabar stop-entry row in d_orb_path is hindsight (days chosen by the later H1 close) and must not be used.

## Round 1 measurement (operator; `python research_pdca/code/run_r1.py`; CONFIRM not opened)

Current rules before this round: baseline (nothing kept). Baseline trade tables re-generated and identical
(`out/trades_<METHOD>_base_<PERIOD>.csv`); candidates in `out/trades_<METHOD>_<variant>_<PERIOD>.csv`.
TRAIN figures match the analyst's expected figures. Decisions are NOT taken here: pending the Check step.

Literal readings: "under 12.0 pips" = entry-to-stop distance from the fill < 12.0 (float tolerance 1e-9), skip reason
`stop_too_close`, level used up; R1-O2 alone keeps the midpoint stop.

| id | cause | change | TRAIN before -> after (n, win % vs break-even %, mean R, total R, max DD R) | TEST before -> after | decision |
|---|---|---|---|---|---|
| R1-S1 | stop under 12 pips is inside the noise at the previous-day extreme | skip if entry-to-stop < 12.0 pips | 265, 36.2 vs 39.4, -0.079, -21.0, 34.8 -> 200, 43.5 vs 41.0, +0.060, +11.9, 12.9 | 166, 41.0 vs 43.2, -0.053, -8.8, 22.3 -> 99, 52.5 vs 48.0, +0.093, +9.2, 11.3 | pending |
| R1-S2 | a 1-6 pip poke has not cleared the resting stops | pierce 1.2 -> 7.0 pips | 265, 36.2 vs 39.4, -0.079, -21.0, 34.8 -> 161, 47.2 vs 40.2, +0.170, +27.4, 11.5 | 166, 41.0 vs 43.2, -0.053, -8.8, 22.3 -> 85, 43.5 vs 48.2, -0.097, -8.3, 15.7 | pending |
| R1-S1+S2 | both | both | 265, 36.2 vs 39.4, -0.079, -21.0, 34.8 -> 157, 47.1 vs 40.3, +0.166, +26.0, 10.4 | 166, 41.0 vs 43.2, -0.053, -8.8, 22.3 -> 80, 46.2 vs 48.1, -0.039, -3.1, 14.7 | pending |
| R1-O1 | stop at the Asian midpoint is inside the normal retest | stop = far side of range, 1R target | 204, 52.9 vs 51.1, +0.034, +6.9, 10.8 -> 204, 59.3 vs 49.3, +0.152, +31.0, 7.9 | 132, 54.5 vs 51.0, +0.067, +8.8, 8.5 -> 132, 50.8 vs 49.5, +0.018, +2.4, 12.6 | pending |
| R1-O2 | first break only in the 11:00 bar: no London drive, late fill | signal bars 07:00-10:59 | 204, 52.9 vs 51.1, +0.034, +6.9, 10.8 -> 193, 54.4 vs 50.9, +0.062, +12.0, 7.9 | 132, 54.5 vs 51.0, +0.067, +8.8, 8.5 -> 121, 56.2 vs 50.9, +0.100, +12.1, 7.5 | pending |
| R1-O1+O2 | both | both | 204, 52.9 vs 51.1, +0.034, +6.9, 10.8 -> 193, 60.6 vs 48.7, +0.180, +34.8, 5.9 | 132, 54.5 vs 51.0, +0.067, +8.8, 8.5 -> 121, 51.2 vs 49.1, +0.033, +3.9, 9.6 | pending |

### SWEEP: R1-S1 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-S1 | TEST before | TEST after R1-S1 |
|---|---|---|---|---|
| n | 265 | 200 | 166 | 99 |
| trades/month | 11.0 | 8.3 | 9.2 | 5.5 |
| win rate % [Wilson 95] | 36.2 [30.7, 42.2] | 43.5 [36.8, 50.4] | 41.0 [33.8, 48.6] | 52.5 [42.8, 62.1] |
| break-even win rate % | 39.4 | 41.0 | 43.2 | 48.0 |
| avg win R / avg loss R | 1.54 / 1.00 | 1.41 / 0.98 | 1.33 / 1.01 | 1.07 / 0.98 |
| mean R [month boot 95] | -0.079 [-0.267, +0.123] | +0.060 [-0.129, +0.242] | -0.053 [-0.247, +0.130] | +0.093 [-0.161, +0.314] |
| mean pips [month boot 95] | -0.03 [-3.05, +2.83] | +1.22 [-2.32, +4.46] | +0.12 [-3.14, +3.04] | +1.60 [-3.68, +5.93] |
| total R | -21.0 | +11.9 | -8.8 | +9.2 |
| profit factor (pips) / (R) | 1.00 / 0.88 | 1.11 / 1.11 | 1.01 / 0.91 | 1.18 / 1.20 |
| max losing streak | 14 | 10 | 14 | 11 |
| worst trade R | -1.07 | -1.02 | -1.06 | -1.02 |
| max drawdown R | 34.8 | 12.9 | 22.3 | 11.3 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 17.7 | 19.8 | 13.0 | 18.1 |
| exits stop/target/time/week | 163/83/4/15 | 107/77/2/14 | 96/61/5/4 | 45/48/3/3 |
| year 2022: n, mean R, mean pips | 128, -0.091, -0.39 | 105, +0.028, +0.61 | - | - |
| year 2023: n, mean R, mean pips | 137, -0.068, +0.32 | 95, +0.095, +1.90 | - | - |
| long: n, win %, mean R | 135, 34.1, -0.143 | 103, 40.8, -0.056 | 86, 41.9, -0.047 | 53, 54.7, +0.110 |
| short: n, win %, mean R | 130, 38.5, -0.013 | 97, 46.4, +0.182 | 80, 40.0, -0.059 | 46, 50.0, +0.073 |
| cost 0.0: mean R / mean pips / win % | -0.058 / +0.27 / 36.2 | +0.075 / +1.52 / 43.5 | -0.027 / +0.42 / 41.0 | +0.110 / +1.90 / 52.5 |
| cost 0.3: mean R / mean pips / win % | -0.079 / -0.03 / 36.2 | +0.060 / +1.22 / 43.5 | -0.053 / +0.12 / 41.0 | +0.093 / +1.60 / 52.5 |
| cost 0.8: mean R / mean pips / win % | -0.114 / -0.53 / 36.2 | +0.034 / +0.72 / 43.5 | -0.095 / -0.38 / 41.0 | +0.064 / +1.10 / 52.5 |
| random entries: mean R / percentile of actual | -0.027 / 28 | -0.029 / 85 | -0.066 / 55 | -0.047 / 89 |
| signals -> skipped | 304 -> {'target_too_close': 39} | 304 -> {'stop_too_close': 65, 'target_too_close': 39} | 183 -> {'target_too_close': 17} | 183 -> {'target_too_close': 17, 'stop_too_close': 67} |
| year 2024: n, mean R, mean pips | - | - | 122, +0.047, +2.14 | 67, +0.236, +4.84 |
| year 2025: n, mean R, mean pips | - | - | 44, -0.330, -5.49 | 32, -0.206, -5.19 |

### SWEEP: R1-S2 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-S2 | TEST before | TEST after R1-S2 |
|---|---|---|---|---|
| n | 265 | 161 | 166 | 85 |
| trades/month | 11.0 | 6.7 | 9.2 | 4.7 |
| win rate % [Wilson 95] | 36.2 [30.7, 42.2] | 47.2 [39.6, 54.9] | 41.0 [33.8, 48.6] | 43.5 [33.5, 54.1] |
| break-even win rate % | 39.4 | 40.2 | 43.2 | 48.2 |
| avg win R / avg loss R | 1.54 / 1.00 | 1.45 / 0.97 | 1.33 / 1.01 | 1.07 / 1.00 |
| mean R [month boot 95] | -0.079 [-0.267, +0.123] | +0.170 [-0.051, +0.383] | -0.053 [-0.247, +0.130] | -0.097 [-0.384, +0.190] |
| mean pips [month boot 95] | -0.03 [-3.05, +2.83] | +4.16 [+0.50, +7.51] | +0.12 [-3.14, +3.04] | -1.92 [-7.96, +3.65] |
| total R | -21.0 | +27.4 | -8.8 | -8.3 |
| profit factor (pips) / (R) | 1.00 / 0.88 | 1.38 / 1.33 | 1.01 / 0.91 | 0.82 / 0.83 |
| max losing streak | 14 | 9 | 14 | 12 |
| worst trade R | -1.07 | -1.03 | -1.06 | -1.03 |
| max drawdown R | 34.8 | 11.5 | 22.3 | 15.7 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 17.7 | 20.9 | 13.0 | 18.1 |
| exits stop/target/time/week | 163/83/4/15 | 80/68/1/12 | 96/61/5/4 | 47/33/3/2 |
| year 2022: n, mean R, mean pips | 128, -0.091, -0.39 | 86, +0.169, +4.50 | - | - |
| year 2023: n, mean R, mean pips | 137, -0.068, +0.32 | 75, +0.172, +3.78 | - | - |
| long: n, win %, mean R | 135, 34.1, -0.143 | 80, 46.2, +0.065 | 86, 41.9, -0.047 | 43, 37.2, -0.216 |
| short: n, win %, mean R | 130, 38.5, -0.013 | 81, 48.1, +0.275 | 80, 40.0, -0.059 | 42, 50.0, +0.025 |
| cost 0.0: mean R / mean pips / win % | -0.058 / +0.27 / 36.2 | +0.185 / +4.46 / 47.2 | -0.027 / +0.42 / 41.0 | -0.080 / -1.62 / 43.5 |
| cost 0.3: mean R / mean pips / win % | -0.079 / -0.03 / 36.2 | +0.170 / +4.16 / 47.2 | -0.053 / +0.12 / 41.0 | -0.097 / -1.92 / 43.5 |
| cost 0.8: mean R / mean pips / win % | -0.114 / -0.53 / 36.2 | +0.146 / +3.66 / 47.2 | -0.095 / -0.38 / 41.0 | -0.125 / -2.42 / 43.5 |
| random entries: mean R / percentile of actual | -0.027 / 28 | -0.021 / 96 | -0.066 / 55 | -0.057 / 38 |
| signals -> skipped | 304 -> {'target_too_close': 39} | 193 -> {'target_too_close': 32} | 183 -> {'target_too_close': 17} | 99 -> {'target_too_close': 14} |
| year 2024: n, mean R, mean pips | - | - | 122, +0.047, +2.14 | 56, +0.068, +1.92 |
| year 2025: n, mean R, mean pips | - | - | 44, -0.330, -5.49 | 29, -0.415, -9.34 |

### SWEEP: R1-S1+S2 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-S1+S2 | TEST before | TEST after R1-S1+S2 |
|---|---|---|---|---|
| n | 265 | 157 | 166 | 80 |
| trades/month | 11.0 | 6.5 | 9.2 | 4.4 |
| win rate % [Wilson 95] | 36.2 [30.7, 42.2] | 47.1 [39.5, 54.9] | 41.0 [33.8, 48.6] | 46.2 [35.7, 57.1] |
| break-even win rate % | 39.4 | 40.3 | 43.2 | 48.1 |
| avg win R / avg loss R | 1.54 / 1.00 | 1.44 / 0.97 | 1.33 / 1.01 | 1.07 / 1.00 |
| mean R [month boot 95] | -0.079 [-0.267, +0.123] | +0.166 [-0.044, +0.367] | -0.053 [-0.247, +0.130] | -0.039 [-0.341, +0.263] |
| mean pips [month boot 95] | -0.03 [-3.05, +2.83] | +4.15 [+0.64, +7.44] | +0.12 [-3.14, +3.04] | -1.34 [-7.71, +4.62] |
| total R | -21.0 | +26.0 | -8.8 | -3.1 |
| profit factor (pips) / (R) | 1.00 / 0.88 | 1.38 / 1.32 | 1.01 / 0.91 | 0.88 / 0.93 |
| max losing streak | 14 | 8 | 14 | 11 |
| worst trade R | -1.07 | -1.02 | -1.06 | -1.02 |
| max drawdown R | 34.8 | 10.4 | 22.3 | 14.7 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 17.7 | 21.1 | 13.0 | 18.4 |
| exits stop/target/time/week | 163/83/4/15 | 78/66/1/12 | 96/61/5/4 | 42/33/3/2 |
| year 2022: n, mean R, mean pips | 128, -0.091, -0.39 | 85, +0.183, +4.67 | - | - |
| year 2023: n, mean R, mean pips | 137, -0.068, +0.32 | 72, +0.145, +3.53 | - | - |
| long: n, win %, mean R | 135, 34.1, -0.143 | 80, 46.2, +0.065 | 86, 41.9, -0.047 | 40, 40.0, -0.155 |
| short: n, win %, mean R | 130, 38.5, -0.013 | 77, 48.1, +0.271 | 80, 40.0, -0.059 | 40, 52.5, +0.077 |
| cost 0.0: mean R / mean pips / win % | -0.058 / +0.27 / 36.2 | +0.180 / +4.45 / 47.1 | -0.027 / +0.42 / 41.0 | -0.023 / -1.04 / 46.2 |
| cost 0.3: mean R / mean pips / win % | -0.079 / -0.03 / 36.2 | +0.166 / +4.15 / 47.1 | -0.053 / +0.12 / 41.0 | -0.039 / -1.34 / 46.2 |
| cost 0.8: mean R / mean pips / win % | -0.114 / -0.53 / 36.2 | +0.142 / +3.65 / 47.1 | -0.095 / -0.38 / 41.0 | -0.066 / -1.84 / 46.2 |
| random entries: mean R / percentile of actual | -0.027 / 28 | -0.032 / 97 | -0.066 / 55 | -0.055 / 56 |
| signals -> skipped | 304 -> {'target_too_close': 39} | 193 -> {'target_too_close': 32, 'stop_too_close': 4} | 183 -> {'target_too_close': 17} | 99 -> {'target_too_close': 14, 'stop_too_close': 5} |
| year 2024: n, mean R, mean pips | - | - | 122, +0.047, +2.14 | 52, +0.152, +2.92 |
| year 2025: n, mean R, mean pips | - | - | 44, -0.330, -5.49 | 28, -0.394, -9.25 |

### ORB: R1-O1 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-O1 | TEST before | TEST after R1-O1 |
|---|---|---|---|---|
| n | 204 | 204 | 132 | 132 |
| trades/month | 8.5 | 8.5 | 7.3 | 7.3 |
| win rate % [Wilson 95] | 52.9 [46.1, 59.7] | 59.3 [52.5, 65.8] | 54.5 [46.0, 62.8] | 50.8 [42.3, 59.1] |
| break-even win rate % | 51.1 | 49.3 | 51.0 | 49.5 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.77 / 0.75 | 0.92 / 0.96 | 0.76 / 0.74 |
| mean R [month boot 95] | +0.034 [-0.055, +0.126] | +0.152 [+0.046, +0.273] | +0.067 [-0.051, +0.174] | +0.018 [-0.113, +0.159] |
| mean pips [month boot 95] | +0.75 [-1.76, +3.53] | +5.51 [+1.67, +9.66] | +1.02 [-1.53, +3.40] | +1.87 [-1.04, +5.65] |
| total R | +6.9 | +31.0 | +8.8 | +2.4 |
| profit factor (pips) / (R) | 1.07 / 1.08 | 1.50 / 1.50 | 1.12 / 1.15 | 1.19 / 1.05 |
| max losing streak | 5 | 5 | 6 | 6 |
| worst trade R | -1.05 | -1.03 | -1.05 | -1.03 |
| max drawdown R | 10.8 | 7.9 | 8.5 | 12.6 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.4 | 35.2 | 15.9 | 24.6 |
| exits stop/target/time/week | 83/91/30/0 | 50/83/71/0 | 54/66/12/0 | 40/45/47/0 |
| year 2022: n, mean R, mean pips | 96, +0.033, +2.48 | 96, +0.150, +8.01 | - | - |
| year 2023: n, mean R, mean pips | 108, +0.034, -0.78 | 108, +0.154, +3.28 | - | - |
| long: n, win %, mean R | 104, 52.9, +0.020 | 104, 57.7, +0.136 | 71, 62.0, +0.183 | 71, 56.3, +0.079 |
| short: n, win %, mean R | 100, 53.0, +0.048 | 100, 61.0, +0.168 | 61, 45.9, -0.068 | 61, 44.3, -0.052 |
| cost 0.0: mean R / mean pips / win % | +0.049 / +1.05 / 52.9 | +0.161 / +5.81 / 59.3 | +0.088 / +1.32 / 54.5 | +0.031 / +2.17 / 50.8 |
| cost 0.3: mean R / mean pips / win % | +0.034 / +0.75 / 52.9 | +0.152 / +5.51 / 59.3 | +0.067 / +1.02 / 54.5 | +0.018 / +1.87 / 50.8 |
| cost 0.8: mean R / mean pips / win % | +0.008 / +0.25 / 52.5 | +0.137 / +5.01 / 58.8 | +0.032 / +0.52 / 53.8 | -0.002 / +1.37 / 50.0 |
| random entries: mean R / percentile of actual | -0.035 / 85 | -0.021 / 100 | -0.047 / 93 | -0.024 / 72 |
| signals -> skipped | 204 -> {} | 204 -> {} | 132 -> {} | 132 -> {} |
| year 2024: n, mean R, mean pips | - | - | 100, +0.087, +1.42 | 100, -0.026, +0.14 |
| year 2025: n, mean R, mean pips | - | - | 32, +0.005, -0.21 | 32, +0.159, +7.27 |

### ORB: R1-O2 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-O2 | TEST before | TEST after R1-O2 |
|---|---|---|---|---|
| n | 204 | 193 | 132 | 121 |
| trades/month | 8.5 | 8.0 | 7.3 | 6.7 |
| win rate % [Wilson 95] | 52.9 [46.1, 59.7] | 54.4 [47.4, 61.3] | 54.5 [46.0, 62.8] | 56.2 [47.3, 64.7] |
| break-even win rate % | 51.1 | 50.9 | 51.0 | 50.9 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.88 / 0.92 | 0.92 / 0.96 | 0.93 / 0.97 |
| mean R [month boot 95] | +0.034 [-0.055, +0.126] | +0.062 [-0.028, +0.159] | +0.067 [-0.051, +0.174] | +0.100 [-0.025, +0.213] |
| mean pips [month boot 95] | +0.75 [-1.76, +3.53] | +1.42 [-1.15, +4.34] | +1.02 [-1.53, +3.40] | +1.42 [-1.32, +4.01] |
| total R | +6.9 | +12.0 | +8.8 | +12.1 |
| profit factor (pips) / (R) | 1.07 / 1.08 | 1.15 / 1.15 | 1.12 / 1.15 | 1.17 / 1.24 |
| max losing streak | 5 | 5 | 6 | 5 |
| worst trade R | -1.05 | -1.05 | -1.05 | -1.05 |
| max drawdown R | 10.8 | 7.9 | 8.5 | 7.5 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.4 | 21.2 | 15.9 | 16.3 |
| exits stop/target/time/week | 83/91/30/0 | 75/88/30/0 | 54/66/12/0 | 48/63/10/0 |
| year 2022: n, mean R, mean pips | 96, +0.033, +2.48 | 91, +0.069, +3.42 | - | - |
| year 2023: n, mean R, mean pips | 108, +0.034, -0.78 | 102, +0.056, -0.37 | - | - |
| long: n, win %, mean R | 104, 52.9, +0.020 | 98, 55.1, +0.062 | 71, 62.0, +0.183 | 64, 62.5, +0.205 |
| short: n, win %, mean R | 100, 53.0, +0.048 | 95, 53.7, +0.062 | 61, 45.9, -0.068 | 57, 49.1, -0.018 |
| cost 0.0: mean R / mean pips / win % | +0.049 / +1.05 / 52.9 | +0.078 / +1.72 / 54.4 | +0.088 / +1.32 / 54.5 | +0.120 / +1.72 / 56.2 |
| cost 0.3: mean R / mean pips / win % | +0.034 / +0.75 / 52.9 | +0.062 / +1.42 / 54.4 | +0.067 / +1.02 / 54.5 | +0.100 / +1.42 / 56.2 |
| cost 0.8: mean R / mean pips / win % | +0.008 / +0.25 / 52.5 | +0.036 / +0.92 / 53.9 | +0.032 / +0.52 / 53.8 | +0.065 / +0.92 / 55.4 |
| random entries: mean R / percentile of actual | -0.035 / 85 | -0.034 / 92 | -0.047 / 93 | -0.048 / 96 |
| signals -> skipped | 204 -> {} | 193 -> {} | 132 -> {} | 121 -> {} |
| year 2024: n, mean R, mean pips | - | - | 100, +0.087, +1.42 | 92, +0.128, +1.95 |
| year 2025: n, mean R, mean pips | - | - | 32, +0.005, -0.21 | 29, +0.008, -0.28 |

### ORB: R1-O1+O2 vs current rules (baseline), cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R1-O1+O2 | TEST before | TEST after R1-O1+O2 |
|---|---|---|---|---|
| n | 204 | 193 | 132 | 121 |
| trades/month | 8.5 | 8.0 | 7.3 | 6.7 |
| win rate % [Wilson 95] | 52.9 [46.1, 59.7] | 60.6 [53.6, 67.2] | 54.5 [46.0, 62.8] | 51.2 [42.4, 60.0] |
| break-even win rate % | 51.1 | 48.7 | 51.0 | 49.1 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.77 / 0.73 | 0.92 / 0.96 | 0.78 / 0.75 |
| mean R [month boot 95] | +0.034 [-0.055, +0.126] | +0.180 [+0.072, +0.303] | +0.067 [-0.051, +0.174] | +0.033 [-0.088, +0.158] |
| mean pips [month boot 95] | +0.75 [-1.76, +3.53] | +6.52 [+2.64, +10.91] | +1.02 [-1.53, +3.40] | +2.31 [-0.54, +5.88] |
| total R | +6.9 | +34.8 | +8.8 | +3.9 |
| profit factor (pips) / (R) | 1.07 / 1.08 | 1.63 / 1.62 | 1.12 / 1.15 | 1.24 / 1.09 |
| max losing streak | 5 | 4 | 6 | 5 |
| worst trade R | -1.05 | -1.03 | -1.05 | -1.03 |
| max drawdown R | 10.8 | 5.9 | 8.5 | 9.6 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.4 | 34.1 | 15.9 | 24.9 |
| exits stop/target/time/week | 83/91/30/0 | 44/81/68/0 | 54/66/12/0 | 36/43/42/0 |
| year 2022: n, mean R, mean pips | 96, +0.033, +2.48 | 91, +0.201, +10.16 | - | - |
| year 2023: n, mean R, mean pips | 108, +0.034, -0.78 | 102, +0.161, +3.27 | - | - |
| long: n, win %, mean R | 104, 52.9, +0.020 | 98, 59.2, +0.164 | 71, 62.0, +0.183 | 64, 56.2, +0.099 |
| short: n, win %, mean R | 100, 53.0, +0.048 | 95, 62.1, +0.197 | 61, 45.9, -0.068 | 57, 45.6, -0.042 |
| cost 0.0: mean R / mean pips / win % | +0.049 / +1.05 / 52.9 | +0.190 / +6.82 / 60.6 | +0.088 / +1.32 / 54.5 | +0.045 / +2.61 / 51.2 |
| cost 0.3: mean R / mean pips / win % | +0.034 / +0.75 / 52.9 | +0.180 / +6.52 / 60.6 | +0.067 / +1.02 / 54.5 | +0.033 / +2.31 / 51.2 |
| cost 0.8: mean R / mean pips / win % | +0.008 / +0.25 / 52.5 | +0.165 / +6.02 / 60.1 | +0.032 / +0.52 / 53.8 | +0.012 / +1.81 / 50.4 |
| random entries: mean R / percentile of actual | -0.035 / 85 | -0.020 / 100 | -0.047 / 93 | -0.026 / 78 |
| signals -> skipped | 204 -> {} | 193 -> {} | 132 -> {} | 121 -> {} |
| year 2024: n, mean R, mean pips | - | - | 100, +0.087, +1.42 | 92, -0.010, +0.58 |
| year 2025: n, mean R, mean pips | - | - | 32, +0.005, -0.21 | 29, +0.167, +7.79 |

## Round 2 — Check/Act (analyst note; TRAIN only for causes; CONFIRM never opened)

Decisions on round 1 (rule: keep only if TRAIN improved AND TEST not worse on mean R and on win rate minus break-even, and a mechanism exists):

| id | TRAIN mean R (win% vs break-even) | TEST mean R (win% vs break-even) | decision |
|---|---|---|---|
| R1-S1 | -0.079 -> +0.060 (36.2 vs 39.4 -> 43.5 vs 41.0) | -0.053 -> +0.093 (41.0 vs 43.2 -> 52.5 vs 48.0) | KEEP (TEST only 5.5 trades/month) |
| R1-S2 | -0.079 -> +0.170 | -0.053 -> -0.097 (43.5 vs 48.2) | DROP (worse on TEST) |
| R1-S1+S2 | -0.079 -> +0.166 | -0.053 -> -0.039, pips +0.12 -> -1.34; worse than R1-S1 alone | DROP |
| R1-O1 | +0.034 -> +0.152 | +0.067 -> +0.018 (margin 3.5 -> 1.3 points), max DD 8.5 -> 12.6 R | DROP |
| R1-O2 | +0.034 -> +0.062 (52.9 vs 51.1 -> 54.4 vs 50.9) | +0.067 -> +0.100 (54.5 vs 51.0 -> 56.2 vs 50.9) | KEEP (weak: 11 trades removed per period) |
| R1-O1+O2 | +0.034 -> +0.180 | +0.067 -> +0.033 | DROP |

Current rules after round 1: SWEEP = baseline + R1-S1; ORB = baseline + R1-O2.

Round-2 diagnosis on the current rule sets (TRAIN: SWEEP 200 trades +0.060 R, ORB 193 trades +0.062 R). Looked at: 51 entry-time
features per method (102 tables, 342 bins, about 17 expected to look significant by chance), 17 two-feature tables, 46 exit variants,
about 75 full-rule variants, 24 entry variants, 8 first-minute tables. Scripts: code/analysis_r2/, outputs: out/analysis_r2/.

- SWEEP cause: fading a break that goes WITH the previous day's direction. Against prev-day direction: 137 trades, 36.5% wins, -0.092 R
  (2022 -0.203, 2023 +0.013), 1 of 8 quarters positive. With prev-day direction: 63 trades, 58.7% wins vs 42.4% break-even, +0.391 R
  (2022 +0.435, 2023 +0.322), 7 of 8 quarters. Permutation p = 0.016 uncorrected (not significant after correcting for 51 features);
  it is proposed because the same variable is ORB's direction filter (independent support) and the split has the same sign in the
  unfiltered baseline (with +0.131, against -0.196). The damage is in the London morning: against prev-day and signal bar 07-11 = 92
  trades, -0.187 R (2022 -0.383, 2023 +0.027).
- SWEEP not the cause: exit (26 variants, -0.034 to +0.090 R), time stops, entry delay/limit, cost (zero-cost +0.075).
  Screened, not proposed: close-back distance (threshold-unstable: <=0.6 ATR +0.277, <=0.8 +0.146, <=1.0 +0.063), D1 slope, spread
  tercile, round-number distance, pierce/ATR, target capped at 1R (55.5% wins but +0.075 R only).
- ORB cause 1: Monday. 38 trades, 39.5% wins, -0.294 R (2022 -0.108, 2023 -0.480), 1 of 8 quarters positive; Tue-Fri 155 trades,
  58.1% vs 50.0% break-even, +0.150 R. Mondays are also bad for breaks against the prev-day direction (40 trades, -0.216 R), so it is
  the day, not the filter. Permutation p = 0.009 (x5 weekdays = 0.044).
- ORB cause 2: target of 1R cuts the winners. Target 0.5/0.75/1/1.25/1.5/2/3 R = -0.015/+0.041/+0.062/+0.094/+0.132/+0.151/+0.113 R.
- ORB not the cause: exit clock 13:00-20:00 (+0.059 to +0.062), time stops, stop to entry, 15/30-minute trigger (-0.002/+0.040),
  cost. Screened, not proposed: stop <= 16 pips (+0.254 R but 2.7 trades/month), flat D1 slope (inverse-U, no mechanism), against-H4
  (n 22, mostly Mondays), first-minute adverse move.

Proposed for round 2 Do: R2-S1, R2-S2 (alternative to R2-S1), R2-O1, R2-O2. Tried-count unchanged by this note.

## Round 2 measurement (operator; `python research_pdca/code/run_r2.py`; CONFIRM not opened)

Before = current rules (SWEEP = baseline + R1-S1, ORB = baseline + R1-O2). Decisions: PENDING (Check step); nothing below is part of the rules yet.
The unchanged baseline was reproduced (same trade count and R per trade as out/trades_*_base_*.csv).

Causes and changes (analyst, TRAIN only):

- R2-S1 (SWEEP). Cause: fading a break that goes with the previous day's direction is fading continuation (TRAIN against: 137 trades, -0.092 R; with: 63, +0.391 R). Change: take a failed-break fade only if its side equals the previous-day direction (ctx.prev.pdir).
- R2-S2 (SWEEP, alternative to R2-S1). Cause: that loss sits in the London morning (TRAIN against, signal bar 07-11: 92 trades, -0.187 R). Change: with-direction trades in all signal bars; against-direction only in signal bars 12:00-15:00.
- R2-O1 (ORB). Cause: the Monday London break does not carry (TRAIN Monday: 38 trades, 39.5% wins, -0.294 R). Change: no trade when the signal bar's UTC date is a Monday.
- R2-O2 (ORB). Cause: a 1R target with the midpoint stop cuts the winners. Change: target 1.5R from the fill.

Readings chosen: the direction/hour rule is applied to the FIRST failed-break bar of a level (a rejected one uses up the level); 0 or undefined direction = no trade.
R2-S1 and R2-S2 are not stacked (the proposal says they are alternatives; a literal stack of both conditions is identical to R2-S1).

| id | TRAIN before -> after: n, mean R, win% vs break-even | TEST before -> after: n, mean R, win% vs break-even | TEST max DD R | decision |
|---|---|---|---|---|
| R2-S1 | 200 -> 63; +0.060 -> +0.391; 43.5 vs 41.0 -> 58.7 vs 42.4 | 99 -> 31; +0.093 -> +0.078; 52.5 vs 48.0 -> 58.1 vs 53.9 | 11.3 -> 5.2 | pending |
| R2-S2 | 200 -> 108; +0.060 -> +0.270; 43.5 vs 41.0 -> 52.8 vs 41.2 | 99 -> 59; +0.093 -> +0.161; 52.5 vs 48.0 -> 59.3 vs 51.0 | 11.3 -> 8.1 | pending |
| R2-O1 | 193 -> 155; +0.062 -> +0.150; 54.4 vs 50.9 -> 58.1 vs 50.0 | 121 -> 98; +0.100 -> +0.175; 56.2 vs 50.9 -> 60.2 vs 51.0 | 7.5 -> 7.2 | pending |
| R2-O2 | 193 -> 193; +0.062 -> +0.132; 54.4 vs 50.9 -> 49.2 vs 43.1 | 121 -> 121; +0.100 -> +0.055; 56.2 vs 50.9 -> 46.3 vs 43.7 | 7.5 -> 9.2 | pending |
| R2-O1+O2 | 193 -> 155; +0.062 -> +0.227; 54.4 vs 50.9 -> 51.6 vs 41.6 | 121 -> 98; +0.100 -> +0.079; 56.2 vs 50.9 -> 48.0 vs 44.2 | 7.5 -> 8.8 | pending |

### SWEEP: R2-S1 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R2-S1 | TEST before | TEST after R2-S1 |
|---|---|---|---|---|
| n | 200 | 63 | 99 | 31 |
| trades/month | 8.3 | 2.6 | 5.5 | 1.7 |
| win rate % [Wilson 95] | 43.5 [36.8, 50.4] | 58.7 [46.4, 70.0] | 52.5 [42.8, 62.1] | 58.1 [40.8, 73.6] |
| break-even win rate % | 41.0 | 42.4 | 48.0 | 53.9 |
| avg win R / avg loss R | 1.41 / 0.98 | 1.38 / 1.02 | 1.07 / 0.98 | 0.87 / 1.02 |
| mean R [month boot 95] | +0.060 [-0.129, +0.242] | +0.391 [+0.034, +0.717] | +0.093 [-0.161, +0.314] | +0.078 [-0.349, +0.471] |
| mean pips [month boot 95] | +1.22 [-2.32, +4.46] | +7.59 [+1.18, +13.45] | +1.60 [-3.68, +5.93] | +1.66 [-6.81, +9.61] |
| total R | +11.9 | +24.6 | +9.2 | +2.4 |
| profit factor (pips) / (R) | 1.11 / 1.11 | 1.98 / 1.93 | 1.18 / 1.20 | 1.20 / 1.18 |
| max losing streak | 10 | 4 | 11 | 5 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 12.9 | 4.1 | 11.3 | 5.2 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 18.3 | 18.1 | 19.6 |
| exits stop/target/time/week | 107/77/2/14 | 26/33/0/4 | 45/48/3/3 | 13/15/2/1 |
| year 2022: n, mean R, mean pips | 105, +0.028, +0.61 | 38, +0.435, +8.21 | - | - |
| year 2023: n, mean R, mean pips | 95, +0.095, +1.90 | 25, +0.322, +6.65 | - | - |
| long: n, win %, mean R | 103, 40.8, -0.056 | 35, 60.0, +0.359 | 53, 54.7, +0.110 | 14, 50.0, -0.117 |
| short: n, win %, mean R | 97, 46.4, +0.182 | 28, 57.1, +0.429 | 46, 50.0, +0.073 | 17, 64.7, +0.238 |
| cost 0.0: mean R / mean pips / win % | +0.075 / +1.52 / 43.5 | +0.407 / +7.89 / 58.7 | +0.110 / +1.90 / 52.5 | +0.094 / +1.96 / 58.1 |
| cost 0.3: mean R / mean pips / win % | +0.060 / +1.22 / 43.5 | +0.391 / +7.59 / 58.7 | +0.093 / +1.60 / 52.5 | +0.078 / +1.66 / 58.1 |
| cost 0.8: mean R / mean pips / win % | +0.034 / +0.72 / 43.5 | +0.364 / +7.09 / 58.7 | +0.064 / +1.10 / 52.5 | +0.051 / +1.16 / 58.1 |
| random entries: mean R / percentile of actual | -0.029 / 85 | -0.040 / 100 | -0.047 / 89 | -0.050 / 74 |
| signals -> skipped | 304 -> {'stop_too_close': 65, 'target_too_close': 39} | 92 -> {'stop_too_close': 17, 'target_too_close': 12} | 183 -> {'target_too_close': 17, 'stop_too_close': 67} | 52 -> {'target_too_close': 9, 'stop_too_close': 12} |
| quarters with mean R > 0 | 4/8 | 7/8 | 5/6 | 4/6 |
| year 2024: n, mean R, mean pips | - | - | 67, +0.236, +4.84 | 20, +0.322, +6.97 |
| year 2025: n, mean R, mean pips | - | - | 32, -0.206, -5.19 | 11, -0.367, -8.00 |

### SWEEP: R2-S2 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R2-S2 | TEST before | TEST after R2-S2 |
|---|---|---|---|---|
| n | 200 | 108 | 99 | 59 |
| trades/month | 8.3 | 4.5 | 5.5 | 3.3 |
| win rate % [Wilson 95] | 43.5 [36.8, 50.4] | 52.8 [43.4, 61.9] | 52.5 [42.8, 62.1] | 59.3 [46.6, 70.9] |
| break-even win rate % | 41.0 | 41.2 | 48.0 | 51.0 |
| avg win R / avg loss R | 1.41 / 0.98 | 1.37 / 0.96 | 1.07 / 0.98 | 0.94 / 0.98 |
| mean R [month boot 95] | +0.060 [-0.129, +0.242] | +0.270 [-0.036, +0.577] | +0.093 [-0.161, +0.314] | +0.161 [-0.159, +0.426] |
| mean pips [month boot 95] | +1.22 [-2.32, +4.46] | +5.33 [-0.21, +10.73] | +1.60 [-3.68, +5.93] | +2.60 [-4.30, +8.34] |
| total R | +11.9 | +29.2 | +9.2 | +9.5 |
| profit factor (pips) / (R) | 1.11 / 1.11 | 1.58 / 1.60 | 1.18 / 1.20 | 1.31 / 1.40 |
| max losing streak | 10 | 5 | 11 | 7 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 12.9 | 7.6 | 11.3 | 8.1 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 19.8 | 18.1 | 19.1 |
| exits stop/target/time/week | 107/77/2/14 | 47/49/1/11 | 45/48/3/3 | 23/31/3/2 |
| year 2022: n, mean R, mean pips | 105, +0.028, +0.61 | 57, +0.374, +7.79 | - | - |
| year 2023: n, mean R, mean pips | 95, +0.095, +1.90 | 51, +0.153, +2.58 | - | - |
| long: n, win %, mean R | 103, 40.8, -0.056 | 59, 52.5, +0.201 | 53, 54.7, +0.110 | 30, 53.3, +0.002 |
| short: n, win %, mean R | 97, 46.4, +0.182 | 49, 53.1, +0.353 | 46, 50.0, +0.073 | 29, 65.5, +0.325 |
| cost 0.0: mean R / mean pips / win % | +0.075 / +1.52 / 43.5 | +0.285 / +5.63 / 52.8 | +0.110 / +1.90 / 52.5 | +0.177 / +2.90 / 59.3 |
| cost 0.3: mean R / mean pips / win % | +0.060 / +1.22 / 43.5 | +0.270 / +5.33 / 52.8 | +0.093 / +1.60 / 52.5 | +0.161 / +2.60 / 59.3 |
| cost 0.8: mean R / mean pips / win % | +0.034 / +0.72 / 43.5 | +0.244 / +4.83 / 52.8 | +0.064 / +1.10 / 52.5 | +0.134 / +2.10 / 59.3 |
| random entries: mean R / percentile of actual | -0.029 / 85 | -0.033 / 100 | -0.047 / 89 | -0.048 / 93 |
| signals -> skipped | 304 -> {'stop_too_close': 65, 'target_too_close': 39} | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 183 -> {'target_too_close': 17, 'stop_too_close': 67} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} |
| quarters with mean R > 0 | 4/8 | 6/8 | 5/6 | 5/6 |
| year 2024: n, mean R, mean pips | - | - | 67, +0.236, +4.84 | 41, +0.357, +7.10 |
| year 2025: n, mean R, mean pips | - | - | 32, -0.206, -5.19 | 18, -0.287, -7.65 |

### SWEEP: round 2 side by side

| statistic | TRAIN current | TRAIN R2-S1 | TRAIN R2-S2 | TEST current | TEST R2-S1 | TEST R2-S2 |
|---|---|---|---|---|---|---|
| n | 200 | 63 | 108 | 99 | 31 | 59 |
| trades/month | 8.3 | 2.6 | 4.5 | 5.5 | 1.7 | 3.3 |
| win rate % [Wilson 95] | 43.5 [36.8, 50.4] | 58.7 [46.4, 70.0] | 52.8 [43.4, 61.9] | 52.5 [42.8, 62.1] | 58.1 [40.8, 73.6] | 59.3 [46.6, 70.9] |
| break-even win rate % | 41.0 | 42.4 | 41.2 | 48.0 | 53.9 | 51.0 |
| avg win R / avg loss R | 1.41 / 0.98 | 1.38 / 1.02 | 1.37 / 0.96 | 1.07 / 0.98 | 0.87 / 1.02 | 0.94 / 0.98 |
| mean R [month boot 95] | +0.060 [-0.129, +0.242] | +0.391 [+0.034, +0.717] | +0.270 [-0.036, +0.577] | +0.093 [-0.161, +0.314] | +0.078 [-0.349, +0.471] | +0.161 [-0.159, +0.426] |
| mean pips [month boot 95] | +1.22 [-2.32, +4.46] | +7.59 [+1.18, +13.45] | +5.33 [-0.21, +10.73] | +1.60 [-3.68, +5.93] | +1.66 [-6.81, +9.61] | +2.60 [-4.30, +8.34] |
| total R | +11.9 | +24.6 | +29.2 | +9.2 | +2.4 | +9.5 |
| profit factor (pips) / (R) | 1.11 / 1.11 | 1.98 / 1.93 | 1.58 / 1.60 | 1.18 / 1.20 | 1.20 / 1.18 | 1.31 / 1.40 |
| max losing streak | 10 | 4 | 5 | 11 | 5 | 7 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 12.9 | 4.1 | 7.6 | 11.3 | 5.2 | 8.1 |
| trades < -1.2R | 0 | 0 | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 18.3 | 19.8 | 18.1 | 19.6 | 19.1 |
| exits stop/target/time/week | 107/77/2/14 | 26/33/0/4 | 47/49/1/11 | 45/48/3/3 | 13/15/2/1 | 23/31/3/2 |
| year 2022: n, mean R, mean pips | 105, +0.028, +0.61 | 38, +0.435, +8.21 | 57, +0.374, +7.79 | - | - | - |
| year 2023: n, mean R, mean pips | 95, +0.095, +1.90 | 25, +0.322, +6.65 | 51, +0.153, +2.58 | - | - | - |
| long: n, win %, mean R | 103, 40.8, -0.056 | 35, 60.0, +0.359 | 59, 52.5, +0.201 | 53, 54.7, +0.110 | 14, 50.0, -0.117 | 30, 53.3, +0.002 |
| short: n, win %, mean R | 97, 46.4, +0.182 | 28, 57.1, +0.429 | 49, 53.1, +0.353 | 46, 50.0, +0.073 | 17, 64.7, +0.238 | 29, 65.5, +0.325 |
| cost 0.0: mean R / mean pips / win % | +0.075 / +1.52 / 43.5 | +0.407 / +7.89 / 58.7 | +0.285 / +5.63 / 52.8 | +0.110 / +1.90 / 52.5 | +0.094 / +1.96 / 58.1 | +0.177 / +2.90 / 59.3 |
| cost 0.3: mean R / mean pips / win % | +0.060 / +1.22 / 43.5 | +0.391 / +7.59 / 58.7 | +0.270 / +5.33 / 52.8 | +0.093 / +1.60 / 52.5 | +0.078 / +1.66 / 58.1 | +0.161 / +2.60 / 59.3 |
| cost 0.8: mean R / mean pips / win % | +0.034 / +0.72 / 43.5 | +0.364 / +7.09 / 58.7 | +0.244 / +4.83 / 52.8 | +0.064 / +1.10 / 52.5 | +0.051 / +1.16 / 58.1 | +0.134 / +2.10 / 59.3 |
| random entries: mean R / percentile of actual | -0.029 / 85 | -0.040 / 100 | -0.033 / 100 | -0.047 / 89 | -0.050 / 74 | -0.048 / 93 |
| signals -> skipped | 304 -> {'stop_too_close': 65, 'target_too_close': 39} | 92 -> {'stop_too_close': 17, 'target_too_close': 12} | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 183 -> {'target_too_close': 17, 'stop_too_close': 67} | 52 -> {'target_too_close': 9, 'stop_too_close': 12} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} |
| quarters with mean R > 0 | 4/8 | 7/8 | 6/8 | 5/6 | 4/6 | 5/6 |
| year 2024: n, mean R, mean pips | - | - | - | 67, +0.236, +4.84 | 20, +0.322, +6.97 | 41, +0.357, +7.10 |
| year 2025: n, mean R, mean pips | - | - | - | 32, -0.206, -5.19 | 11, -0.367, -8.00 | 18, -0.287, -7.65 |

### ORB: R2-O1 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R2-O1 | TEST before | TEST after R2-O1 |
|---|---|---|---|---|
| n | 193 | 155 | 121 | 98 |
| trades/month | 8.0 | 6.5 | 6.7 | 5.4 |
| win rate % [Wilson 95] | 54.4 [47.4, 61.3] | 58.1 [50.2, 65.5] | 56.2 [47.3, 64.7] | 60.2 [50.3, 69.3] |
| break-even win rate % | 50.9 | 50.0 | 50.9 | 51.0 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.93 / 0.93 | 0.93 / 0.97 | 0.94 / 0.98 |
| mean R [month boot 95] | +0.062 [-0.028, +0.159] | +0.150 [+0.042, +0.256] | +0.100 [-0.025, +0.213] | +0.175 [+0.010, +0.329] |
| mean pips [month boot 95] | +1.42 [-1.15, +4.34] | +3.24 [+0.47, +6.10] | +1.42 [-1.32, +4.01] | +3.08 [+0.17, +5.78] |
| total R | +12.0 | +23.2 | +12.1 | +17.2 |
| profit factor (pips) / (R) | 1.15 / 1.15 | 1.35 / 1.38 | 1.17 / 1.24 | 1.40 / 1.45 |
| max losing streak | 5 | 4 | 5 | 7 |
| worst trade R | -1.05 | -1.04 | -1.05 | -1.05 |
| max drawdown R | 7.9 | 6.1 | 7.5 | 7.2 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.2 | 21.0 | 16.3 | 16.1 |
| exits stop/target/time/week | 75/88/30/0 | 57/81/17/0 | 48/63/10/0 | 36/55/7/0 |
| year 2022: n, mean R, mean pips | 91, +0.069, +3.42 | 72, +0.116, +5.22 | - | - |
| year 2023: n, mean R, mean pips | 102, +0.056, -0.37 | 83, +0.179, +1.51 | - | - |
| long: n, win %, mean R | 98, 55.1, +0.062 | 78, 59.0, +0.167 | 64, 62.5, +0.205 | 52, 65.4, +0.273 |
| short: n, win %, mean R | 95, 53.7, +0.062 | 77, 57.1, +0.131 | 57, 49.1, -0.018 | 46, 54.3, +0.065 |
| cost 0.0: mean R / mean pips / win % | +0.078 / +1.72 / 54.4 | +0.166 / +3.54 / 58.1 | +0.120 / +1.72 / 56.2 | +0.196 / +3.38 / 60.2 |
| cost 0.3: mean R / mean pips / win % | +0.062 / +1.42 / 54.4 | +0.150 / +3.24 / 58.1 | +0.100 / +1.42 / 56.2 | +0.175 / +3.08 / 60.2 |
| cost 0.8: mean R / mean pips / win % | +0.036 / +0.92 / 53.9 | +0.123 / +2.74 / 57.4 | +0.065 / +0.92 / 55.4 | +0.141 / +2.58 / 59.2 |
| random entries: mean R / percentile of actual | -0.034 / 92 | -0.032 / 99 | -0.048 / 96 | -0.053 / 99 |
| signals -> skipped | 193 -> {} | 155 -> {} | 121 -> {} | 98 -> {} |
| quarters with mean R > 0 | 6/8 | 6/8 | 4/6 | 5/6 |
| year 2024: n, mean R, mean pips | - | - | 92, +0.128, +1.95 | 73, +0.231, +3.71 |
| year 2025: n, mean R, mean pips | - | - | 29, +0.008, -0.28 | 25, +0.012, +1.26 |

### ORB: R2-O2 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R2-O2 | TEST before | TEST after R2-O2 |
|---|---|---|---|---|
| n | 193 | 193 | 121 | 121 |
| trades/month | 8.0 | 8.0 | 6.7 | 6.7 |
| win rate % [Wilson 95] | 54.4 [47.4, 61.3] | 49.2 [42.3, 56.2] | 56.2 [47.3, 64.7] | 46.3 [37.6, 55.1] |
| break-even win rate % | 50.9 | 43.1 | 50.9 | 43.7 |
| avg win R / avg loss R | 0.88 / 0.92 | 1.22 / 0.93 | 0.93 / 0.97 | 1.21 / 0.94 |
| mean R [month boot 95] | +0.062 [-0.028, +0.159] | +0.132 [+0.007, +0.268] | +0.100 [-0.025, +0.213] | +0.055 [-0.096, +0.212] |
| mean pips [month boot 95] | +1.42 [-1.15, +4.34] | +3.33 [-0.10, +7.16] | +1.42 [-1.32, +4.01] | +1.41 [-1.74, +4.70] |
| total R | +12.0 | +25.4 | +12.1 | +6.7 |
| profit factor (pips) / (R) | 1.15 / 1.15 | 1.31 / 1.28 | 1.17 / 1.24 | 1.15 / 1.11 |
| max losing streak | 5 | 5 | 5 | 5 |
| worst trade R | -1.05 | -1.05 | -1.05 | -1.06 |
| max drawdown R | 7.9 | 10.0 | 7.5 | 9.2 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.2 | 21.2 | 16.3 | 16.3 |
| exits stop/target/time/week | 75/88/30/0 | 85/72/36/0 | 48/63/10/0 | 57/41/23/0 |
| year 2022: n, mean R, mean pips | 91, +0.069, +3.42 | 91, +0.177, +6.96 | - | - |
| year 2023: n, mean R, mean pips | 102, +0.056, -0.37 | 102, +0.091, +0.08 | - | - |
| long: n, win %, mean R | 98, 55.1, +0.062 | 98, 49.0, +0.107 | 64, 62.5, +0.205 | 64, 51.6, +0.142 |
| short: n, win %, mean R | 95, 53.7, +0.062 | 95, 49.5, +0.158 | 57, 49.1, -0.018 | 57, 40.4, -0.043 |
| cost 0.0: mean R / mean pips / win % | +0.078 / +1.72 / 54.4 | +0.148 / +3.63 / 49.2 | +0.120 / +1.72 / 56.2 | +0.076 / +1.71 / 46.3 |
| cost 0.3: mean R / mean pips / win % | +0.062 / +1.42 / 54.4 | +0.132 / +3.33 / 49.2 | +0.100 / +1.42 / 56.2 | +0.055 / +1.41 / 46.3 |
| cost 0.8: mean R / mean pips / win % | +0.036 / +0.92 / 53.9 | +0.105 / +2.83 / 48.7 | +0.065 / +0.92 / 55.4 | +0.021 / +0.91 / 45.5 |
| random entries: mean R / percentile of actual | -0.034 / 92 | -0.030 / 98 | -0.048 / 96 | -0.044 / 85 |
| signals -> skipped | 193 -> {} | 193 -> {} | 121 -> {} | 121 -> {} |
| quarters with mean R > 0 | 6/8 | 7/8 | 4/6 | 5/6 |
| year 2024: n, mean R, mean pips | - | - | 92, +0.128, +1.95 | 92, +0.057, +1.11 |
| year 2025: n, mean R, mean pips | - | - | 29, +0.008, -0.28 | 29, +0.047, +2.37 |

### ORB: R2-O1+O2 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R2-O1+O2 | TEST before | TEST after R2-O1+O2 |
|---|---|---|---|---|
| n | 193 | 155 | 121 | 98 |
| trades/month | 8.0 | 6.5 | 6.7 | 5.4 |
| win rate % [Wilson 95] | 54.4 [47.4, 61.3] | 51.6 [43.8, 59.3] | 56.2 [47.3, 64.7] | 48.0 [38.3, 57.7] |
| break-even win rate % | 50.9 | 41.6 | 50.9 | 44.2 |
| avg win R / avg loss R | 0.88 / 0.92 | 1.32 / 0.94 | 0.93 / 0.97 | 1.19 / 0.94 |
| mean R [month boot 95] | +0.062 [-0.028, +0.159] | +0.227 [+0.078, +0.374] | +0.100 [-0.025, +0.213] | +0.079 [-0.123, +0.288] |
| mean pips [month boot 95] | +1.42 [-1.15, +4.34] | +5.60 [+1.57, +9.77] | +1.42 [-1.32, +4.01] | +2.36 [-1.27, +5.93] |
| total R | +12.0 | +35.1 | +12.1 | +7.8 |
| profit factor (pips) / (R) | 1.15 / 1.15 | 1.55 / 1.50 | 1.17 / 1.24 | 1.26 / 1.16 |
| max losing streak | 5 | 4 | 5 | 8 |
| worst trade R | -1.05 | -1.04 | -1.05 | -1.06 |
| max drawdown R | 7.9 | 6.2 | 7.5 | 8.8 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.2 | 21.0 | 16.3 | 16.1 |
| exits stop/target/time/week | 75/88/30/0 | 67/67/21/0 | 48/63/10/0 | 45/33/20/0 |
| year 2022: n, mean R, mean pips | 91, +0.069, +3.42 | 72, +0.241, +9.75 | - | - |
| year 2023: n, mean R, mean pips | 102, +0.056, -0.37 | 83, +0.214, +2.00 | - | - |
| long: n, win %, mean R | 98, 55.1, +0.062 | 78, 51.3, +0.230 | 64, 62.5, +0.205 | 52, 51.9, +0.148 |
| short: n, win %, mean R | 95, 53.7, +0.062 | 77, 51.9, +0.223 | 57, 49.1, -0.018 | 46, 43.5, +0.002 |
| cost 0.0: mean R / mean pips / win % | +0.078 / +1.72 / 54.4 | +0.243 / +5.90 / 51.6 | +0.120 / +1.72 / 56.2 | +0.100 / +2.66 / 48.0 |
| cost 0.3: mean R / mean pips / win % | +0.062 / +1.42 / 54.4 | +0.227 / +5.60 / 51.6 | +0.100 / +1.42 / 56.2 | +0.079 / +2.36 / 48.0 |
| cost 0.8: mean R / mean pips / win % | +0.036 / +0.92 / 53.9 | +0.200 / +5.10 / 51.0 | +0.065 / +0.92 / 55.4 | +0.045 / +1.86 / 46.9 |
| random entries: mean R / percentile of actual | -0.034 / 92 | -0.029 / 100 | -0.048 / 96 | -0.049 / 86 |
| signals -> skipped | 193 -> {} | 155 -> {} | 121 -> {} | 98 -> {} |
| quarters with mean R > 0 | 6/8 | 7/8 | 4/6 | 4/6 |
| year 2024: n, mean R, mean pips | - | - | 92, +0.128, +1.95 | 73, +0.101, +1.94 |
| year 2025: n, mean R, mean pips | - | - | 29, +0.008, -0.28 | 25, +0.018, +3.59 |

### ORB: round 2 side by side

| statistic | TRAIN current | TRAIN R2-O1 | TRAIN R2-O2 | TRAIN R2-O1+O2 | TEST current | TEST R2-O1 | TEST R2-O2 | TEST R2-O1+O2 |
|---|---|---|---|---|---|---|---|---|
| n | 193 | 155 | 193 | 155 | 121 | 98 | 121 | 98 |
| trades/month | 8.0 | 6.5 | 8.0 | 6.5 | 6.7 | 5.4 | 6.7 | 5.4 |
| win rate % [Wilson 95] | 54.4 [47.4, 61.3] | 58.1 [50.2, 65.5] | 49.2 [42.3, 56.2] | 51.6 [43.8, 59.3] | 56.2 [47.3, 64.7] | 60.2 [50.3, 69.3] | 46.3 [37.6, 55.1] | 48.0 [38.3, 57.7] |
| break-even win rate % | 50.9 | 50.0 | 43.1 | 41.6 | 50.9 | 51.0 | 43.7 | 44.2 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.93 / 0.93 | 1.22 / 0.93 | 1.32 / 0.94 | 0.93 / 0.97 | 0.94 / 0.98 | 1.21 / 0.94 | 1.19 / 0.94 |
| mean R [month boot 95] | +0.062 [-0.028, +0.159] | +0.150 [+0.042, +0.256] | +0.132 [+0.007, +0.268] | +0.227 [+0.078, +0.374] | +0.100 [-0.025, +0.213] | +0.175 [+0.010, +0.329] | +0.055 [-0.096, +0.212] | +0.079 [-0.123, +0.288] |
| mean pips [month boot 95] | +1.42 [-1.15, +4.34] | +3.24 [+0.47, +6.10] | +3.33 [-0.10, +7.16] | +5.60 [+1.57, +9.77] | +1.42 [-1.32, +4.01] | +3.08 [+0.17, +5.78] | +1.41 [-1.74, +4.70] | +2.36 [-1.27, +5.93] |
| total R | +12.0 | +23.2 | +25.4 | +35.1 | +12.1 | +17.2 | +6.7 | +7.8 |
| profit factor (pips) / (R) | 1.15 / 1.15 | 1.35 / 1.38 | 1.31 / 1.28 | 1.55 / 1.50 | 1.17 / 1.24 | 1.40 / 1.45 | 1.15 / 1.11 | 1.26 / 1.16 |
| max losing streak | 5 | 4 | 5 | 4 | 5 | 7 | 5 | 8 |
| worst trade R | -1.05 | -1.04 | -1.05 | -1.04 | -1.05 | -1.05 | -1.06 | -1.06 |
| max drawdown R | 7.9 | 6.1 | 10.0 | 6.2 | 7.5 | 7.2 | 9.2 | 8.8 |
| trades < -1.2R | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| median stop pips | 21.2 | 21.0 | 21.2 | 21.0 | 16.3 | 16.1 | 16.3 | 16.1 |
| exits stop/target/time/week | 75/88/30/0 | 57/81/17/0 | 85/72/36/0 | 67/67/21/0 | 48/63/10/0 | 36/55/7/0 | 57/41/23/0 | 45/33/20/0 |
| year 2022: n, mean R, mean pips | 91, +0.069, +3.42 | 72, +0.116, +5.22 | 91, +0.177, +6.96 | 72, +0.241, +9.75 | - | - | - | - |
| year 2023: n, mean R, mean pips | 102, +0.056, -0.37 | 83, +0.179, +1.51 | 102, +0.091, +0.08 | 83, +0.214, +2.00 | - | - | - | - |
| long: n, win %, mean R | 98, 55.1, +0.062 | 78, 59.0, +0.167 | 98, 49.0, +0.107 | 78, 51.3, +0.230 | 64, 62.5, +0.205 | 52, 65.4, +0.273 | 64, 51.6, +0.142 | 52, 51.9, +0.148 |
| short: n, win %, mean R | 95, 53.7, +0.062 | 77, 57.1, +0.131 | 95, 49.5, +0.158 | 77, 51.9, +0.223 | 57, 49.1, -0.018 | 46, 54.3, +0.065 | 57, 40.4, -0.043 | 46, 43.5, +0.002 |
| cost 0.0: mean R / mean pips / win % | +0.078 / +1.72 / 54.4 | +0.166 / +3.54 / 58.1 | +0.148 / +3.63 / 49.2 | +0.243 / +5.90 / 51.6 | +0.120 / +1.72 / 56.2 | +0.196 / +3.38 / 60.2 | +0.076 / +1.71 / 46.3 | +0.100 / +2.66 / 48.0 |
| cost 0.3: mean R / mean pips / win % | +0.062 / +1.42 / 54.4 | +0.150 / +3.24 / 58.1 | +0.132 / +3.33 / 49.2 | +0.227 / +5.60 / 51.6 | +0.100 / +1.42 / 56.2 | +0.175 / +3.08 / 60.2 | +0.055 / +1.41 / 46.3 | +0.079 / +2.36 / 48.0 |
| cost 0.8: mean R / mean pips / win % | +0.036 / +0.92 / 53.9 | +0.123 / +2.74 / 57.4 | +0.105 / +2.83 / 48.7 | +0.200 / +5.10 / 51.0 | +0.065 / +0.92 / 55.4 | +0.141 / +2.58 / 59.2 | +0.021 / +0.91 / 45.5 | +0.045 / +1.86 / 46.9 |
| random entries: mean R / percentile of actual | -0.034 / 92 | -0.032 / 99 | -0.030 / 98 | -0.029 / 100 | -0.048 / 96 | -0.053 / 99 | -0.044 / 85 | -0.049 / 86 |
| signals -> skipped | 193 -> {} | 155 -> {} | 193 -> {} | 155 -> {} | 121 -> {} | 98 -> {} | 121 -> {} | 98 -> {} |
| quarters with mean R > 0 | 6/8 | 6/8 | 7/8 | 7/8 | 4/6 | 5/6 | 5/6 | 4/6 |
| year 2024: n, mean R, mean pips | - | - | - | - | 92, +0.128, +1.95 | 73, +0.231, +3.71 | 92, +0.057, +1.11 | 73, +0.101, +1.94 |
| year 2025: n, mean R, mean pips | - | - | - | - | 29, +0.008, -0.28 | 25, +0.012, +1.26 | 29, +0.047, +2.37 | 25, +0.018, +3.59 |
