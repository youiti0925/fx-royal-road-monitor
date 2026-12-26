# DESIGN: learned confluence (Track A) and swing portfolio (Track B)

Written 2026-12-23, before any model, label or return of this study was computed. Everything here is frozen; a change needs a ledger row stating why and whether results had been seen (section 7).

Question: every single ground failed out of sample, and filters picked by eye collapsed. **Do many weak grounds, weighted by a model that only ever learns from the past, give an edge after cost?** A "no" is a valid result.

## 0. What is already known, and what is not clean

- **Development is not virgin.** 2022-23 was used by many earlier studies on USDJPY, EURUSD, GBPUSD, AUDUSD, EURJPY. GBPJPY and AUDJPY 2022-26 were opened once as a holdout for a range-breakout rule. The gotobi window was read on USDJPY, EURJPY, GBPJPY for 2015-21.
- **Parts of the locked period 2024-26 were also seen**, in studies of other rules on these pairs. The final test is one-shot for *this* study, not untouched data. Only fills after 2026-12-23 are fully new. Every report must say so.
- **The gotobi effect is known on all of 2015-23.** Its features are therefore not a discovery. Gate A8 requires the result to survive without that window.
- The feature list was written by someone who had read the earlier reports. Walk-forward does not remove that bias.
- Looked at while designing: bar counts, gaps and spreads for 2015-23. No returns, labels or signals.

## 1. Data and loader

M1 bid/ask, UTC, stamped at bar open. Pip 0.01 for JPY pairs, else 0.0001.

| Pairs | 2015-21 | 2022-26 |
|---|---|---|
| USDJPY EURUSD GBPUSD AUDUSD EURJPY | `data/ohlc/fxcm_m1_old/` | `data/ohlc/fxcm_m1/` |
| GBPJPY AUDJPY | `data/ohlc/fxcm_m1_old/` | `data/ohlc/fxcm_m1_holdout/` |

EURGBP, NZDUSD, USDCAD, USDCHF stay closed: the loader has a whitelist of the 7 pairs and raises otherwise.

**The lock cannot rely on file names. All seven `_2023` files contain about 5,300 rows dated 2024-01-01 to 2024-01-05.** Loader order:
1. Development mode lists files with year <= 2023 only.
2. On the raw `DateTime` string, drop rows with year >= 2024 before converting any price; then `assert t.max() < 2024-01-01`. Assert again on every cache file read.
3. Do not cut by the file's own year: some 2018 and 2019 files hold the first days of the next year, which the next file lacks. Concatenate, sort, drop duplicate timestamps (keep first).
4. Crossed quotes exist (up to about 15,700 bars in one pair-year): set ask = max(ask, bid) for O/H/L/C. Drop NaN and inconsistent OHLC rows. Drop Friday 17:00 to Sunday 17:00 New York.
5. Never forward-fill M1 bars.
6. Final mode needs `CONFLUENCE_FINAL=1` **and** a `FREEZE.json` (section 6). Otherwise raise.

Use int64 epoch minutes for all time arithmetic (pandas 3 changes datetime units). DST through `zoneinfo`.

Median spread falls from 2015-17 to 2018-21 and rises again in 2022-23 (USDJPY 0.3, 0.2, 0.5). Raw spread would act as a year label, so it enters only in normalised form.

**Packages**: system Python has numpy and pandas only. Set up once (the folder is git-ignored):
```
cd /home/user/fx-royal-road-monitor/research_pdca/confluence && uv venv .venv --python /usr/local/bin/python3
uv pip install --python .venv/bin/python numpy pandas scipy==1.18.1 scikit-learn==1.10.0 lightgbm==4.7.0 numba==0.68.1 pyarrow==27.0.0
```
Installed and imported successfully on this machine. Seed 20261223 everywhere, LightGBM `deterministic=True, force_row_wise=True`.

**Bars** (built from M1 bid; mid for returns): M15, H1 on UTC; H4 and D1 anchored at 17:00 New York. D1 needs >= 720 minutes. A bar may be used at time t only if its scheduled close <= t.

## 2. Track A: trades and labels

- **Decision times** t: every 30 minutes, 00:00 to 16:00 UTC (33 per day), Monday to Friday. Skip a pair-slot if fewer than 20 of the previous 30 M1 bars exist. Skip 24 Dec to 1 Jan. First usable row 2015-07-01 (warm-up).
- **Information**: only M1 bars opened at or before t - 1 min.
- **Entry: open of the first M1 bar at or after t + 1 min**, dropped if none by t + 5. This one-minute delay is the headline because the gotobi rule lost half its profit when one minute late. Long at AskOpen, short at BidOpen.
- **Unit** U = 0.25 x ATR(14) of completed D1 bars.
- **Shapes** (target : stop): `S10` 1.0U : 1.0U, `S15` 1.5U : 1.0U, `S07` 0.7U : 1.0U. R = 1.0U.
- **Path**: from the entry bar on. Long exits on bid, short on ask. Stop filled at the worse of stop and bar open. Target filled at the target exactly, never better. Same minute = stop.
- **Time exit**: open of the first bar at or after min(entry + 8 h, 16:30 New York). If the next bar is more than 60 minutes away, use the last close before the gap.
- **Net** = pips - c, c = 0.3 (headline), 0.8, 1.5. Spread is already in the fills.
- **Label** y = 1 if net at c = 0.3 is above 0. Store pips, R, exit time, exit reason, entry and exit spread, and the same trade entered one further minute late.

About 540,000 pair-slots, so about 1.1 million rows with both sides.

Label checks before modelling: second implementation in plain Python agrees on 2,000 random rows; average gross result at mid over both sides is near zero.

## 3. Track A: features

One row per pair, slot and side. **Directional features (marked d) are multiplied by side (+1 long, -1 short)**, so one pooled model learns "with me / against me". Prices are converted to distance / U or distance / ATR of the timeframe, clipped to +-10. Missing stays NaN for boosting; for logistic, 0 after standardising plus one missing flag per block.

| Block | Features |
|---|---|
| Swing trend (d) | For H1, H4, D1: state (+1 if the last two confirmed highs and the last two lows both rise, -1 if both fall, else 0; back to 0 once a close breaks the last confirmed low/high); direction of current leg; leg length / ATR; bars since last confirmed pivot (not d). Plus sum of the 3 states |
| Swing levels (d) | For H1, H4, D1: distance to last confirmed swing high and low; distance to nearest of the last 6 highs above and lows below, seen as room ahead and support behind |
| Known levels (d) | Distance to previous day high, low, close; previous week high, low; today's open (17:00 NY); this week's open; flags: previous day high/low already broken today |
| Round numbers | Distance to nearest 50- and 100-pip figure ahead and behind (d by ordering); within 5 pips flag |
| Session (d) | Asia range (00:00-07:00 UTC, only once finished; before that the range so far, with a flag); width / ATR D1; position in range; state above/inside/below; minutes since first break; London first-hour range, same items; day's range so far / ATR D1 |
| Moving averages (d) | Position and 5-bar slope for M15 SMA20, 75; H1 SMA20, 75; H4 SMA20, 75; D1 SMA20, 100; count of the 8 on my side |
| Oscillators (d) | RSI(14) - 50 on M15, H1, H4, D1; Bollinger(20) z on M15, H1, H4 |
| Candle (d) | Last completed M15, H1, H4: body / range, close location, upper minus lower wick; range / ATR (not d); engulfing sign on H1 |
| Returns (d) | 5, 15, 30 min; 1, 2, 4, 8 h; 1, 3, 5, 10, 20, 60 days, each / (U x sqrt(horizon in days)) |
| Volatility | ATR D1 percentile in the past 250 days; last-hour M1 realised volatility over its same-slot mean of the past 20 days; H1 ATR / D1 ATR; Bollinger width percentile |
| Cost | Median spread of last 15 min / U; same over its same-slot median of the past 20 days |
| Cross-pair (d) | Strength of each currency over 30 min, 2 h, 1 day, 5 days = mean U-scaled return of its pairs, signed. Features: base minus quote strength **excluding this pair**; dollar and yen strength signed by my exposure; own return minus the return implied by the other pairs (who leads, who lags) over 15 min and 1 h; share of the other 6 pairs' H4 states agreeing |
| Clock | Slot, weekday, minutes to/since Tokyo 09:55, ECB 14:15 Frankfurt, London 16:00; London and New York local hour; gotobi flag; last business day of month; yen exposure (+1 buying yen, -1 selling, 0); dollar exposure; pair; gotobi x yen exposure; slot block (4 h) x yen and dollar exposure |

- **Zigzag**: on bar highs/lows, a pivot is confirmed at the **close** of the bar that has reversed at least k x ATR(14) from the extreme (k = 2.0 on H1 and H4, 1.5 on D1). It is usable from that close, never from the extreme's own time.
- Gotobi days: 5, 10, 15, 20, 25, min(30, last day) and last day; weekends move to the previous weekday. Tokyo has no DST.
- Another pair's price must be at most 5 minutes old, else NaN.
- No year, date, raw price or raw spread as a feature. **No event features**: the event file starts in 2024-03.
- Feature list is fixed. None is dropped or added after seeing results; importance tables are descriptive.

## 4. Track A: learning

**Two models x three shapes = six cells. These are all the primary tests of Track A.**

- `LOG`: L2 logistic. Winsorise at training 0.5 / 99.5%, standardise on training. C from {0.0003, 0.003, 0.03}.
- `GBM`: LightGBM binary, learning rate 0.03, 15 leaves, min 2,000 rows per leaf, feature fraction 0.5, bagging 0.5 every tree, L2 50, trees from {100, 300}.
- Row weight = 1 / number of same-pair slots whose holding times overlap this one, so overlapping trades do not count as separate evidence.

**Walk-forward.** For each test year Y = 2018 ... 2023, using rows before Y only:
1. Purge: drop training rows whose latest possible exit falls within 5 trading days before the test start. The same purge applies to inner splits.
2. Inner forward predictions for years Y-2 and Y-1, each from a model trained only on earlier rows.
3. Pick C or tree count by weighted log loss on those inner predictions.
4. Calibrate: two-parameter Platt scaling on those inner predictions.
5. **Score** edge = p - p_be, with p_be = (1 + 0.8/U) / (1 + T), U in pips and T the target in U. (Time exits make this approximate; it is a ranking rule, not the reported break-even.)
6. **Threshold**: from the inner predictions, cut at the top 10, 5, 2, 1 or 0.5% of edge. Simulate trading (step 8). Choose the cut with the highest day-clustered t at c = 0.8, needing >= 100 trades per inner year. **If no cut has a positive mean, do not trade year Y.** Store the cut as an edge value.
7. Refit on all purged rows before Y, apply calibration and cut to Y unchanged.
8. **Trading**: at each slot take rows with edge above the cut, highest first; one position per pair, at most 3 open, at most 2 with the same currency on the same side; never both sides of a pair. No new entry in a pair until its last trade has closed.

**Report per cell**: trades, win / break-even, mean net pips and R, at 0.3 / 0.8 / 1.5; t; year, pair, side, hour tables; largest drawdown; worst trade; AUC, log loss against a constant; how many years were not traded.
- Reported break-even = average loss / (average win + average loss), from actual net results.
- t = mean / clustered standard error, **the smaller of clustering by trading day and by week, pooled over pairs**.

**Confidence buckets** (all test rows, and traded rows): calibrated p below 45, 45-50, 50-55, 55-60, 60-65, 65-70, 70+. For each: rows, distinct days, predicted p, actual win, break-even, mean net at 0.3 and 0.8, 95% interval from resampling weeks (2,000). Also the top 5% by edge whether or not the year was traded. Buckets with fewer than 100 trades on 50 days are printed as "too few". Buckets are descriptive: a good bucket cannot become a rule on this data.

**Controls, same pipeline throughout**
- `TIME`: Clock block only.
- `SHUF`: training labels moved in whole weeks (one week permutation for all pairs, sides and shapes; same weekday and slot), scored on true test outcomes. 20 repeats for S10, both models, plus 20 for any cell that passes the other gates. Time-of-day patterns and drift survive this shuffle, so "zero" is defined in L4.
- `BASE`: for each traded row, the mean net of all candidate rows of the same pair, slot and year (both sides).

## 5. Track B: swing portfolio

Daily signals at 17:00 New York close; **executed at the first bar at or after 20:00 New York**, avoiding the wide rollover spread. H4 rule: executed at the first bar 5 minutes after the H4 close, or 20:00 if that close is 17:00. Long at ask, short at bid. No parameter is fitted or varied.

| ID | Rule on each of the 7 pairs | Mechanism |
|---|---|---|
| B1 | Sign of 63-day return, checked weekly (Friday close) | Time-series momentum: slow reaction to news |
| B2 | Sign of 252-day return, weekly | Same, slow horizon; overlaps with interest differentials |
| B3 | Break of 20-day high/low by close; exit on 10-day opposite extreme | Channel breakout |
| B4 | Break of 55-day high/low; exit on 20-day opposite extreme | Channel breakout, slow |
| B5 | Close above SMA100 and RSI(3) < 20: long; below and > 80: short. Exit when RSI(3) crosses 50, after 10 days, or at 2.5 ATR stop | Pullback in a trend: paid for providing liquidity |
| B6 | 5-day return beyond 1.5 standard deviations (60-day): opposite side for 3 days | Short-term reversal |
| B7 | Rank USD EUR GBP AUD JPY by 63-day strength; pair position = (rank of base - rank of quote) / 4, weekly | Cross-sectional momentum |
| B8 | H4 close beyond the 30-bar high/low in the direction of D1 close vs SMA50; exit 3 ATR(H4) trailing from best close | Swing entry with the larger trend |

- **Volatility scaling** for all: notional so that expected daily volatility is 0.5% of equity (EWMA, half-life 33 days), at most 3x equity per pair. Resize only if the target moves more than 20%.
- Rule return = mean over 7 pairs. **`B-ALL` = the 8 rules, each scaled to 10% yearly volatility by its own trailing 252-day figure up to the day before, scale at most 3x, then averaged.** Rules without 252 days of history wait.
- Stops: checked on M1 bid/ask, same fill rule as Track A.
- Extra cost half per side: 0.15 / 0.4 / 0.75 pip, on every change of position.
- **Financing**, charged per calendar night held at 17:00 New York on notional: side x (base rate - quote rate) - **1.0% a year broker margin on both sides**. Rates, year averages in %, written from memory and **to be checked against central-bank data before the run** (save as `rates.csv` with source):

| | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|---|---|
| USD | 0.1 | 0.4 | 1.0 | 1.8 | 2.2 | 0.4 | 0.1 | 1.7 | 5.0 |
| EUR | -0.2 | -0.4 | -0.4 | -0.4 | -0.4 | -0.5 | -0.5 | 0.1 | 3.3 |
| JPY | 0.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| GBP | 0.5 | 0.4 | 0.3 | 0.6 | 0.8 | 0.2 | 0.1 | 1.5 | 4.7 |
| AUD | 2.1 | 1.7 | 1.5 | 1.5 | 1.2 | 0.3 | 0.1 | 1.3 | 3.9 |

  The rates are a cost only, never a signal. Also run `NO-CREDIT` (interest received set to zero, interest paid and margin kept) and a 2.0% margin. Real swap rates of the owner's broker are unknown.
- **Scored on 2018-23.** 2016-17 is warm-up for scaling and is printed separately, outside every gate.
- Report: yearly return, volatility, Sharpe, drawdown, weekly t (Newey-West, 4 lags), and per closed position win / break-even / mean net. Trend rules normally win under half the time; say so rather than reshape them.
- Controls: `HOLD` (average of always-long and always-short, which equals cost); `SHUF-B` (position series shifted in time by a random 26 to 260 weeks, wrapping, 500 repeats; same turnover and holding).

**Only `B-ALL` can be promoted.** Single rules are described with a threshold of |t| 2.73 (8 tests) and cannot go to the final test alone.

## 6. Pass gates

Multiplicity: 5% two-sided, half per track. Track A has 6 cells: needs t 2.87; **raised to 3.0** for the many earlier studies on this data. Track B has 1 primary test: 2.24.

**Track A, development walk-forward 2018-23 pooled. All must hold for a cell:**

| | Gate |
|---|---|
| A1 | Mean net above 0 at 0.8 pip, in pips and in R |
| A2 | t >= 3.0 at 0.3 pip (smaller of day and week clustering) |
| A3 | Positive total at 0.3 in at least 5 of 6 years; an untraded year counts as not positive |
| A4 | At least 600 trades on at least 300 days |
| A5 | Win rate at least 3 points above break-even |
| A6 | Beats `TIME` of the same cell: daily net R difference t >= 2.0. Beats `BASE` on mean net. Beats all 20 `SHUF` runs on mean net R |
| A7 | Positive in at least 4 of 7 pairs; no pair gives more than half of the total |
| A8 | Mean at 0.3 stays above 0 after each of: removing the 5 best days; removing yen-pair trades entered 09:30-12:00 JST on gotobi days; entering one further minute late |
| A9 | All leakage tests pass |

If several cells pass, take the highest t; within 0.2, prefer LOG, then S10. Exactly one goes forward.

**Track B, `B-ALL` 2018-23. All must hold:** GB1 net above 0 at 0.8 pip with financing, and above 0 under `NO-CREDIT`; GB2 weekly t >= 2.24 at 0.3; GB3 at least 4 of 6 years positive; GB4 above the 95th percentile of `SHUF-B`; GB5 no single rule or pair gives more than half of the profit, and still positive without the 5 best weeks; GB6 at least 300 closed positions; GB7 leakage tests pass.

**Owner target**, reported separately and never a substitute for the gates: win >= 70%, at least 5 points above break-even, mean net above 0 at 0.8, on at least 200 trades. For S07 the break-even is already near 59% before cost, so 70% there means about 11 points of real skill.

**Final test, 2024-01-01 to 2026-12-18, one run**
- **A track that fails development does not open 2024-26.** No near-miss, no "just to look".
- Before opening, write `FREEZE.json`: chosen cell, SHA-256 of all code, of this file and of `rates.csv` (extended to 2026), development numbers, time. The final script refuses to run without it, if a hash differs, or if its output exists.
- Same procedure as development: test years 2024, 2025, 2026, refitting each January on earlier rows. Nothing re-chosen by hand. 2026 has a hole from about 2026-05-04 to 2026-08-07; it is never filled.
- **PASS** = all of: mean net above 0 at 0.8 pip; t >= 2.24 (A: day/week clustered; B: weekly), valid for one candidate per track; positive in at least 2 of 3 years; A: at least 250 trades, B: at least 120 closed positions; win rate above break-even (A: by 3 points); mean above `TIME` and `BASE` (A) or above the 90th percentile of `SHUF-B` (B).
- **INCONCLUSIVE** = positive at 0.8 but short of t or count. **FAIL** = everything else. After any outcome: no variant on this data.
- PASS means "start on a demo account", not "trade it".

**What these gates can detect.** Track A with 3,000 near-independent trades needs about +0.055R per trade for t = 3; with 600 trades about +0.12R. Track B needs a yearly Sharpe of about 0.9 over 6 years and 1.3 over 3. Published currency trend portfolios are usually below that, so Track B will probably end as "not proven" even if it has some value. That must be written as "not proven", not "does not work".

## 7. Experiment ledger

`research_pdca/confluence/LEDGER.csv`, append only, one row per run that prints any performance number, failed and aborted runs included:
`id, time_utc, script, git_or_sha, track, cell, purpose (primary/control/diagnostic/bugfix), data_from, data_to, n, win, breakeven, net03, net08, net15, t, gates_passed, results_seen_before (y/n), note`

- Primary tests: A 6, B 1. Any extra cell, feature set, shape or rule adds to the count, raises the threshold by Bonferroni, and cannot be the frozen candidate.
- A bug found after results are seen: fix, keep both sets of numbers, rerun every cell.
- First rows: `E0` design-time data-quality check, 2015-23. The first version parsed the 2023 files whole, so locked rows of 2024-01-01 to 05 were read into memory; its assertion stopped it before any output. A second script then read timestamps only. Nothing but the count and time range of those rows was seen.

## 8. Leakage tests (run before any performance is printed)

| | Test | Pass |
|---|---|---|
| L1 | **Truncate**: 40 random cut times per pair; delete all M1 data from the cut on, for all pairs; rebuild features for the last 5 slots | Equal to the full build within 1e-6, NaN pattern included |
| L2 | **Scramble**: same cuts; replace later data with random prices | Same as L1. Track B positions also |
| L3 | **Shift**: features one M1 bar older, then one slot (30 min) older, labels unchanged | With one M1 bar, (AUC - 0.5) must keep at least half its value, if AUC is above 0.51. A collapse means a timing leak: stop and find it |
| L4 | **Shuffled labels**: `SHUF` | Mean over 20 of AUC computed within pair x slot x side is 0.49-0.51; mean net minus `BASE` is within 2 standard errors of zero |
| L5 | **Purge**: for every fold | Latest possible exit of training rows < test start - 5 trading days; scaler, winsor limits, calibration and cut stored with their last data time, all before test start |
| L6 | **Random walk**: M1 returns with random signs per day block, real spread | Pipeline finds no edge: t below 2 in at least 9 of 10 runs |
| L7 | **Planted edge**: on the L6 data add a drift worth +0.15R after one known feature state | Pipeline finds it (t > 3). Otherwise a "no edge" verdict means nothing |
| L8 | **Lock**: maximum timestamp of every cache | Below 2024-01-01 |

Warning sign: AUC above 0.56 or win rate 10 points above break-even on development. Treat it as a leak until a second implementation agrees.

## 9. Build plan

All in `research_pdca/confluence/code/`; caches in `out/cache/` as float32 parquet (git-ignored).

| Script | Does | Expected |
|---|---|---|
| `cload.py` | Loader, lock, bars, gotobi calendar | library |
| `labels.py PAIR` | numba path labels, 3 shapes, both sides, extra-minute entry | under 1 min per pair |
| `feats.py PAIR` | Single-pair features, then `cross.py` for cross-pair | 1-2 min per pair |
| `leak.py` | L1-L3, L5, L8 | background |
| `wf.py --model --shape --control` | Walk-forward, saves predictions and trades | background, 1 process per shape, 1 thread each |
| `swing.py` | Track B and controls | about 1 min |
| `report.py` | All tables and gates from saved trades only; writes ledger rows | under 1 min |
| `final.py` | Section 6 final run | once |

At most 3 processes. Time one fold first. If the 20 shuffles would exceed 3 hours, use 10; decide from timing only, before seeing results, and log it (gate A6 then reads "all 10").

Order: loader, labels, features, L1/L2/L8, L6/L7, then `SHUF` and `TIME`, and the real cells **last**. An independent agent then recomputes the trades of the best cell and `B-ALL` from this text without reading the code.

The report for the owner is in plain Japanese, always shows win rate beside break-even and mean net pips, and states the outcome of every cell, not only the best.
