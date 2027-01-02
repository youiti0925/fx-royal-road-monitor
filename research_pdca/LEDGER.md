# PDCA ledger: SWEEP and ORB (EURUSD)

Every countermeasure ever tried (kept or dropped) is appended here with cause, TRAIN and TEST numbers
before/after, and the decision.  TRAIN 2022-2023 (causes searched only here), TEST 2024-01..2025-06
(re-measure), CONFIRM 2025-07.. (locked, not opened).

Countermeasures tried in total: 11 (R1-S1, R1-S2, R1-O1, R1-O2, R2-S1, R2-S2, R2-O1, R2-O2, R3-S1, R3-S2, R3-O1; the combined runs are not counted as new tries). Kept 5, dropped 6. See FROZEN at the end.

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

## Round 3 — Check/Act (analyst note; TRAIN only for causes; CONFIRM never opened)

Decisions on round 2 (rule: keep only if TRAIN improved AND TEST not worse on mean R and on win rate minus break-even, and a mechanism exists):

| id | TRAIN mean R (win% vs break-even) | TEST mean R (win% vs break-even) | decision |
|---|---|---|---|
| R2-S1 | +0.060 -> +0.391 (43.5 vs 41.0 -> 58.7 vs 42.4) | +0.093 -> +0.078 (52.5 vs 48.0 -> 58.1 vs 53.9; margin 4.5 -> 4.2), 1.7 trades/month | DROP (TEST slightly worse; R2-S2 is the better alternative) |
| R2-S2 | +0.060 -> +0.270 (43.5 vs 41.0 -> 52.8 vs 41.2) | +0.093 -> +0.161 (52.5 vs 48.0 -> 59.3 vs 51.0; margin 4.5 -> 8.3), max DD 11.3 -> 8.1 R | KEEP (caveats: 3.3 trades/month on TEST, interval includes zero, 2025 part of TEST -0.287 R on 18 trades) |
| R2-O1 | +0.062 -> +0.150 (54.4 vs 50.9 -> 58.1 vs 50.0) | +0.100 -> +0.175 (56.2 vs 50.9 -> 60.2 vs 51.0; margin 5.3 -> 9.2), TEST interval [+0.010, +0.329] | KEEP (TEST max losing streak 5 -> 7) |
| R2-O2 | +0.062 -> +0.132 | +0.100 -> +0.055 (margin 5.3 -> 2.6), max DD 7.5 -> 9.2 R | DROP (worse on TEST) |
| R2-O1+O2 | +0.062 -> +0.227 | +0.100 -> +0.079, worse than R2-O1 alone (+0.175) | DROP |

Current rules after round 2: SWEEP = baseline + R1-S1 + R2-S2; ORB = baseline + R1-O2 + R2-O1.

Round-3 diagnosis on the current rule sets (TRAIN: SWEEP 108 trades, 52.8% wins vs 41.2% break-even, +0.270 R; ORB 155 trades, 58.1% vs 50.0%,
+0.150 R). Looked at: 52 entry-time features per method (104 tables, 340 bins, about 17 expected to look significant by chance),
28 two-feature tables, about 58 exit variants (incl. a 12-cell profit-lock grid), 20 entry variants, 43 full-rule variants.
Scripts: code/analysis_r3/ (a3_features, b3_sweep, c3_orb, d3_candidates, e3_orb_lock), outputs: out/analysis_r3/.

- SWEEP cause 1: fading a break made AGAINST the 20-day trend. Trade in the direction of the D1 SMA20 slope: 46 trades, 39.1% wins,
  -0.022 R (2022 +0.111, 2023 -0.196), 3 of 8 quarters positive. Trade against the slope: 59 trades, 62.7% wins vs 41.2% break-even,
  +0.476 R (2022 +0.584, 2023 +0.379), 8 of 8 quarters. Same sign in the unfiltered baseline (-0.028 vs -0.173) and after R1-S1
  (+0.185 vs -0.139); smooth in the threshold (keep slope x side < -20/-10/0/+10/+20/+40 = +0.637/+0.601/+0.487/+0.418/+0.411/+0.351);
  same reading from H4 close vs SMA75 (+0.441 vs -0.049) and D1 close vs SMA20 (+0.410 vs +0.083). Permutation p = 0.063 uncorrected
  (not significant after correction for 52 features). Seen in round 2 already and set aside then.
- SWEEP cause 2 (weak): the 15:00 signal bar (fill at 16:00, the London fix). 16 trades, 37.5% wins, -0.087 R (2022 -0.094, 2023 -0.083);
  bars 07-14: 92 trades, +0.332 R. Same sign in baseline (-0.195, n 22) and after R1-S1. Signals later than 15:00 do not work either
  (with-prev-day signal bars 16-19: 10 trades, +0.022 R). Permutation p = 0.26.
- SWEEP not the cause: exit (26 variants: +0.052 to +0.247 R against +0.270 as is; every cap, lock, time stop or shorter timeout gives
  less; a 1.5x wider stop gives 61.1% wins but +0.212 R), entry timing (delays +0.141 to +0.388 on half the trades, limits miss
  trades that average +0.80 to +1.26 R), cost (median spread 0.2 pips every hour, zero-cost +0.285, cost 0.8 +0.244).
  No way found to get trades back: every failed-break bar instead of the first (179 trades, +0.161; the 71 added trades average
  -0.004 R), longer hours (added 15 trades average -0.084 R), stop >= 10 or 8 pips (+0.251 / +0.206).
  Screened, not proposed: target at least 1R away (79 trades, +0.327 but win rate 48.1%), stop/ATR <= 1.0 (26 trades +0.810; same
  information as the reward/risk ratio), signal-bar body against the trade (+0.649, n 30, 2023 +0.272), spread tercile (not monotone).
- ORB: no new entry-time loss cause passed. Signal-bar body > 0.75 of its range (48 trades, -0.005 R) is not smooth (> 0.8: +0.088,
  > 0.85: +0.112; p = 0.175); Asian range > 40 pips (18 trades, -0.141) is a pip threshold and not smooth (25-30 pips -0.040, 30-40
  +0.210); flat D1 slope (+0.368 vs +0.027) still has no mechanism; Thursday/Friday (+0.021 / +0.002) flip between years; spread
  <= 0.2 pips (+0.268 vs +0.077) cannot be a cost effect at 0.1 pip. A 5-minute follow-through check keeps 75 trades at +0.231 R
  (the 80 others +0.048 if entered late) but total R falls from 23.2 to 17.3, so not proposed.
- ORB path: 8 of 57 stopped trades had been +0.75R in profit first, 14 had been +0.5R. Locking a small profit once +0.75R is reached
  lifts the win rate from 58.1% to 63.9% without losing mean R (+0.150 -> +0.166; plateau: trigger 0.75-0.8R with lock 0.1-0.4R gives
  +0.156 to +0.190; a trigger at 0.5-0.6R costs R: +0.090 to +0.126). Target 1.5R again looks better on TRAIN (+0.227) but was
  dropped on TEST in round 2 and is not proposed again.

Proposed for round 3 Do: R3-S1 (trade only against the D1 SMA20 slope), R3-S2 (no 15:00 signal bar), R3-O1 (profit lock: after +0.75R
the stop moves to entry +0.25R). Tried-count unchanged by this note (8).

## Round 3 measurement (operator; `python research_pdca/code/run_r3.py`; CONFIRM not opened)

Countermeasures tried so far: 11 (the 8 above plus R3-S1, R3-S2, R3-O1; the stacked run R3-S1+S2 is not counted).
Before = current rules (SWEEP baseline + R1-S1 + R2-S2; ORB baseline + R1-O2 + R2-O1). Nothing tuned.
Decisions are not taken here (Check/Act step); the last column is only the literal reading of the keep rule.

| id | cause statement (short; full text in the round-3 note and task) | TRAIN mean R (win% vs break-even) | TEST mean R (win% vs break-even) | literal reading of keep rule | decision |
|---|---|---|---|---|---|
| R3-S1 | Fading a break made against the 20-day trend (trade only against the D1 SMA20 slope) | +0.270 -> +0.487 (52.8 vs 41.2 -> 62.9 vs 41.1) | +0.161 -> +0.078 (59.3 vs 51.0 -> 55.2 vs 51.2; margin 8.3 -> 4.0), 29 trades | fails: TEST worse | pending |
| R3-S2 | 15:00 signal bar is filled at the London fix, no participation left (window 07:00-14:59) | +0.270 -> +0.332 (-> 55.4 vs 41.4) | +0.161 -> +0.228 (-> 62.5 vs 50.6; margin 8.3 -> 11.9), losing streak 7 -> 8, 2025 part -0.287 -> -0.359 | passes | pending |
| R3-S1+S2 | both, stacked | +0.270 -> +0.526 (-> 64.2 vs 41.1) | +0.161 -> +0.115 (-> 56.5 vs 50.8; margin 8.3 -> 5.7), 23 trades | fails: TEST worse | pending |
| R3-O1 | 1R target is near; a trade at +0.75R that returns to the midpoint gives back the full stop (lock +0.25R) | +0.150 -> +0.166 (58.1 vs 50.0 -> 63.9 vs 54.2; margin 8.0 -> 9.7) | +0.175 -> +0.125 (60.2 vs 51.0 -> 65.3 vs 57.9; margin 9.2 -> 7.4) | fails: margin and mean R both fall | pending |

Implementation (literal reading):
- R3-S1: slope = mean(closes[-20:]) - mean(closes[-23:-3]) over valid daily bid closes strictly before the trading day; short needs slope > 0,
  long slope < 0, 0 = no trade, under 23 closes = taken (3 TRAIN trades of the current set, 0 TEST). Checked: equals the current trades cut on
  the feature column d1_sma20_slope, TRAIN and TEST.
- R3-S2: signal bars 07:00..14:00 for both levels.
- R3-O1: trigger on the bid high (long) / ask low (short) of any 1-minute bar from the entry bar on, only if that bar hits neither the original
  stop nor the target; moved stop live from the next bar; exit reason "lock". The random-entry control applies the same lock. Checked against a
  separate minute-by-minute loop: 0 mismatches (155 TRAIN, 98 TEST).
- Code changes: methods.py (options), sim.py (optional lock), run_base.py (random control passes the lock), features.py (post_ columns treat
  "lock" like "stop"). Baseline and round-2 current-rules results reproduced exactly (asserted in run_r3.py).
- trades_<METHOD>_<PERIOD>.csv now hold the current rules (after round 2); candidates are trades_<METHOD>_R3-*_<PERIOD>.csv.
- In the R3-O1 tables the older row "exits stop/target/time/week" omits lock exits; use "exits target/stop/lock/time/week".

### SWEEP: R3-S1 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R3-S1 | TEST before | TEST after R3-S1 |
|---|---|---|---|---|
| n | 108 | 62 | 59 | 29 |
| trades/month | 4.5 | 2.6 | 3.3 | 1.6 |
| win rate % [Wilson 95] | 52.8 [43.4, 61.9] | 62.9 [50.5, 73.8] | 59.3 [46.6, 70.9] | 55.2 [37.5, 71.6] |
| break-even win rate % | 41.2 | 41.1 | 51.0 | 51.2 |
| avg win R / avg loss R | 1.37 / 0.96 | 1.31 / 0.92 | 0.94 / 0.98 | 0.97 / 1.02 |
| mean R [month boot 95] | +0.270 [-0.036, +0.577] | +0.487 [+0.177, +0.796] | +0.161 [-0.159, +0.426] | +0.078 [-0.413, +0.528] |
| mean pips [month boot 95] | +5.33 [-0.21, +10.73] | +9.42 [+4.24, +14.27] | +2.60 [-4.30, +8.34] | +1.87 [-7.68, +10.87] |
| total R | +29.2 | +30.2 | +9.5 | +2.3 |
| profit factor (pips) / (R) | 1.58 / 1.60 | 2.32 / 2.43 | 1.31 / 1.40 | 1.21 / 1.17 |
| max losing streak | 5 | 3 | 7 | 6 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 7.6 | 3.0 | 8.1 | 6.1 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 20.1 | 19.1 | 18.7 |
| exits stop/target/time/week | 47/49/1/11 | 20/33/1/8 | 23/31/3/2 | 13/15/0/1 |
| year 2022: n, mean R, mean pips | 57, +0.374, +7.79 | 31, +0.595, +12.39 | - | - |
| year 2023: n, mean R, mean pips | 51, +0.153, +2.58 | 31, +0.379, +6.45 | - | - |
| long: n, win %, mean R | 59, 52.5, +0.201 | 39, 59.0, +0.363 | 30, 53.3, +0.002 | 13, 53.8, +0.038 |
| short: n, win %, mean R | 49, 53.1, +0.353 | 23, 69.6, +0.697 | 29, 65.5, +0.325 | 16, 56.2, +0.111 |
| cost 0.0: mean R / mean pips / win % | +0.285 / +5.63 / 52.8 | +0.502 / +9.72 / 62.9 | +0.177 / +2.90 / 59.3 | +0.094 / +2.17 / 55.2 |
| cost 0.3: mean R / mean pips / win % | +0.270 / +5.33 / 52.8 | +0.487 / +9.42 / 62.9 | +0.161 / +2.60 / 59.3 | +0.078 / +1.87 / 55.2 |
| cost 0.8: mean R / mean pips / win % | +0.244 / +4.83 / 52.8 | +0.462 / +8.92 / 62.9 | +0.134 / +2.10 / 59.3 | +0.052 / +1.37 / 55.2 |
| random entries: mean R / percentile of actual | -0.033 / 100 | -0.037 / 100 | -0.048 / 93 | -0.053 / 77 |
| signals -> skipped | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 93 -> {'stop_too_close': 17, 'target_too_close': 14} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} | 48 -> {'target_too_close': 6, 'stop_too_close': 13} |
| quarters with mean R > 0 | 6/8 | 8/8 | 5/6 | 4/6 |
| exits target/stop/lock/time/week | 49/47/0/1/11 | 33/20/0/1/8 | 31/23/0/3/2 | 15/13/0/0/1 |
| year 2024: n, mean R, mean pips | - | - | 41, +0.357, +7.10 | 17, +0.327, +7.40 |
| year 2025: n, mean R, mean pips | - | - | 18, -0.287, -7.65 | 12, -0.274, -5.96 |

### SWEEP: R3-S2 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R3-S2 | TEST before | TEST after R3-S2 |
|---|---|---|---|---|
| n | 108 | 92 | 59 | 48 |
| trades/month | 4.5 | 3.8 | 3.3 | 2.7 |
| win rate % [Wilson 95] | 52.8 [43.4, 61.9] | 55.4 [45.3, 65.2] | 59.3 [46.6, 70.9] | 62.5 [48.4, 74.8] |
| break-even win rate % | 41.2 | 41.4 | 51.0 | 50.6 |
| avg win R / avg loss R | 1.37 / 0.96 | 1.39 / 0.98 | 0.94 / 0.98 | 0.95 / 0.97 |
| mean R [month boot 95] | +0.270 [-0.036, +0.577] | +0.332 [+0.004, +0.665] | +0.161 [-0.159, +0.426] | +0.228 [-0.153, +0.550] |
| mean pips [month boot 95] | +5.33 [-0.21, +10.73] | +6.78 [+0.60, +12.73] | +2.60 [-4.30, +8.34] | +4.13 [-4.56, +11.21] |
| total R | +29.2 | +30.5 | +9.5 | +10.9 |
| profit factor (pips) / (R) | 1.58 / 1.60 | 1.78 / 1.76 | 1.31 / 1.40 | 1.57 / 1.63 |
| max losing streak | 5 | 5 | 7 | 8 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 7.6 | 5.6 | 8.1 | 8.2 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 19.3 | 19.1 | 18.6 |
| exits stop/target/time/week | 47/49/1/11 | 39/43/1/9 | 23/31/3/2 | 17/26/3/2 |
| year 2022: n, mean R, mean pips | 57, +0.374, +7.79 | 51, +0.430, +9.35 | - | - |
| year 2023: n, mean R, mean pips | 51, +0.153, +2.58 | 41, +0.211, +3.59 | - | - |
| long: n, win %, mean R | 59, 52.5, +0.201 | 52, 53.8, +0.236 | 30, 53.3, +0.002 | 24, 58.3, +0.106 |
| short: n, win %, mean R | 49, 53.1, +0.353 | 40, 57.5, +0.457 | 29, 65.5, +0.325 | 24, 66.7, +0.350 |
| cost 0.0: mean R / mean pips / win % | +0.285 / +5.63 / 52.8 | +0.347 / +7.08 / 55.4 | +0.177 / +2.90 / 59.3 | +0.244 / +4.43 / 62.5 |
| cost 0.3: mean R / mean pips / win % | +0.270 / +5.33 / 52.8 | +0.332 / +6.78 / 55.4 | +0.161 / +2.60 / 59.3 | +0.228 / +4.13 / 62.5 |
| cost 0.8: mean R / mean pips / win % | +0.244 / +4.83 / 52.8 | +0.306 / +6.28 / 55.4 | +0.134 / +2.10 / 59.3 | +0.200 / +3.63 / 62.5 |
| random entries: mean R / percentile of actual | -0.033 / 100 | -0.028 / 100 | -0.048 / 93 | -0.043 / 96 |
| signals -> skipped | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 136 -> {'stop_too_close': 22, 'target_too_close': 22} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} | 84 -> {'target_too_close': 14, 'stop_too_close': 22} |
| quarters with mean R > 0 | 6/8 | 6/8 | 5/6 | 5/6 |
| exits target/stop/lock/time/week | 49/47/0/1/11 | 43/39/0/1/9 | 31/23/0/3/2 | 26/17/0/3/2 |
| year 2024: n, mean R, mean pips | - | - | 41, +0.357, +7.10 | 34, +0.469, +10.22 |
| year 2025: n, mean R, mean pips | - | - | 18, -0.287, -7.65 | 14, -0.359, -10.66 |

### SWEEP: R3-S1+S2 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R3-S1+S2 | TEST before | TEST after R3-S1+S2 |
|---|---|---|---|---|
| n | 108 | 53 | 59 | 23 |
| trades/month | 4.5 | 2.2 | 3.3 | 1.3 |
| win rate % [Wilson 95] | 52.8 [43.4, 61.9] | 64.2 [50.7, 75.7] | 59.3 [46.6, 70.9] | 56.5 [36.8, 74.4] |
| break-even win rate % | 41.2 | 41.1 | 51.0 | 50.8 |
| avg win R / avg loss R | 1.37 / 0.96 | 1.35 / 0.94 | 0.94 / 0.98 | 0.99 / 1.02 |
| mean R [month boot 95] | +0.270 [-0.036, +0.577] | +0.526 [+0.203, +0.877] | +0.161 [-0.159, +0.426] | +0.115 [-0.449, +0.599] |
| mean pips [month boot 95] | +5.33 [-0.21, +10.73] | +10.62 [+5.17, +16.21] | +2.60 [-4.30, +8.34] | +2.45 [-8.86, +11.96] |
| total R | +29.2 | +27.9 | +9.5 | +2.6 |
| profit factor (pips) / (R) | 1.58 / 1.60 | 2.56 / 2.56 | 1.31 / 1.40 | 1.29 / 1.26 |
| max losing streak | 5 | 3 | 7 | 5 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 7.6 | 3.1 | 8.1 | 5.1 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 19.8 | 19.1 | 18.5 |
| exits stop/target/time/week | 47/49/1/11 | 17/28/1/7 | 23/31/3/2 | 10/12/0/1 |
| year 2022: n, mean R, mean pips | 57, +0.374, +7.79 | 28, +0.693, +14.99 | - | - |
| year 2023: n, mean R, mean pips | 51, +0.153, +2.58 | 25, +0.339, +5.73 | - | - |
| long: n, win %, mean R | 59, 52.5, +0.201 | 34, 58.8, +0.369 | 30, 53.3, +0.002 | 8, 62.5, +0.246 |
| short: n, win %, mean R | 49, 53.1, +0.353 | 19, 73.7, +0.808 | 29, 65.5, +0.325 | 15, 53.3, +0.045 |
| cost 0.0: mean R / mean pips / win % | +0.285 / +5.63 / 52.8 | +0.542 / +10.92 / 64.2 | +0.177 / +2.90 / 59.3 | +0.131 / +2.75 / 56.5 |
| cost 0.3: mean R / mean pips / win % | +0.270 / +5.33 / 52.8 | +0.526 / +10.62 / 64.2 | +0.161 / +2.60 / 59.3 | +0.115 / +2.45 / 56.5 |
| cost 0.8: mean R / mean pips / win % | +0.244 / +4.83 / 52.8 | +0.501 / +10.12 / 64.2 | +0.134 / +2.10 / 59.3 | +0.087 / +1.95 / 56.5 |
| random entries: mean R / percentile of actual | -0.033 / 100 | -0.034 / 100 | -0.048 / 93 | -0.047 / 78 |
| signals -> skipped | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 79 -> {'stop_too_close': 15, 'target_too_close': 11} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} | 41 -> {'target_too_close': 6, 'stop_too_close': 12} |
| quarters with mean R > 0 | 6/8 | 7/8 | 5/6 | 4/6 |
| exits target/stop/lock/time/week | 49/47/0/1/11 | 28/17/0/1/7 | 31/23/0/3/2 | 12/10/0/0/1 |
| year 2024: n, mean R, mean pips | - | - | 41, +0.357, +7.10 | 15, +0.386, +9.29 |
| year 2025: n, mean R, mean pips | - | - | 18, -0.287, -7.65 | 8, -0.394, -10.37 |

### SWEEP: round 3 side by side

| statistic | TRAIN current | TRAIN R3-S1 | TRAIN R3-S2 | TRAIN R3-S1+S2 | TEST current | TEST R3-S1 | TEST R3-S2 | TEST R3-S1+S2 |
|---|---|---|---|---|---|---|---|---|
| n | 108 | 62 | 92 | 53 | 59 | 29 | 48 | 23 |
| trades/month | 4.5 | 2.6 | 3.8 | 2.2 | 3.3 | 1.6 | 2.7 | 1.3 |
| win rate % [Wilson 95] | 52.8 [43.4, 61.9] | 62.9 [50.5, 73.8] | 55.4 [45.3, 65.2] | 64.2 [50.7, 75.7] | 59.3 [46.6, 70.9] | 55.2 [37.5, 71.6] | 62.5 [48.4, 74.8] | 56.5 [36.8, 74.4] |
| break-even win rate % | 41.2 | 41.1 | 41.4 | 41.1 | 51.0 | 51.2 | 50.6 | 50.8 |
| avg win R / avg loss R | 1.37 / 0.96 | 1.31 / 0.92 | 1.39 / 0.98 | 1.35 / 0.94 | 0.94 / 0.98 | 0.97 / 1.02 | 0.95 / 0.97 | 0.99 / 1.02 |
| mean R [month boot 95] | +0.270 [-0.036, +0.577] | +0.487 [+0.177, +0.796] | +0.332 [+0.004, +0.665] | +0.526 [+0.203, +0.877] | +0.161 [-0.159, +0.426] | +0.078 [-0.413, +0.528] | +0.228 [-0.153, +0.550] | +0.115 [-0.449, +0.599] |
| mean pips [month boot 95] | +5.33 [-0.21, +10.73] | +9.42 [+4.24, +14.27] | +6.78 [+0.60, +12.73] | +10.62 [+5.17, +16.21] | +2.60 [-4.30, +8.34] | +1.87 [-7.68, +10.87] | +4.13 [-4.56, +11.21] | +2.45 [-8.86, +11.96] |
| total R | +29.2 | +30.2 | +30.5 | +27.9 | +9.5 | +2.3 | +10.9 | +2.6 |
| profit factor (pips) / (R) | 1.58 / 1.60 | 2.32 / 2.43 | 1.78 / 1.76 | 2.56 / 2.56 | 1.31 / 1.40 | 1.21 / 1.17 | 1.57 / 1.63 | 1.29 / 1.26 |
| max losing streak | 5 | 3 | 5 | 3 | 7 | 6 | 8 | 5 |
| worst trade R | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 | -1.02 |
| max drawdown R | 7.6 | 3.0 | 5.6 | 3.1 | 8.1 | 6.1 | 8.2 | 5.1 |
| trades < -1.2R | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| median stop pips | 19.8 | 20.1 | 19.3 | 19.8 | 19.1 | 18.7 | 18.6 | 18.5 |
| exits stop/target/time/week | 47/49/1/11 | 20/33/1/8 | 39/43/1/9 | 17/28/1/7 | 23/31/3/2 | 13/15/0/1 | 17/26/3/2 | 10/12/0/1 |
| year 2022: n, mean R, mean pips | 57, +0.374, +7.79 | 31, +0.595, +12.39 | 51, +0.430, +9.35 | 28, +0.693, +14.99 | - | - | - | - |
| year 2023: n, mean R, mean pips | 51, +0.153, +2.58 | 31, +0.379, +6.45 | 41, +0.211, +3.59 | 25, +0.339, +5.73 | - | - | - | - |
| long: n, win %, mean R | 59, 52.5, +0.201 | 39, 59.0, +0.363 | 52, 53.8, +0.236 | 34, 58.8, +0.369 | 30, 53.3, +0.002 | 13, 53.8, +0.038 | 24, 58.3, +0.106 | 8, 62.5, +0.246 |
| short: n, win %, mean R | 49, 53.1, +0.353 | 23, 69.6, +0.697 | 40, 57.5, +0.457 | 19, 73.7, +0.808 | 29, 65.5, +0.325 | 16, 56.2, +0.111 | 24, 66.7, +0.350 | 15, 53.3, +0.045 |
| cost 0.0: mean R / mean pips / win % | +0.285 / +5.63 / 52.8 | +0.502 / +9.72 / 62.9 | +0.347 / +7.08 / 55.4 | +0.542 / +10.92 / 64.2 | +0.177 / +2.90 / 59.3 | +0.094 / +2.17 / 55.2 | +0.244 / +4.43 / 62.5 | +0.131 / +2.75 / 56.5 |
| cost 0.3: mean R / mean pips / win % | +0.270 / +5.33 / 52.8 | +0.487 / +9.42 / 62.9 | +0.332 / +6.78 / 55.4 | +0.526 / +10.62 / 64.2 | +0.161 / +2.60 / 59.3 | +0.078 / +1.87 / 55.2 | +0.228 / +4.13 / 62.5 | +0.115 / +2.45 / 56.5 |
| cost 0.8: mean R / mean pips / win % | +0.244 / +4.83 / 52.8 | +0.462 / +8.92 / 62.9 | +0.306 / +6.28 / 55.4 | +0.501 / +10.12 / 64.2 | +0.134 / +2.10 / 59.3 | +0.052 / +1.37 / 55.2 | +0.200 / +3.63 / 62.5 | +0.087 / +1.95 / 56.5 |
| random entries: mean R / percentile of actual | -0.033 / 100 | -0.037 / 100 | -0.028 / 100 | -0.034 / 100 | -0.048 / 93 | -0.053 / 77 | -0.043 / 96 | -0.047 / 78 |
| signals -> skipped | 163 -> {'stop_too_close': 28, 'target_too_close': 27} | 93 -> {'stop_too_close': 17, 'target_too_close': 14} | 136 -> {'stop_too_close': 22, 'target_too_close': 22} | 79 -> {'stop_too_close': 15, 'target_too_close': 11} | 97 -> {'target_too_close': 15, 'stop_too_close': 23} | 48 -> {'target_too_close': 6, 'stop_too_close': 13} | 84 -> {'target_too_close': 14, 'stop_too_close': 22} | 41 -> {'target_too_close': 6, 'stop_too_close': 12} |
| quarters with mean R > 0 | 6/8 | 8/8 | 6/8 | 7/8 | 5/6 | 4/6 | 5/6 | 4/6 |
| exits target/stop/lock/time/week | 49/47/0/1/11 | 33/20/0/1/8 | 43/39/0/1/9 | 28/17/0/1/7 | 31/23/0/3/2 | 15/13/0/0/1 | 26/17/0/3/2 | 12/10/0/0/1 |
| year 2024: n, mean R, mean pips | - | - | - | - | 41, +0.357, +7.10 | 17, +0.327, +7.40 | 34, +0.469, +10.22 | 15, +0.386, +9.29 |
| year 2025: n, mean R, mean pips | - | - | - | - | 18, -0.287, -7.65 | 12, -0.274, -5.96 | 14, -0.359, -10.66 | 8, -0.394, -10.37 |

### ORB: R3-O1 vs current rules, cost 0.3 pips unless stated

| statistic | TRAIN before | TRAIN after R3-O1 | TEST before | TEST after R3-O1 |
|---|---|---|---|---|
| n | 155 | 155 | 98 | 98 |
| trades/month | 6.5 | 6.5 | 5.4 | 5.4 |
| win rate % [Wilson 95] | 58.1 [50.2, 65.5] | 63.9 [56.1, 71.0] | 60.2 [50.3, 69.3] | 65.3 [55.5, 74.0] |
| break-even win rate % | 50.0 | 54.2 | 51.0 | 57.9 |
| avg win R / avg loss R | 0.93 / 0.93 | 0.79 / 0.93 | 0.94 / 0.98 | 0.71 / 0.97 |
| mean R [month boot 95] | +0.150 [+0.042, +0.256] | +0.166 [+0.038, +0.291] | +0.175 [+0.010, +0.329] | +0.125 [-0.016, +0.264] |
| mean pips [month boot 95] | +3.24 [+0.47, +6.10] | +3.82 [+0.69, +7.16] | +3.08 [+0.17, +5.78] | +2.06 [-0.57, +4.51] |
| total R | +23.2 | +25.7 | +17.2 | +12.2 |
| profit factor (pips) / (R) | 1.35 / 1.38 | 1.48 / 1.49 | 1.40 / 1.45 | 1.30 / 1.37 |
| max losing streak | 4 | 4 | 7 | 5 |
| worst trade R | -1.04 | -1.04 | -1.05 | -1.05 |
| max drawdown R | 6.1 | 6.1 | 7.2 | 5.9 |
| trades < -1.2R | 0 | 0 | 0 | 0 |
| median stop pips | 21.0 | 21.0 | 16.1 | 16.1 |
| exits stop/target/time/week | 57/81/17/0 | 49/70/15/0 | 36/55/7/0 | 31/40/6/0 |
| year 2022: n, mean R, mean pips | 72, +0.116, +5.22 | 72, +0.182, +6.80 | - | - |
| year 2023: n, mean R, mean pips | 83, +0.179, +1.51 | 83, +0.152, +1.24 | - | - |
| long: n, win %, mean R | 78, 59.0, +0.167 | 78, 66.7, +0.171 | 52, 65.4, +0.273 | 52, 69.2, +0.178 |
| short: n, win %, mean R | 77, 57.1, +0.131 | 77, 61.0, +0.161 | 46, 54.3, +0.065 | 46, 60.9, +0.065 |
| cost 0.0: mean R / mean pips / win % | +0.166 / +3.54 / 58.1 | +0.182 / +4.12 / 63.9 | +0.196 / +3.38 / 60.2 | +0.145 / +2.36 / 65.3 |
| cost 0.3: mean R / mean pips / win % | +0.150 / +3.24 / 58.1 | +0.166 / +3.82 / 63.9 | +0.175 / +3.08 / 60.2 | +0.125 / +2.06 / 65.3 |
| cost 0.8: mean R / mean pips / win % | +0.123 / +2.74 / 57.4 | +0.139 / +3.32 / 63.9 | +0.141 / +2.58 / 59.2 | +0.091 / +1.56 / 65.3 |
| random entries: mean R / percentile of actual | -0.032 / 99 | -0.032 / 100 | -0.053 / 99 | -0.049 / 97 |
| signals -> skipped | 155 -> {} | 155 -> {} | 98 -> {} | 98 -> {} |
| quarters with mean R > 0 | 6/8 | 6/8 | 5/6 | 6/6 |
| exits target/stop/lock/time/week | 81/57/0/17/0 | 70/49/21/15/0 | 55/36/0/7/0 | 40/31/21/6/0 |
| year 2024: n, mean R, mean pips | - | - | 73, +0.231, +3.71 | 73, +0.150, +2.63 |
| year 2025: n, mean R, mean pips | - | - | 25, +0.012, +1.26 | 25, +0.052, +0.41 |

## Round 3 — Check/Act (judge; decisions from the round-3 tables only; CONFIRM never opened)

Rule (same as rounds 1-2): keep only if TRAIN improved AND TEST is not worse on mean R and on win rate minus break-even, and a mechanism exists. Cost 0.3 pips.

| id | TRAIN mean R (win% vs break-even) | TEST mean R (win% vs break-even), n | decision |
|---|---|---|---|
| R3-S1 (trade only against the 20-day slope) | +0.270 (52.8 vs 41.2) -> +0.487 (62.9 vs 41.1) | +0.161 (59.3 vs 51.0), n 59 -> +0.078 (55.2 vs 51.2), n 29 | DROPPED: TEST mean R and margin both fall. Second large TRAIN-only gain that did not carry (like R2-S1). |
| R3-S2 (no signal from the 15:00 bar) | +0.270 (52.8 vs 41.2) -> +0.332 (55.4 vs 41.4) | +0.161 (59.3 vs 51.0), n 59 -> +0.228 (62.5 vs 50.6), n 48 | KEPT: better in both. Caveats: evidence is weak (16 TRAIN and 11 TEST trades removed, TRAIN permutation p = 0.26); TEST losing streak 7 -> 8, max drawdown 8.1 -> 8.2 R, 2025 part -0.287 -> -0.359 R. |
| R3-S1+S2 (stack, not a new try) | -> +0.526 (64.2 vs 41.1) | -> +0.115 (56.5 vs 50.8), n 23 | DROPPED with R3-S1. |
| R3-O1 (lock +0.25R after +0.75R) | +0.150 (58.1 vs 50.0) -> +0.166 (63.9 vs 54.2) | +0.175 (60.2 vs 51.0) -> +0.125 (65.3 vs 57.9), n 98 | DROPPED: TEST mean R falls and the margin over break-even falls 9.2 -> 7.4 points; the higher raw win rate is bought with smaller wins (avg win 0.94 -> 0.71 R). |

Totals: 11 countermeasures tried over 3 rounds; kept 5 (R1-S1, R2-S2, R3-S2 for SWEEP; R1-O2, R2-O1 for ORB); dropped 6 (R1-S2, R1-O1, R2-S1, R2-O2, R3-S1, R3-O1).

## FROZEN

Frozen by the judge after round 3. No further change to these texts is allowed before or during Confirm. Common execution model for both (unchanged from the task): EURUSD, 1 pip = 0.0001; H1 signal bars built from 1-minute BID quotes on UTC hour boundaries; trading day ends 17:00 New York (zoneinfo); a "valid" trading day is a weekday day with at least 720 minutes of quotes; market entry at the open quote of the first 1-minute bar after the signal bar closes (long at ask, short at bid); long stop/target on bid, short on ask, minute by minute; stop and target in the same minute = stop; a gap through the stop fills at the worse open; extra cost 0.3 pips per round trip; no entry in the first/last 2 hours of the trading week; flat by the last bar of the week.

### SWEEP (frozen) = baseline + R1-S1 + R2-S2 + R3-S2

1. Reference levels: the high and the low of the previous valid trading day. Previous-day direction (pdir) = sign of (close of the previous valid trading day minus close of the valid trading day before it); +1 up, -1 down.
2. Signal window: H1 bars starting 07:00, 08:00, ..., 14:00 UTC (07:00-14:59). The 15:00 bar gives no signal.
3. Event, per level: the FIRST H1 bar in the window whose high exceeds the previous-day high by >= 1.2 pips and whose close is back below that high (mirror: low at least 1.2 pips below the previous-day low and close back above it). Only this first event per level per day is considered; if it is rejected or skipped by any rule below, the level is used up for the day.
4. Side: against the break (short after a failed high break, long after a failed low break).
5. Direction/time rule: if pdir is 0 or undefined, no trade. If the trade side equals pdir (long with pdir +1, short with pdir -1) it may be taken from any signal bar in the window. If the trade side is opposite to pdir it is taken only if the signal bar starts at 12:00, 13:00 or 14:00 UTC.
6. Stop = signal bar's extreme (high for a short, low for a long) + 2.0 pips beyond it. R = distance from the fill to the stop.
7. Skip if fill-to-stop distance is under 12.0 pips.
8. Target = midpoint of the previous day's range. Skip if the midpoint is not on the profit side of the fill by at least 0.5R.
9. Exit: stop, target, 24 hours after entry, or the last bar of the week, whichever comes first.

Measured (cost 0.3), TRAIN | TEST: n 92 | 48; trades/month 3.8 | 2.7; win rate 55.4% [45.3, 65.2] | 62.5% [48.4, 74.8]; break-even 41.4% | 50.6%; mean R +0.332 [+0.004, +0.665] | +0.228 [-0.153, +0.550]; mean pips +6.78 | +4.13; max drawdown 5.6 | 8.2 R; max losing streak 5 | 8; cost 0.8: +0.306 | +0.200 R; random-entry percentile 100 | 96; 2024 +0.469 R (n 34), 2025 H1 -0.359 R (n 14).

### ORB (frozen) = baseline + R1-O2 + R2-O1

1. Range: high and low of 00:00-06:59 UTC (bid). Midpoint = (high + low) / 2.
2. No trade if the UTC calendar date of the signal bar is a Monday.
3. Signal window: H1 bars starting 07:00, 08:00, 09:00, 10:00 UTC. Signal = the first H1 close beyond the range (above the high -> long, below the low -> short). If the first close beyond the range comes later than the 10:00 bar, no trade that day. One trade per day.
4. Take the trade only if the break direction equals the previous-day direction (pdir as defined for SWEEP); pdir 0 or undefined: no trade.
5. Stop = range midpoint. R = distance from the fill to the stop. Target = 1R from the fill. The stop is never moved.
6. Exit: stop, target, or 16:00 UTC if still open.

Measured (cost 0.3), TRAIN | TEST: n 155 | 98; trades/month 6.5 | 5.4; win rate 58.1% [50.2, 65.5] | 60.2% [50.3, 69.3]; break-even 50.0% | 51.0%; mean R +0.150 [+0.042, +0.256] | +0.175 [+0.010, +0.329]; mean pips +3.24 | +3.08; max drawdown 6.1 | 7.2 R; max losing streak 4 | 7; cost 0.8: +0.123 | +0.141 R; random-entry percentile 99 | 99; 2024 +0.231 R (n 73), 2025 H1 +0.012 R (n 25).

### Which method may be confirmed

Gate: frozen rule positive in mean R on BOTH TRAIN and TEST, n_TEST >= 60, win rate above its break-even in both.

- ORB: PASSES (TEST n 98, +0.175 R, 60.2% vs 51.0%; TRAIN +0.150 R, 58.1% vs 50.0%). May be confirmed once, with the text above, by setting PDCA_OPEN_CONFIRM=1 in the Confirm phase only.
- SWEEP: DOES NOT PASS, on sample size only (TEST n 48 < 60; it would also fail without R3-S2, n 59). Mean R and win-rate margin are positive in both periods, but the TEST interval includes zero, the 2025 half-year is negative in every version, and 3 of the 6 SWEEP countermeasures tried (R1-S2, R2-S1, R3-S1) had large TRAIN gains that did not carry to TEST. It is NOT discarded: it stays frozen as written and is to be tracked forward (paper) until it has at least 60 out-of-sample trades; CONFIRM must not be spent on it now.

Honest caveats for the report: both rules were selected using TEST for keep/drop (5 kept of 11), so TEST numbers are optimistic to some degree; CONFIRM is the only untouched data. Both run below the 8 trades/month guide (ORB about 5-6, SWEEP about 3). ORB's 2025 H1 is about flat (+0.012 R, n 25).

## CONFIRM OPENED (2026-12-23, ORB only, one shot)

- Rules hash (sha256 of the FROZEN section as it stood + methods.py, sim.py, data.py, run_base.py): 2cc6cb7387b5874c1123f06188d752a59599945f3c65b0e69d44d41133f74c30
- methods.py sha256: 1cfeabbc2f12f33ec86b6c22970626bb9873f56a21bb20d9236c2fbe11578666 ; run_confirm.py sha256: f539cdaa56b280f13bce23b4422a89f9879cea42e4af085ad3b4aee45858add0
- Run: PDCA_OPEN_CONFIRM=1 python research_pdca/code/run_confirm.py ; ORB baseline and ORB FROZEN (last_signal_hour=10, skip_monday=True). SWEEP not evaluated.
- Before opening, TRAIN and TEST were rerun with the lock closed and reproduced the saved trades exactly.
- No rule changes of any kind after this point.

### CONFIRM result (verbatim from out/confirm_tables.md)

#### ORB baseline (cost 0.3 pips unless stated)

| statistic | TRAIN | TEST | CONFIRM |
|---|---|---|---|
| n | 204 | 132 | 106 |
| trades/month | 8.5 | 7.3 | 5.9 |
| win rate % [Wilson 95] | 52.9 [46.1, 59.7] | 54.5 [46.0, 62.8] | 56.6 [47.1, 65.6] |
| break-even win rate % | 51.1 | 51.0 | 48.4 |
| avg win R / avg loss R | 0.88 / 0.92 | 0.92 / 0.96 | 0.93 / 0.87 |
| mean R [month boot 95] | +0.034 [-0.055, +0.126] | +0.067 [-0.051, +0.174] | +0.149 [+0.025, +0.262] |
| mean pips [month boot 95] | +0.75 [-1.76, +3.53] | +1.02 [-1.53, +3.40] | +2.63 [+0.76, +4.63] |
| total R | +6.9 | +8.8 | +15.7 |
| profit factor (pips) / (R) | 1.07 / 1.08 | 1.12 / 1.15 | 1.39 / 1.39 |
| max losing streak | 5 | 6 | 3 |
| worst trade R | -1.05 | -1.05 | -1.04 |
| max drawdown R | 10.8 | 8.5 | 3.9 |
| trades < -1.2R | 0 | 0 | 0 |
| median stop pips | 21.4 | 15.9 | 16.9 |
| exits stop/target/time/week | 83/91/30/0 | 54/66/12/0 | 37/55/14/0 |
| year 2022: n, mean R, mean pips | 96, +0.033, +2.48 | - | - |
| year 2023: n, mean R, mean pips | 108, +0.034, -0.78 | - | - |
| long: n, win %, mean R | 104, 52.9, +0.020 | 71, 62.0, +0.183 | 44, 59.1, +0.188 |
| short: n, win %, mean R | 100, 53.0, +0.048 | 61, 45.9, -0.068 | 62, 54.8, +0.120 |
| cost 0.0: mean R / mean pips / win % | +0.049 / +1.05 / 52.9 | +0.088 / +1.32 / 54.5 | +0.168 / +2.93 / 56.6 |
| cost 0.3: mean R / mean pips / win % | +0.034 / +0.75 / 52.9 | +0.067 / +1.02 / 54.5 | +0.149 / +2.63 / 56.6 |
| cost 0.8: mean R / mean pips / win % | +0.008 / +0.25 / 52.5 | +0.032 / +0.52 / 53.8 | +0.117 / +2.13 / 56.6 |
| random entries: mean R / percentile of actual | -0.035 / 85 | -0.047 / 93 | -0.030 / 97 |
| signals -> skipped | 204 -> {} | 132 -> {} | 106 -> {} |
| year 2024: n, mean R, mean pips | - | 100, +0.087, +1.42 | - |
| year 2025: n, mean R, mean pips | - | 32, +0.005, -0.21 | 44, +0.239, +2.93 |
| year 2026: n, mean R, mean pips | - | - | 62, +0.085, +2.42 |

#### ORB final (cost 0.3 pips unless stated)

| statistic | TRAIN | TEST | CONFIRM |
|---|---|---|---|
| n | 155 | 98 | 76 |
| trades/month | 6.5 | 5.4 | 4.2 |
| win rate % [Wilson 95] | 58.1 [50.2, 65.5] | 60.2 [50.3, 69.3] | 53.9 [42.8, 64.7] |
| break-even win rate % | 50.0 | 51.0 | 49.3 |
| avg win R / avg loss R | 0.93 / 0.93 | 0.94 / 0.98 | 0.94 / 0.92 |
| mean R [month boot 95] | +0.150 [+0.042, +0.256] | +0.175 [+0.010, +0.329] | +0.086 [-0.124, +0.268] |
| mean pips [month boot 95] | +3.24 [+0.47, +6.10] | +3.08 [+0.17, +5.78] | +2.23 [-1.23, +5.26] |
| total R | +23.2 | +17.2 | +6.5 |
| profit factor (pips) / (R) | 1.35 / 1.38 | 1.40 / 1.45 | 1.31 / 1.20 |
| max losing streak | 4 | 7 | 3 |
| worst trade R | -1.04 | -1.05 | -1.04 |
| max drawdown R | 6.1 | 7.2 | 4.7 |
| trades < -1.2R | 0 | 0 | 0 |
| median stop pips | 21.0 | 16.1 | 17.0 |
| exits stop/target/time/week | 57/81/17/0 | 36/55/7/0 | 31/38/7/0 |
| year 2022: n, mean R, mean pips | 72, +0.116, +5.22 | - | - |
| year 2023: n, mean R, mean pips | 83, +0.179, +1.51 | - | - |
| long: n, win %, mean R | 78, 59.0, +0.167 | 52, 65.4, +0.273 | 29, 55.2, +0.124 |
| short: n, win %, mean R | 77, 57.1, +0.131 | 46, 54.3, +0.065 | 47, 53.2, +0.063 |
| cost 0.0: mean R / mean pips / win % | +0.166 / +3.54 / 58.1 | +0.196 / +3.38 / 60.2 | +0.106 / +2.53 / 53.9 |
| cost 0.3: mean R / mean pips / win % | +0.150 / +3.24 / 58.1 | +0.175 / +3.08 / 60.2 | +0.086 / +2.23 / 53.9 |
| cost 0.8: mean R / mean pips / win % | +0.123 / +2.74 / 57.4 | +0.141 / +2.58 / 59.2 | +0.053 / +1.73 / 53.9 |
| random entries: mean R / percentile of actual | -0.032 / 99 | -0.053 / 99 | -0.027 / 86 |
| signals -> skipped | 155 -> {} | 98 -> {} | 76 -> {} |
| year 2024: n, mean R, mean pips | - | 73, +0.231, +3.71 | - |
| year 2025: n, mean R, mean pips | - | 25, +0.012, +1.26 | 32, +0.111, +1.16 |
| year 2026: n, mean R, mean pips | - | - | 44, +0.068, +3.01 |

CONFIRM coverage: 2025-07-01 to 2026-12-18, 302 valid days; missing weeks: 2025-07-14, 2025-07-21, 2026-05-04, 2026-05-11, 2026-05-18, 2026-05-25, 2026-06-01, 2026-06-08, 2026-06-15, 2026-06-22, 2026-06-29, 2026-07-06, 2026-07-13, 2026-07-20, 2026-07-27, 2026-08-03; weeks under 3000 min: none

## CROSS-PAIR (untuned)

Identical ORB and SWEEP rules (original and FROZEN) on GBPUSD, USDJPY, AUDUSD, EURJPY, 2022-01..2026-12-18. Nothing was
re-tuned or selected on these pairs; this is a measurement, not a countermeasure (tried-count stays 11). Code:
`code/xpair/` (xlib.py, run_xpair.py, verify_eurusd.py, report.py); no existing file in `code/` was edited (data glob and PIP
are repointed at run time). EURUSD reproduced trade by trade (entry times and R) for TRAIN, TEST and ORB CONFIRM, both rules:
`out/xpair/verify_eurusd.md`. EURUSD SWEEP was not loaded after 2025-06-30. Gap audit: `out/xpair/gaps.md` (all four pairs
miss the same 22 weeks, incl. 14 weeks 2026-05-04..08-03). Full per-span statistics: `out/xpair/tables_full.md`.

Choices where the specification was silent:

- Daily range = bid high - low in pips of each valid trading day (17:00 NY boundary, weekday, >= 720 min), labels in 2022-2023; k = pair median / EURUSD median.
- frozen-scaled: only SWEEP has the three thresholds (pierce 1.2k, buffer 2k, min stop 12k). ORB frozen-scaled is identical to ORB frozen. No "original-scaled" variant.
- Cost 0.3 pips (0.8 sensitivity) in the pair's own pips, on top of real bid/ask. No rule or cost change for JPY pairs other than pip = 0.01.
- Spans select by signal time. trades/month divides by calendar months, data holes included. Year = UTC year of entry.
- Pooled: equal risk (1R per trade, no cap on simultaneous positions). Joint bootstrap draws calendar months with all pairs' trades in them. Pair-year = pair x calendar year within the span (total R > 0; a half year counts as one). Portfolio drawdown in exit-time order; worst month and losing-month runs by entry month; a month with no trade is not a losing month.
- Correlation: Pearson of monthly total R; months with no trade in any pair dropped, otherwise a pair without trades = 0.
- "random meanR" in pooled tables = trade-weighted mean of each pair's matched random-entry mean (no pooled percentile computed).
- All-five pooling of ORB includes EURUSD TRAIN/TEST, which is development data.

### Scale factors (frozen-scaled SWEEP only; ORB has no pip threshold, so ORB scaled = ORB frozen)

| pair | median daily range 2022-23 (pips) | k | pierce | buffer | min stop |
|---|---|---|---|---|---|
| EURUSD | 83.9 | 1.000 | 1.20 | 2.00 | 12.00 |
| GBPUSD | 101.8 | 1.213 | 1.46 | 2.43 | 14.56 |
| USDJPY | 117.5 | 1.400 | 1.68 | 2.80 | 16.80 |
| AUDUSD | 72.4 | 0.863 | 1.04 | 1.73 | 10.36 |
| EURJPY | 126.4 | 1.506 | 1.81 | 3.01 | 18.07 |

### GBPUSD

| rule and span | n | /month | win % [Wilson95] | break-even % | mean R [month boot 95] | mean pips | PF(R) | rand pctile |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 472 | 7.9 | 50.2 [45.7, 54.7] | 51.2 | -0.017 [-0.100, +0.077] | +0.37 | 0.96 | 72 |
| ORB orig 2022-23 | 215 | 9.0 | 52.1 [45.4, 58.7] | 51.8 | +0.005 [-0.123, +0.152] | +0.54 | 1.01 | 76 |
| ORB orig 2024-01..2025-06 | 139 | 7.7 | 51.1 [42.9, 59.2] | 49.9 | +0.021 [-0.131, +0.174] | +2.21 | 1.05 | 79 |
| ORB orig 2025-07..end | 118 | 6.6 | 45.8 [37.0, 54.7] | 51.3 | -0.103 [-0.232, +0.029] | -2.12 | 0.80 | 22 |
| ORB frozen 2022-end | 352 | 5.9 | 53.4 [48.2, 58.6] | 50.7 | +0.050 [-0.057, +0.162] | +2.22 | 1.12 | 96 |
| ORB frozen 2022-23 | 160 | 6.7 | 56.9 [49.1, 64.3] | 51.8 | +0.095 [-0.086, +0.287] | +2.52 | 1.23 | 97 |
| ORB frozen 2024-01..2025-06 | 111 | 6.2 | 52.3 [43.0, 61.3] | 49.1 | +0.056 [-0.110, +0.234] | +3.47 | 1.13 | 87 |
| ORB frozen 2025-07..end | 81 | 4.5 | 48.1 [37.6, 58.9] | 50.5 | -0.045 [-0.207, +0.129] | -0.07 | 0.91 | 45 |
| SWEEP orig 2022-end | 605 | 10.1 | 36.5 [32.8, 40.4] | 39.5 | -0.075 [-0.198, +0.060] | -0.82 | 0.88 | 49 |
| SWEEP orig 2022-23 | 274 | 11.4 | 38.7 [33.1, 44.6] | 39.9 | -0.030 [-0.237, +0.196] | -0.35 | 0.95 | 65 |
| SWEEP orig 2024-01..2025-06 | 173 | 9.6 | 37.6 [30.7, 45.0] | 38.9 | -0.035 [-0.276, +0.199] | +0.22 | 0.94 | 71 |
| SWEEP orig 2025-07..end | 158 | 8.8 | 31.6 [24.9, 39.3] | 39.4 | -0.198 [-0.380, -0.034] | -2.77 | 0.71 | 18 |
| SWEEP frozen 2022-end | 205 | 3.4 | 43.4 [36.8, 50.3] | 44.6 | -0.027 [-0.228, +0.188] | -0.22 | 0.95 | 64 |
| SWEEP frozen 2022-23 | 108 | 4.5 | 46.3 [37.2, 55.7] | 43.0 | +0.076 [-0.230, +0.419] | +1.76 | 1.14 | 81 |
| SWEEP frozen 2024-01..2025-06 | 49 | 2.7 | 46.9 [33.7, 60.6] | 49.8 | -0.059 [-0.394, +0.274] | -1.00 | 0.89 | 56 |
| SWEEP frozen 2025-07..end | 48 | 2.7 | 33.3 [21.7, 47.5] | 43.1 | -0.226 [-0.576, +0.186] | -3.88 | 0.66 | 20 |
| SWEEP frozen-scaled 2022-end | 177 | 3.0 | 47.5 [40.2, 54.8] | 46.8 | +0.014 [-0.197, +0.236] | +0.42 | 1.03 | 77 |
| SWEEP frozen-scaled 2022-23 | 95 | 4.0 | 51.6 [41.7, 61.4] | 44.7 | +0.150 [-0.171, +0.485] | +2.98 | 1.32 | 93 |
| SWEEP frozen-scaled 2024-01..2025-06 | 37 | 2.1 | 51.4 [35.9, 66.6] | 54.5 | -0.059 [-0.392, +0.288] | -1.28 | 0.88 | 49 |
| SWEEP frozen-scaled 2025-07..end | 45 | 2.5 | 35.6 [23.2, 50.2] | 45.2 | -0.212 [-0.582, +0.172] | -3.60 | 0.67 | 24 |

| rule and span | max lose streak | worst R | maxDD R | <-1.2R | long n meanR | short n meanR | meanR @0.8 | med stop pips |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 8 | -1.04 | 21.1 | 0 | 231 +0.046 | 241 -0.078 | -0.040 | 24.2 |
| ORB orig 2022-23 | 6 | -1.03 | 20.7 | 0 | 98 +0.104 | 117 -0.078 | -0.014 | 28.4 |
| ORB orig 2024-01..2025-06 | 5 | -1.04 | 10.1 | 0 | 79 +0.136 | 60 -0.130 | -0.007 | 20.1 |
| ORB orig 2025-07..end | 8 | -1.03 | 20.2 | 0 | 54 -0.191 | 64 -0.028 | -0.127 | 22.1 |
| ORB frozen 2022-end | 7 | -1.04 | 16.2 | 0 | 174 +0.120 | 178 -0.018 | +0.027 | 24.6 |
| ORB frozen 2022-23 | 6 | -1.03 | 16.2 | 0 | 74 +0.166 | 86 +0.033 | +0.075 | 28.7 |
| ORB frozen 2024-01..2025-06 | 5 | -1.04 | 10.8 | 0 | 66 +0.205 | 45 -0.163 | +0.028 | 21.1 |
| ORB frozen 2025-07..end | 7 | -1.03 | 9.3 | 0 | 34 -0.147 | 47 +0.029 | -0.068 | 20.7 |
| SWEEP orig 2022-end | 16 | -1.08 | 78.7 | 0 | 308 -0.167 | 297 +0.020 | -0.108 | 18.4 |
| SWEEP orig 2022-23 | 11 | -1.07 | 41.4 | 0 | 140 -0.151 | 134 +0.097 | -0.056 | 22.0 |
| SWEEP orig 2024-01..2025-06 | 16 | -1.08 | 23.0 | 0 | 78 -0.144 | 95 +0.054 | -0.074 | 14.9 |
| SWEEP orig 2025-07..end | 7 | -1.08 | 37.2 | 0 | 90 -0.213 | 68 -0.178 | -0.234 | 17.1 |
| SWEEP frozen 2022-end | 10 | -1.03 | 22.3 | 0 | 111 -0.051 | 94 +0.002 | -0.051 | 20.7 |
| SWEEP frozen 2022-23 | 9 | -1.03 | 13.0 | 0 | 57 +0.078 | 51 +0.074 | +0.054 | 22.4 |
| SWEEP frozen 2024-01..2025-06 | 5 | -1.02 | 6.4 | 0 | 22 +0.008 | 27 -0.113 | -0.085 | 18.0 |
| SWEEP frozen 2025-07..end | 10 | -1.02 | 13.3 | 0 | 32 -0.322 | 16 -0.036 | -0.253 | 18.6 |
| SWEEP frozen-scaled 2022-end | 9 | -1.02 | 14.8 | 0 | 98 +0.000 | 79 +0.032 | -0.007 | 22.1 |
| SWEEP frozen-scaled 2022-23 | 7 | -1.02 | 11.2 | 0 | 52 +0.134 | 43 +0.170 | +0.130 | 23.7 |
| SWEEP frozen-scaled 2024-01..2025-06 | 4 | -1.02 | 5.7 | 0 | 16 +0.184 | 21 -0.244 | -0.081 | 22.7 |
| SWEEP frozen-scaled 2025-07..end | 9 | -1.02 | 11.5 | 0 | 30 -0.329 | 15 +0.021 | -0.237 | 19.6 |

Per-year mean R (n):

| rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| ORB orig | -0.089 (107) | +0.098 (108) | +0.018 (105) | -0.072 (77) | -0.074 (75) |
| ORB frozen | -0.061 (80) | +0.250 (80) | +0.026 (84) | +0.035 (60) | -0.034 (48) |
| SWEEP orig | +0.060 (138) | -0.121 (136) | -0.088 (125) | -0.082 (120) | -0.193 (86) |
| SWEEP frozen | +0.179 (56) | -0.034 (52) | -0.055 (34) | -0.171 (38) | -0.215 (25) |
| SWEEP frozen-scaled | +0.210 (54) | +0.072 (41) | -0.164 (25) | -0.052 (33) | -0.247 (24) |

### USDJPY

| rule and span | n | /month | win % [Wilson95] | break-even % | mean R [month boot 95] | mean pips | PF(R) | rand pctile |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 344 | 5.7 | 54.7 [49.4, 59.8] | 50.0 | +0.072 [-0.026, +0.171] | +4.97 | 1.20 | 99 |
| ORB orig 2022-23 | 157 | 6.5 | 59.2 [51.4, 66.6] | 51.0 | +0.129 [-0.023, +0.264] | +6.87 | 1.40 | 99 |
| ORB orig 2024-01..2025-06 | 95 | 5.3 | 54.7 [44.7, 64.4] | 50.9 | +0.062 [-0.158, +0.272] | +7.09 | 1.17 | 87 |
| ORB orig 2025-07..end | 92 | 5.1 | 46.7 [36.9, 56.9] | 47.7 | -0.015 [-0.166, +0.136] | -0.46 | 0.96 | 52 |
| ORB frozen 2022-end | 253 | 4.2 | 55.7 [49.6, 61.7] | 48.8 | +0.110 [+0.000, +0.219] | +6.87 | 1.32 | 99 |
| ORB frozen 2022-23 | 114 | 4.8 | 59.6 [50.5, 68.2] | 49.3 | +0.169 [-0.020, +0.332] | +8.88 | 1.52 | 99 |
| ORB frozen 2024-01..2025-06 | 73 | 4.1 | 58.9 [47.4, 69.5] | 49.0 | +0.156 [-0.089, +0.412] | +10.65 | 1.49 | 97 |
| ORB frozen 2025-07..end | 66 | 3.7 | 45.5 [34.0, 57.4] | 48.2 | -0.043 [-0.199, +0.092] | -0.79 | 0.90 | 40 |
| SWEEP orig 2022-end | 494 | 8.2 | 29.1 [25.3, 33.3] | 33.1 | -0.119 [-0.247, +0.017] | -2.19 | 0.83 | 15 |
| SWEEP orig 2022-23 | 227 | 9.5 | 26.9 [21.5, 33.0] | 33.3 | -0.194 [-0.392, +0.013] | -3.94 | 0.73 | 7 |
| SWEEP orig 2024-01..2025-06 | 141 | 7.8 | 33.3 [26.1, 41.5] | 33.4 | -0.001 [-0.201, +0.234] | +1.54 | 1.00 | 59 |
| SWEEP orig 2025-07..end | 126 | 7.0 | 28.6 [21.4, 37.0] | 32.5 | -0.118 [-0.335, +0.126] | -3.20 | 0.83 | 38 |
| SWEEP frozen 2022-end | 183 | 3.0 | 33.9 [27.4, 41.0] | 36.9 | -0.078 [-0.322, +0.188] | -1.78 | 0.88 | 36 |
| SWEEP frozen 2022-23 | 93 | 3.9 | 35.5 [26.5, 45.6] | 37.0 | -0.039 [-0.416, +0.390] | -0.16 | 0.94 | 54 |
| SWEEP frozen 2024-01..2025-06 | 51 | 2.8 | 39.2 [27.0, 52.9] | 34.8 | +0.121 [-0.253, +0.530] | +1.42 | 1.21 | 78 |
| SWEEP frozen 2025-07..end | 39 | 2.2 | 23.1 [12.6, 38.3] | 42.8 | -0.433 [-0.736, -0.056] | -9.83 | 0.40 | 3 |
| SWEEP frozen-scaled 2022-end | 158 | 2.6 | 35.4 [28.4, 43.2] | 37.6 | -0.054 [-0.291, +0.193] | -1.83 | 0.91 | 45 |
| SWEEP frozen-scaled 2022-23 | 82 | 3.4 | 37.8 [28.1, 48.6] | 37.7 | +0.003 [-0.343, +0.408] | +0.11 | 1.00 | 67 |
| SWEEP frozen-scaled 2024-01..2025-06 | 47 | 2.6 | 36.2 [24.0, 50.5] | 35.8 | +0.011 [-0.358, +0.372] | -0.47 | 1.02 | 56 |
| SWEEP frozen-scaled 2025-07..end | 29 | 1.6 | 27.6 [14.7, 45.7] | 42.5 | -0.318 [-0.619, +0.106] | -9.53 | 0.51 | 11 |

| rule and span | max lose streak | worst R | maxDD R | <-1.2R | long n meanR | short n meanR | meanR @0.8 | med stop pips |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 7 | -1.04 | 9.9 | 0 | 225 +0.027 | 119 +0.157 | +0.056 | 35.3 |
| ORB orig 2022-23 | 7 | -1.04 | 7.1 | 0 | 101 +0.076 | 56 +0.226 | +0.113 | 35.6 |
| ORB orig 2024-01..2025-06 | 7 | -1.03 | 9.9 | 0 | 59 -0.002 | 36 +0.167 | +0.047 | 40.9 |
| ORB orig 2025-07..end | 4 | -1.02 | 5.3 | 0 | 65 -0.022 | 27 +0.003 | -0.032 | 32.2 |
| ORB frozen 2022-end | 7 | -1.04 | 7.8 | 0 | 172 +0.043 | 81 +0.251 | +0.094 | 36.1 |
| ORB frozen 2022-23 | 7 | -1.04 | 6.2 | 0 | 72 +0.074 | 42 +0.330 | +0.152 | 35.9 |
| ORB frozen 2024-01..2025-06 | 5 | -1.03 | 7.8 | 0 | 47 +0.102 | 26 +0.253 | +0.142 | 44.2 |
| ORB frozen 2025-07..end | 3 | -1.02 | 5.3 | 0 | 53 -0.051 | 13 -0.010 | -0.061 | 31.7 |
| SWEEP orig 2022-end | 16 | -1.09 | 67.3 | 0 | 208 -0.015 | 286 -0.195 | -0.149 | 21.1 |
| SWEEP orig 2022-23 | 16 | -1.08 | 48.8 | 0 | 94 -0.015 | 133 -0.321 | -0.224 | 20.6 |
| SWEEP orig 2024-01..2025-06 | 8 | -1.06 | 17.8 | 0 | 65 +0.027 | 76 -0.025 | -0.028 | 24.7 |
| SWEEP orig 2025-07..end | 15 | -1.09 | 26.3 | 0 | 49 -0.072 | 77 -0.147 | -0.151 | 18.6 |
| SWEEP frozen 2022-end | 15 | -1.02 | 30.4 | 0 | 88 -0.086 | 95 -0.071 | -0.099 | 25.5 |
| SWEEP frozen 2022-23 | 7 | -1.02 | 16.8 | 0 | 41 +0.145 | 52 -0.183 | -0.060 | 25.7 |
| SWEEP frozen 2024-01..2025-06 | 9 | -1.02 | 13.5 | 0 | 26 -0.073 | 25 +0.323 | +0.102 | 28.9 |
| SWEEP frozen 2025-07..end | 15 | -1.02 | 17.5 | 0 | 21 -0.551 | 18 -0.296 | -0.458 | 20.4 |
| SWEEP frozen-scaled 2022-end | 11 | -1.02 | 23.4 | 0 | 77 -0.133 | 81 +0.021 | -0.072 | 28.8 |
| SWEEP frozen-scaled 2022-23 | 6 | -1.02 | 14.7 | 0 | 38 +0.057 | 44 -0.045 | -0.015 | 29.0 |
| SWEEP frozen-scaled 2024-01..2025-06 | 9 | -1.02 | 12.6 | 0 | 24 -0.174 | 23 +0.203 | -0.006 | 30.0 |
| SWEEP frozen-scaled 2025-07..end | 10 | -1.02 | 11.4 | 0 | 15 -0.548 | 14 -0.071 | -0.338 | 22.8 |

Per-year mean R (n):

| rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| ORB orig | +0.189 (83) | +0.063 (74) | +0.038 (65) | +0.054 (64) | -0.025 (58) |
| ORB frozen | +0.265 (63) | +0.049 (51) | +0.103 (53) | +0.080 (45) | -0.013 (41) |
| SWEEP orig | -0.136 (105) | -0.244 (122) | +0.134 (92) | -0.184 (92) | -0.124 (83) |
| SWEEP frozen | -0.019 (43) | -0.056 (50) | +0.447 (34) | -0.446 (29) | -0.481 (27) |
| SWEEP frozen-scaled | +0.164 (38) | -0.137 (44) | +0.322 (30) | -0.415 (28) | -0.374 (18) |

### AUDUSD

| rule and span | n | /month | win % [Wilson95] | break-even % | mean R [month boot 95] | mean pips | PF(R) | rand pctile |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 329 | 5.5 | 48.6 [43.3, 54.0] | 52.6 | -0.065 [-0.152, +0.026] | -1.71 | 0.85 | 29 |
| ORB orig 2022-23 | 159 | 6.6 | 50.9 [43.2, 58.6] | 53.7 | -0.046 [-0.176, +0.077] | -1.40 | 0.89 | 41 |
| ORB orig 2024-01..2025-06 | 86 | 4.8 | 54.7 [44.2, 64.7] | 52.5 | +0.035 [-0.161, +0.207] | -0.86 | 1.09 | 78 |
| ORB orig 2025-07..end | 84 | 4.7 | 38.1 [28.4, 48.8] | 50.7 | -0.202 [-0.339, -0.052] | -3.15 | 0.60 | 5 |
| ORB frozen 2022-end | 243 | 4.0 | 48.6 [42.3, 54.8] | 52.5 | -0.066 [-0.168, +0.045] | -1.64 | 0.85 | 31 |
| ORB frozen 2022-23 | 121 | 5.0 | 49.6 [40.8, 58.4] | 53.0 | -0.056 [-0.212, +0.100] | -1.89 | 0.87 | 36 |
| ORB frozen 2024-01..2025-06 | 65 | 3.6 | 53.8 [41.9, 65.4] | 52.8 | +0.017 [-0.199, +0.217] | -0.86 | 1.04 | 72 |
| ORB frozen 2025-07..end | 57 | 3.2 | 40.4 [28.6, 53.3] | 51.0 | -0.181 [-0.382, +0.007] | -2.00 | 0.65 | 12 |
| SWEEP orig 2022-end | 472 | 7.9 | 31.4 [27.3, 35.7] | 37.1 | -0.156 [-0.299, -0.008] | -1.88 | 0.77 | 8 |
| SWEEP orig 2022-23 | 200 | 8.3 | 27.5 [21.8, 34.1] | 36.3 | -0.243 [-0.463, -0.012] | -3.08 | 0.67 | 4 |
| SWEEP orig 2024-01..2025-06 | 138 | 7.7 | 34.8 [27.3, 43.0] | 34.2 | +0.018 [-0.317, +0.392] | -0.83 | 1.03 | 71 |
| SWEEP orig 2025-07..end | 134 | 7.4 | 33.6 [26.1, 41.9] | 42.0 | -0.203 [-0.360, +0.006] | -1.18 | 0.70 | 15 |
| SWEEP frozen 2022-end | 119 | 2.0 | 44.5 [35.9, 53.5] | 47.7 | -0.064 [-0.265, +0.133] | -0.83 | 0.88 | 45 |
| SWEEP frozen 2022-23 | 62 | 2.6 | 41.9 [30.5, 54.3] | 44.8 | -0.062 [-0.343, +0.205] | -0.90 | 0.89 | 47 |
| SWEEP frozen 2024-01..2025-06 | 32 | 1.8 | 40.6 [25.5, 57.7] | 48.1 | -0.151 [-0.492, +0.288] | -2.71 | 0.74 | 28 |
| SWEEP frozen 2025-07..end | 25 | 1.4 | 56.0 [37.1, 73.3] | 53.5 | +0.045 [-0.349, +0.435] | +1.73 | 1.11 | 69 |
| SWEEP frozen-scaled 2022-end | 136 | 2.3 | 43.4 [35.3, 51.8] | 43.5 | -0.002 [-0.220, +0.213] | -0.08 | 1.00 | 69 |
| SWEEP frozen-scaled 2022-23 | 69 | 2.9 | 40.6 [29.8, 52.4] | 39.8 | +0.019 [-0.325, +0.360] | +0.10 | 1.03 | 68 |
| SWEEP frozen-scaled 2024-01..2025-06 | 36 | 2.0 | 38.9 [24.8, 55.1] | 45.5 | -0.136 [-0.494, +0.306] | -2.35 | 0.76 | 29 |
| SWEEP frozen-scaled 2025-07..end | 31 | 1.7 | 54.8 [37.8, 70.8] | 49.3 | +0.108 [-0.201, +0.438] | +2.18 | 1.25 | 85 |

| rule and span | max lose streak | worst R | maxDD R | <-1.2R | long n meanR | short n meanR | meanR @0.8 | med stop pips |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 6 | -1.04 | 30.8 | 0 | 167 -0.054 | 162 -0.075 | -0.092 | 19.9 |
| ORB orig 2022-23 | 6 | -1.04 | 18.8 | 0 | 78 -0.024 | 81 -0.067 | -0.069 | 23.4 |
| ORB orig 2024-01..2025-06 | 6 | -1.04 | 8.7 | 0 | 43 +0.117 | 43 -0.046 | +0.004 | 16.8 |
| ORB orig 2025-07..end | 6 | -1.04 | 20.1 | 0 | 46 -0.265 | 38 -0.127 | -0.235 | 15.4 |
| ORB frozen 2022-end | 7 | -1.04 | 20.3 | 0 | 126 -0.057 | 117 -0.075 | -0.093 | 20.2 |
| ORB frozen 2022-23 | 6 | -1.04 | 16.0 | 0 | 63 -0.035 | 58 -0.078 | -0.078 | 24.0 |
| ORB frozen 2024-01..2025-06 | 6 | -1.04 | 10.0 | 0 | 34 +0.099 | 31 -0.073 | -0.014 | 16.8 |
| ORB frozen 2025-07..end | 7 | -1.04 | 12.5 | 0 | 29 -0.287 | 28 -0.072 | -0.213 | 15.6 |
| SWEEP orig 2022-end | 18 | -1.08 | 73.5 | 0 | 226 -0.090 | 246 -0.216 | -0.201 | 12.5 |
| SWEEP orig 2022-23 | 18 | -1.07 | 48.7 | 0 | 97 -0.247 | 103 -0.240 | -0.280 | 15.3 |
| SWEEP orig 2024-01..2025-06 | 10 | -1.07 | 25.8 | 0 | 63 +0.178 | 75 -0.117 | -0.033 | 11.1 |
| SWEEP orig 2025-07..end | 8 | -1.08 | 32.8 | 0 | 66 -0.116 | 68 -0.288 | -0.255 | 10.6 |
| SWEEP frozen 2022-end | 9 | -1.02 | 14.4 | 0 | 57 +0.148 | 62 -0.258 | -0.092 | 17.7 |
| SWEEP frozen 2022-23 | 6 | -1.02 | 8.6 | 0 | 29 +0.129 | 33 -0.230 | -0.087 | 21.4 |
| SWEEP frozen 2024-01..2025-06 | 9 | -1.02 | 9.5 | 0 | 16 +0.015 | 16 -0.317 | -0.183 | 14.9 |
| SWEEP frozen 2025-07..end | 4 | -1.02 | 4.4 | 0 | 12 +0.374 | 13 -0.259 | +0.014 | 15.2 |
| SWEEP frozen-scaled 2022-end | 11 | -1.03 | 16.1 | 0 | 66 +0.223 | 70 -0.213 | -0.032 | 15.8 |
| SWEEP frozen-scaled 2022-23 | 7 | -1.03 | 9.0 | 0 | 32 +0.224 | 37 -0.158 | -0.009 | 19.8 |
| SWEEP frozen-scaled 2024-01..2025-06 | 11 | -1.03 | 10.6 | 0 | 17 +0.131 | 19 -0.375 | -0.170 | 14.1 |
| SWEEP frozen-scaled 2025-07..end | 5 | -1.03 | 5.5 | 0 | 17 +0.313 | 14 -0.140 | +0.074 | 14.1 |

Per-year mean R (n):

| rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| ORB orig | +0.035 (88) | -0.145 (71) | -0.055 (58) | -0.064 (64) | -0.139 (48) |
| ORB frozen | -0.039 (69) | -0.078 (52) | -0.162 (43) | -0.013 (50) | -0.057 (29) |
| SWEEP orig | -0.202 (102) | -0.287 (98) | -0.051 (97) | +0.070 (86) | -0.291 (89) |
| SWEEP frozen | -0.108 (40) | +0.021 (22) | -0.103 (24) | -0.260 (13) | +0.107 (20) |
| SWEEP frozen-scaled | +0.085 (44) | -0.097 (25) | -0.164 (27) | +0.147 (18) | +0.011 (22) |

### EURJPY

| rule and span | n | /month | win % [Wilson95] | break-even % | mean R [month boot 95] | mean pips | PF(R) | rand pctile |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 416 | 6.9 | 51.2 [46.4, 56.0] | 50.8 | +0.006 [-0.086, +0.090] | +1.70 | 1.01 | 83 |
| ORB orig 2022-23 | 198 | 8.2 | 53.0 [46.1, 59.9] | 47.6 | +0.091 [+0.002, +0.179] | +5.11 | 1.24 | 97 |
| ORB orig 2024-01..2025-06 | 119 | 6.6 | 50.4 [41.6, 59.2] | 52.3 | -0.032 [-0.260, +0.181] | -0.54 | 0.93 | 48 |
| ORB orig 2025-07..end | 99 | 5.5 | 48.5 [38.9, 58.2] | 55.9 | -0.118 [-0.272, +0.055] | -2.44 | 0.74 | 18 |
| ORB frozen 2022-end | 317 | 5.3 | 53.3 [47.8, 58.7] | 51.3 | +0.033 [-0.072, +0.131] | +3.55 | 1.08 | 92 |
| ORB frozen 2022-23 | 148 | 6.2 | 54.1 [46.0, 61.9] | 48.3 | +0.096 [-0.040, +0.218] | +7.33 | 1.26 | 97 |
| ORB frozen 2024-01..2025-06 | 95 | 5.3 | 52.6 [42.7, 62.4] | 52.9 | -0.005 [-0.220, +0.183] | +0.35 | 0.99 | 59 |
| ORB frozen 2025-07..end | 74 | 4.1 | 52.7 [41.5, 63.7] | 55.6 | -0.046 [-0.260, +0.186] | +0.13 | 0.89 | 44 |
| SWEEP orig 2022-end | 559 | 9.3 | 32.4 [28.6, 36.4] | 35.2 | -0.081 [-0.196, +0.033] | -1.40 | 0.88 | 40 |
| SWEEP orig 2022-23 | 267 | 11.1 | 31.5 [26.2, 37.3] | 36.7 | -0.142 [-0.304, +0.013] | -2.00 | 0.79 | 17 |
| SWEEP orig 2024-01..2025-06 | 158 | 8.8 | 35.4 [28.4, 43.2] | 35.6 | -0.005 [-0.252, +0.243] | -0.13 | 0.99 | 79 |
| SWEEP orig 2025-07..end | 134 | 7.4 | 30.6 [23.4, 38.8] | 32.2 | -0.049 [-0.222, +0.143] | -1.72 | 0.93 | 58 |
| SWEEP frozen 2022-end | 219 | 3.6 | 36.5 [30.4, 43.1] | 38.8 | -0.056 [-0.241, +0.122] | +0.11 | 0.91 | 53 |
| SWEEP frozen 2022-23 | 103 | 4.3 | 36.9 [28.2, 46.5] | 40.5 | -0.088 [-0.349, +0.187] | +0.24 | 0.86 | 38 |
| SWEEP frozen 2024-01..2025-06 | 69 | 3.8 | 40.6 [29.8, 52.4] | 37.9 | +0.067 [-0.299, +0.388] | +2.06 | 1.12 | 81 |
| SWEEP frozen 2025-07..end | 47 | 2.6 | 29.8 [18.7, 44.0] | 35.9 | -0.165 [-0.562, +0.205] | -3.01 | 0.76 | 31 |
| SWEEP frozen-scaled 2022-end | 166 | 2.8 | 39.2 [32.1, 46.7] | 43.2 | -0.088 [-0.283, +0.096] | +0.45 | 0.85 | 34 |
| SWEEP frozen-scaled 2022-23 | 82 | 3.4 | 42.7 [32.5, 53.5] | 41.5 | +0.027 [-0.270, +0.345] | +2.34 | 1.05 | 70 |
| SWEEP frozen-scaled 2024-01..2025-06 | 53 | 2.9 | 39.6 [27.6, 53.1] | 46.9 | -0.145 [-0.403, +0.098] | +0.32 | 0.74 | 31 |
| SWEEP frozen-scaled 2025-07..end | 31 | 1.7 | 29.0 [16.1, 46.6] | 43.2 | -0.294 [-0.703, +0.086] | -4.33 | 0.54 | 11 |

| rule and span | max lose streak | worst R | maxDD R | <-1.2R | long n meanR | short n meanR | meanR @0.8 | med stop pips |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 7 | -1.03 | 25.1 | 0 | 261 -0.009 | 155 +0.031 | -0.009 | 37.0 |
| ORB orig 2022-23 | 5 | -1.03 | 7.9 | 0 | 119 +0.075 | 79 +0.114 | +0.077 | 41.5 |
| ORB orig 2024-01..2025-06 | 7 | -1.02 | 10.3 | 0 | 78 -0.052 | 41 +0.008 | -0.046 | 36.4 |
| ORB orig 2025-07..end | 5 | -1.02 | 21.1 | 0 | 64 -0.111 | 35 -0.133 | -0.136 | 28.8 |
| ORB frozen 2022-end | 5 | -1.03 | 22.2 | 0 | 198 +0.024 | 119 +0.047 | +0.018 | 37.3 |
| ORB frozen 2022-23 | 5 | -1.03 | 11.4 | 0 | 86 +0.080 | 62 +0.118 | +0.082 | 41.1 |
| ORB frozen 2024-01..2025-06 | 5 | -1.02 | 8.9 | 0 | 63 -0.029 | 32 +0.043 | -0.019 | 42.2 |
| ORB frozen 2025-07..end | 4 | -1.02 | 16.1 | 0 | 49 -0.005 | 25 -0.126 | -0.063 | 28.4 |
| SWEEP orig 2022-end | 12 | -1.07 | 73.0 | 0 | 218 -0.005 | 341 -0.129 | -0.108 | 22.7 |
| SWEEP orig 2022-23 | 11 | -1.07 | 54.4 | 0 | 101 -0.034 | 166 -0.207 | -0.167 | 24.1 |
| SWEEP orig 2024-01..2025-06 | 12 | -1.07 | 25.1 | 0 | 68 +0.071 | 90 -0.062 | -0.030 | 25.8 |
| SWEEP orig 2025-07..end | 6 | -1.05 | 25.4 | 0 | 49 -0.048 | 85 -0.049 | -0.081 | 18.1 |
| SWEEP frozen 2022-end | 11 | -1.02 | 29.7 | 0 | 89 +0.087 | 130 -0.154 | -0.077 | 25.7 |
| SWEEP frozen 2022-23 | 7 | -1.02 | 24.2 | 0 | 41 +0.138 | 62 -0.238 | -0.109 | 27.2 |
| SWEEP frozen 2024-01..2025-06 | 6 | -1.02 | 8.4 | 0 | 31 +0.168 | 38 -0.015 | +0.047 | 28.0 |
| SWEEP frozen 2025-07..end | 11 | -1.02 | 14.9 | 0 | 17 -0.183 | 30 -0.155 | -0.189 | 21.1 |
| SWEEP frozen-scaled 2022-end | 11 | -1.02 | 31.9 | 0 | 75 -0.033 | 91 -0.133 | -0.104 | 31.7 |
| SWEEP frozen-scaled 2022-23 | 6 | -1.02 | 12.7 | 0 | 37 +0.078 | 45 -0.015 | +0.011 | 32.0 |
| SWEEP frozen-scaled 2024-01..2025-06 | 5 | -1.02 | 10.1 | 0 | 23 -0.137 | 30 -0.150 | -0.160 | 34.2 |
| SWEEP frozen-scaled 2025-07..end | 9 | -1.02 | 12.4 | 0 | 15 -0.145 | 16 -0.434 | -0.312 | 27.0 |

Per-year mean R (n):

| rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| ORB orig | +0.054 (104) | +0.132 (94) | -0.073 (84) | -0.169 (77) | +0.065 (57) |
| ORB frozen | +0.033 (80) | +0.169 (68) | -0.024 (69) | -0.196 (56) | +0.201 (44) |
| SWEEP orig | +0.077 (135) | -0.365 (132) | -0.044 (108) | +0.108 (106) | -0.180 (78) |
| SWEEP frozen | +0.102 (57) | -0.324 (46) | +0.061 (40) | -0.133 (47) | +0.023 (29) |
| SWEEP frozen-scaled | +0.167 (50) | -0.191 (32) | -0.043 (32) | -0.447 (35) | +0.016 (17) |

### EURUSD (reference: development pair; SWEEP never read after 2025-06-30)

| rule and span | n | /month | win % [Wilson95] | break-even % | mean R [month boot 95] | mean pips | PF(R) | rand pctile |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 442 | 7.4 | 54.3 [49.6, 58.9] | 50.4 | +0.071 [+0.009, +0.133] | +1.28 | 1.17 | 99 |
| ORB orig 2022-23 | 204 | 8.5 | 52.9 [46.1, 59.7] | 51.1 | +0.034 [-0.055, +0.126] | +0.75 | 1.08 | 85 |
| ORB orig 2024-01..2025-06 | 132 | 7.3 | 54.5 [46.0, 62.8] | 51.0 | +0.067 [-0.051, +0.174] | +1.02 | 1.15 | 93 |
| ORB orig 2025-07..end | 106 | 5.9 | 56.6 [47.1, 65.6] | 48.4 | +0.149 [+0.025, +0.262] | +2.63 | 1.39 | 97 |
| ORB frozen 2022-end | 329 | 5.5 | 57.8 [52.4, 63.0] | 50.1 | +0.143 [+0.059, +0.224] | +2.96 | 1.36 | 100 |
| ORB frozen 2022-23 | 155 | 6.5 | 58.1 [50.2, 65.5] | 50.0 | +0.150 [+0.042, +0.256] | +3.24 | 1.38 | 99 |
| ORB frozen 2024-01..2025-06 | 98 | 5.4 | 60.2 [50.3, 69.3] | 51.0 | +0.175 [+0.010, +0.329] | +3.08 | 1.45 | 99 |
| ORB frozen 2025-07..end | 76 | 4.2 | 53.9 [42.8, 64.7] | 49.3 | +0.086 [-0.124, +0.268] | +2.23 | 1.20 | 86 |
| SWEEP orig 2022-01..2025-06 | 431 | 10.3 | 38.1 [33.6, 42.7] | 40.9 | -0.069 [-0.209, +0.068] | +0.03 | 0.89 | 36 |
| SWEEP orig 2022-23 | 265 | 11.0 | 36.2 [30.7, 42.2] | 39.4 | -0.079 [-0.267, +0.123] | -0.03 | 0.88 | 28 |
| SWEEP orig 2024-01..2025-06 | 166 | 9.2 | 41.0 [33.8, 48.6] | 43.2 | -0.053 [-0.247, +0.130] | +0.12 | 0.91 | 55 |
| SWEEP frozen 2022-01..2025-06 | 140 | 3.3 | 57.9 [49.6, 65.7] | 44.4 | +0.296 [+0.051, +0.534] | +5.87 | 1.72 | 100 |
| SWEEP frozen 2022-23 | 92 | 3.8 | 55.4 [45.3, 65.2] | 41.4 | +0.332 [+0.004, +0.665] | +6.78 | 1.76 | 100 |
| SWEEP frozen 2024-01..2025-06 | 48 | 2.7 | 62.5 [48.4, 74.8] | 50.6 | +0.228 [-0.153, +0.550] | +4.13 | 1.63 | 96 |

| rule and span | max lose streak | worst R | maxDD R | <-1.2R | long n meanR | short n meanR | meanR @0.8 | med stop pips |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 6 | -1.05 | 11.0 | 0 | 219 +0.106 | 223 +0.037 | +0.041 | 17.7 |
| ORB orig 2022-23 | 5 | -1.05 | 10.8 | 0 | 104 +0.020 | 100 +0.048 | +0.008 | 21.4 |
| ORB orig 2024-01..2025-06 | 6 | -1.05 | 8.5 | 0 | 71 +0.183 | 61 -0.068 | +0.032 | 15.9 |
| ORB orig 2025-07..end | 3 | -1.04 | 3.9 | 0 | 44 +0.188 | 62 +0.120 | +0.117 | 16.9 |
| ORB frozen 2022-end | 7 | -1.05 | 7.2 | 0 | 159 +0.194 | 170 +0.094 | +0.112 | 17.6 |
| ORB frozen 2022-23 | 4 | -1.04 | 6.1 | 0 | 78 +0.167 | 77 +0.131 | +0.123 | 21.0 |
| ORB frozen 2024-01..2025-06 | 7 | -1.05 | 7.2 | 0 | 52 +0.273 | 46 +0.065 | +0.141 | 16.1 |
| ORB frozen 2025-07..end | 3 | -1.04 | 4.7 | 0 | 29 +0.124 | 47 +0.063 | +0.053 | 17.0 |
| SWEEP orig 2022-01..2025-06 | 14 | -1.07 | 35.2 | 0 | 221 -0.106 | 210 -0.030 | -0.106 | 15.7 |
| SWEEP orig 2022-23 | 14 | -1.07 | 34.8 | 0 | 135 -0.143 | 130 -0.013 | -0.114 | 17.7 |
| SWEEP orig 2024-01..2025-06 | 14 | -1.06 | 22.3 | 0 | 86 -0.047 | 80 -0.059 | -0.095 | 13.0 |
| SWEEP frozen 2022-01..2025-06 | 8 | -1.02 | 8.2 | 0 | 76 +0.195 | 64 +0.417 | +0.270 | 19.0 |
| SWEEP frozen 2022-23 | 5 | -1.02 | 5.6 | 0 | 52 +0.236 | 40 +0.457 | +0.306 | 19.3 |
| SWEEP frozen 2024-01..2025-06 | 8 | -1.02 | 8.2 | 0 | 24 +0.106 | 24 +0.350 | +0.200 | 18.6 |

Per-year mean R (n):

| rule | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| ORB orig | +0.033 (96) | +0.034 (108) | +0.087 (100) | +0.140 (76) | +0.085 (62) |
| ORB frozen | +0.116 (72) | +0.179 (83) | +0.231 (73) | +0.067 (57) | +0.068 (44) |
| SWEEP orig | -0.091 (128) | -0.068 (137) | +0.047 (122) | -0.330 (44) | - |
| SWEEP frozen | +0.430 (51) | +0.211 (41) | +0.469 (34) | -0.359 (14) | - |

### POOLED: 4 new pairs (GBPUSD, USDJPY, AUDUSD, EURJPY)

| rule and span | total n | /month | win % [Wilson95] | break-even % | mean R [joint month boot 95] | meanR @0.8 | random meanR | pair-years >0 |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 1561 | 26.0 | 51.1 [48.6, 53.6] | 51.2 | -0.001 [-0.041, +0.040] | -0.022 | -0.035 | 10/20 |
| ORB orig 2022-23 | 729 | 30.4 | 53.6 [50.0, 57.2] | 51.0 | +0.044 [-0.001, +0.087] | +0.026 | -0.032 | 6/8 |
| ORB orig 2024-01..2025-06 | 439 | 24.4 | 52.4 [47.7, 57.0] | 51.3 | +0.018 [-0.053, +0.091] | -0.004 | -0.035 | 6/8 |
| ORB orig 2025-07..end | 393 | 21.8 | 45.0 [40.2, 50.0] | 51.5 | -0.107 [-0.197, -0.021] | -0.130 | -0.037 | 2/8 |
| ORB frozen 2022-end | 1165 | 19.4 | 52.9 [50.0, 55.7] | 50.9 | +0.034 [-0.020, +0.092] | +0.014 | -0.034 | 10/20 |
| ORB frozen 2022-23 | 543 | 22.6 | 55.1 [50.9, 59.2] | 50.6 | +0.077 [-0.007, +0.152] | +0.059 | -0.033 | 5/8 |
| ORB frozen 2024-01..2025-06 | 344 | 19.1 | 54.1 [48.8, 59.3] | 50.9 | +0.053 [-0.038, +0.153] | +0.031 | -0.038 | 6/8 |
| ORB frozen 2025-07..end | 278 | 15.4 | 47.1 [41.3, 53.0] | 51.4 | -0.072 [-0.201, +0.060] | -0.095 | -0.031 | 1/8 |
| SWEEP orig 2022-end | 2130 | 35.5 | 32.6 [30.6, 34.6] | 36.4 | -0.105 [-0.175, -0.036] | -0.138 | -0.062 | 5/20 |
| SWEEP orig 2022-23 | 968 | 40.3 | 31.6 [28.8, 34.6] | 36.9 | -0.143 [-0.246, -0.031] | -0.172 | -0.054 | 2/8 |
| SWEEP orig 2024-01..2025-06 | 610 | 33.9 | 35.4 [31.7, 39.3] | 35.7 | -0.008 [-0.158, +0.147] | -0.043 | -0.069 | 4/8 |
| SWEEP orig 2025-07..end | 552 | 30.7 | 31.2 [27.4, 35.1] | 36.5 | -0.145 [-0.236, -0.040] | -0.183 | -0.081 | 1/8 |
| SWEEP frozen 2022-end | 726 | 12.1 | 39.1 [35.6, 42.7] | 41.4 | -0.055 [-0.167, +0.062] | -0.078 | -0.054 | 7/20 |
| SWEEP frozen 2022-23 | 366 | 15.2 | 40.2 [35.3, 45.3] | 41.1 | -0.023 [-0.203, +0.169] | -0.045 | -0.046 | 3/8 |
| SWEEP frozen 2024-01..2025-06 | 201 | 11.2 | 41.8 [35.2, 48.7] | 41.1 | +0.015 [-0.174, +0.218] | -0.008 | -0.054 | 3/8 |
| SWEEP frozen 2025-07..end | 159 | 8.8 | 33.3 [26.5, 41.0] | 42.9 | -0.216 [-0.379, -0.032] | -0.242 | -0.073 | 2/8 |
| SWEEP frozen-scaled 2022-end | 637 | 10.6 | 41.4 [37.7, 45.3] | 42.9 | -0.033 [-0.142, +0.089] | -0.054 | -0.047 | 9/20 |
| SWEEP frozen-scaled 2022-23 | 328 | 13.7 | 43.6 [38.3, 49.0] | 41.2 | +0.055 [-0.136, +0.262] | +0.035 | -0.047 | 5/8 |
| SWEEP frozen-scaled 2024-01..2025-06 | 173 | 9.6 | 41.0 [34.0, 48.5] | 44.9 | -0.082 [-0.221, +0.059] | -0.103 | -0.038 | 2/8 |
| SWEEP frozen-scaled 2025-07..end | 136 | 7.6 | 36.8 [29.1, 45.1] | 45.4 | -0.180 [-0.346, -0.001] | -0.205 | -0.073 | 3/8 |

| rule and span | total R | PF(R) | portfolio maxDD R | worst month R | longest losing run (months) | months >0 | worst trade R | <-1.2R | max lose streak (trades) |
|---|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | -2.0 | 1.00 | 54.2 | -9.9 (2024-06) | 8 | 29/60 | -1.04 | 0 | 9 |
| ORB orig 2022-23 | +32.1 | 1.11 | 17.0 | -4.5 (2022-09) | 4 | 13/24 | -1.04 | 0 | 7 |
| ORB orig 2024-01..2025-06 | +8.1 | 1.05 | 22.0 | -9.9 (2024-06) | 4 | 11/18 | -1.04 | 0 | 7 |
| ORB orig 2025-07..end | -42.2 | 0.77 | 53.0 | -9.8 (2025-09) | 8 | 5/18 | -1.04 | 0 | 9 |
| ORB frozen 2022-end | +39.9 | 1.08 | 35.8 | -8.5 (2025-09) | 4 | 31/60 | -1.04 | 0 | 8 |
| ORB frozen 2022-23 | +41.8 | 1.20 | 19.8 | -8.1 (2022-07) | 4 | 13/24 | -1.04 | 0 | 8 |
| ORB frozen 2024-01..2025-06 | +18.3 | 1.14 | 19.7 | -7.5 (2024-06) | 3 | 11/18 | -1.04 | 0 | 8 |
| ORB frozen 2025-07..end | -20.2 | 0.84 | 35.8 | -8.5 (2025-09) | 3 | 7/18 | -1.04 | 0 | 8 |
| SWEEP orig 2022-end | -223.0 | 0.84 | 248.8 | -24.0 (2024-04) | 6 | 20/60 | -1.09 | 0 | 17 |
| SWEEP orig 2022-23 | -138.6 | 0.79 | 162.4 | -23.1 (2023-09) | 6 | 7/24 | -1.08 | 0 | 17 |
| SWEEP orig 2024-01..2025-06 | -4.6 | 0.99 | 50.1 | -24.0 (2024-04) | 3 | 10/18 | -1.08 | 0 | 16 |
| SWEEP orig 2025-07..end | -79.8 | 0.79 | 95.3 | -19.6 (2026-09) | 4 | 3/18 | -1.09 | 0 | 15 |
| SWEEP frozen 2022-end | -39.7 | 0.91 | 72.5 | -13.5 (2022-11) | 9 | 23/60 | -1.03 | 0 | 10 |
| SWEEP frozen 2022-23 | -8.3 | 0.96 | 41.9 | -13.5 (2022-11) | 4 | 11/24 | -1.03 | 0 | 10 |
| SWEEP frozen 2024-01..2025-06 | +3.1 | 1.03 | 16.6 | -6.1 (2024-09) | 4 | 7/18 | -1.02 | 0 | 10 |
| SWEEP frozen 2025-07..end | -34.4 | 0.66 | 38.5 | -8.9 (2026-03) | 5 | 5/18 | -1.02 | 0 | 9 |
| SWEEP frozen-scaled 2022-end | -20.7 | 0.94 | 63.7 | -12.5 (2022-07) | 9 | 23/60 | -1.03 | 0 | 10 |
| SWEEP frozen-scaled 2022-23 | +18.0 | 1.10 | 26.8 | -12.5 (2022-07) | 3 | 11/24 | -1.03 | 0 | 10 |
| SWEEP frozen-scaled 2024-01..2025-06 | -14.2 | 0.85 | 20.2 | -6.3 (2024-09) | 6 | 7/18 | -1.03 | 0 | 10 |
| SWEEP frozen-scaled 2025-07..end | -24.5 | 0.70 | 25.5 | -8.8 (2026-09) | 3 | 5/18 | -1.03 | 0 | 7 |

### POOLED ORB: all five pairs (EURUSD 2022-2025H1 is development data)

| rule and span | total n | /month | win % [Wilson95] | break-even % | mean R [joint month boot 95] | meanR @0.8 | random meanR | pair-years >0 |
|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | 2003 | 33.4 | 51.8 [49.6, 54.0] | 51.0 | +0.015 [-0.016, +0.047] | -0.008 | -0.035 | 15/25 |
| ORB orig 2022-23 | 933 | 38.9 | 53.5 [50.3, 56.7] | 51.0 | +0.042 [+0.005, +0.074] | +0.022 | -0.032 | 8/10 |
| ORB orig 2024-01..2025-06 | 571 | 31.7 | 52.9 [48.8, 57.0] | 51.2 | +0.030 [-0.029, +0.091] | +0.004 | -0.038 | 8/10 |
| ORB orig 2025-07..end | 499 | 27.7 | 47.5 [43.1, 51.9] | 50.6 | -0.053 [-0.125, +0.019] | -0.078 | -0.035 | 4/10 |
| ORB frozen 2022-end | 1494 | 24.9 | 53.9 [51.4, 56.5] | 50.6 | +0.058 [+0.010, +0.105] | +0.036 | -0.036 | 15/25 |
| ORB frozen 2022-23 | 698 | 29.1 | 55.7 [52.0, 59.4] | 50.4 | +0.093 [+0.027, +0.146] | +0.073 | -0.033 | 7/10 |
| ORB frozen 2024-01..2025-06 | 442 | 24.6 | 55.4 [50.8, 60.0] | 50.8 | +0.080 [+0.001, +0.168] | +0.056 | -0.041 | 8/10 |
| ORB frozen 2025-07..end | 354 | 19.7 | 48.6 [43.4, 53.8] | 50.8 | -0.038 [-0.159, +0.080] | -0.063 | -0.030 | 3/10 |

| rule and span | total R | PF(R) | portfolio maxDD R | worst month R | longest losing run (months) | months >0 | worst trade R | <-1.2R | max lose streak (trades) |
|---|---|---|---|---|---|---|---|---|---|
| ORB orig 2022-end | +29.4 | 1.04 | 43.4 | -9.0 (2025-09) | 8 | 32/60 | -1.05 | 0 | 13 |
| ORB orig 2022-23 | +39.0 | 1.10 | 13.8 | -6.5 (2022-09) | 2 | 15/24 | -1.05 | 0 | 9 |
| ORB orig 2024-01..2025-06 | +17.0 | 1.07 | 20.9 | -9.0 (2024-06) | 4 | 11/18 | -1.05 | 0 | 10 |
| ORB orig 2025-07..end | -26.5 | 0.88 | 43.4 | -9.0 (2025-09) | 8 | 6/18 | -1.04 | 0 | 13 |
| ORB frozen 2022-end | +86.8 | 1.14 | 37.4 | -11.3 (2025-08) | 3 | 37/60 | -1.05 | 0 | 8 |
| ORB frozen 2022-23 | +65.0 | 1.24 | 17.2 | -8.1 (2022-07) | 1 | 18/24 | -1.04 | 0 | 6 |
| ORB frozen 2024-01..2025-06 | +35.4 | 1.21 | 12.6 | -7.1 (2024-02) | 1 | 13/18 | -1.05 | 0 | 8 |
| ORB frozen 2025-07..end | -13.6 | 0.91 | 37.4 | -11.3 (2025-08) | 3 | 6/18 | -1.04 | 0 | 8 |

### Correlation of monthly total R between pairs (2022-end)

ORB orig, 58 months, mean off-diagonal -0.07

|  | EURUSD | GBPUSD | USDJPY | AUDUSD | EURJPY |
|---|---|---|---|---|---|
| EURUSD | +1.00 | -0.11 | +0.04 | -0.06 | -0.17 |
| GBPUSD | -0.11 | +1.00 | -0.09 | -0.06 | -0.22 |
| USDJPY | +0.04 | -0.09 | +1.00 | -0.01 | -0.04 |
| AUDUSD | -0.06 | -0.06 | -0.01 | +1.00 | +0.03 |
| EURJPY | -0.17 | -0.22 | -0.04 | +0.03 | +1.00 |

ORB frozen, 57 months, mean off-diagonal +0.03

|  | EURUSD | GBPUSD | USDJPY | AUDUSD | EURJPY |
|---|---|---|---|---|---|
| EURUSD | +1.00 | -0.01 | +0.13 | -0.06 | -0.00 |
| GBPUSD | -0.01 | +1.00 | +0.16 | +0.05 | -0.07 |
| USDJPY | +0.13 | +0.16 | +1.00 | +0.05 | +0.03 |
| AUDUSD | -0.06 | +0.05 | +0.05 | +1.00 | +0.05 |
| EURJPY | -0.00 | -0.07 | +0.03 | +0.05 | +1.00 |

SWEEP orig, 58 months, mean off-diagonal +0.07

|  | GBPUSD | USDJPY | AUDUSD | EURJPY |
|---|---|---|---|---|
| GBPUSD | +1.00 | +0.04 | +0.06 | +0.26 |
| USDJPY | +0.04 | +1.00 | -0.13 | +0.07 |
| AUDUSD | +0.06 | -0.13 | +1.00 | +0.13 |
| EURJPY | +0.26 | +0.07 | +0.13 | +1.00 |

SWEEP frozen, 57 months, mean off-diagonal +0.06

|  | GBPUSD | USDJPY | AUDUSD | EURJPY |
|---|---|---|---|---|
| GBPUSD | +1.00 | -0.05 | +0.26 | +0.05 |
| USDJPY | -0.05 | +1.00 | +0.03 | +0.04 |
| AUDUSD | +0.26 | +0.03 | +1.00 | +0.01 |
| EURJPY | +0.05 | +0.04 | +0.01 | +1.00 |

SWEEP frozen-scaled, 57 months, mean off-diagonal +0.07

|  | GBPUSD | USDJPY | AUDUSD | EURJPY |
|---|---|---|---|---|
| GBPUSD | +1.00 | -0.10 | +0.10 | +0.11 |
| USDJPY | -0.10 | +1.00 | +0.28 | -0.06 |
| AUDUSD | +0.10 | +0.28 | +1.00 | +0.09 |
| EURJPY | +0.11 | -0.06 | +0.09 | +1.00 |
