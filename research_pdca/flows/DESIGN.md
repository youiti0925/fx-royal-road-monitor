# DESIGN: flow-driven short trades

Written 2026-12-23, before any of these tests was run. The designer opened no price file; only existing docs, code and result tables in the repo were read.

**Number of tests: 22** (T01-T22; limit 24). One fixed parameter set each. Twins, controls and placebos are diagnostics: they can never be promoted.

## 0. Read first

- **What to expect.** No source supports a 70% win rate with small losses at real costs. Reported figures cluster at 51-63%. A plausible success here is 57-63% wins against a 40-46% break-even. A result near 70% should first be treated as a possible bug or a near-target effect.
- **Win rate above break-even is the same statement as mean net pips above 0.** It is not a separate piece of evidence.
- **Already seen, so not new evidence:**

| Tests | What was seen before (`research_pdca/fix/out/audit.txt`, `crosses.txt`) |
|---|---|
| T01 | EURJPY gotobi 2022-26, no stop: n=348, 57.5% vs BE 44.7%, +4.58 pips |
| T03, T04 | USDJPY pooled 2015-26: month end (day > 26) 61.7% vs 40.2%, +5.43; other gotobi 56.8% vs 46.5%, +2.77 |
| T06 | Neighbour 09:55->10:55 pooled 2015-26: +2.43 pips |
| T02-T04, T06-T08 | The parent rule's result, stops and yearly totals on USDJPY, both periods |
| T05 | Parent (T01) on EURJPY 2022-26; the month-end split itself was not printed |

- USDJPY 2015-21 is therefore **not a clean confirmation set** for T02, T03, T04 and T06. See section 6.
- Not included on purpose: gotobi short to 15:00 (neighbour 14:55 already seen; drawdown 628 pips), +2-5 pip target scalps (near target), "non-Friday gotobi" and "skip the 5th" (day picked after looking), EURUSD session seasonality and all-day fixes (move about equal to cost, or already failed), FOMC drift (about 40 events), equity-hedge direction (no index data), late-month 23rd-end legs (trend-contaminated).

## 1. Common rules (all tests)

**Data.** Discovery: `data/ohlc/fxcm_m1/`, 2022-01-03 to the last full day in 2026. Do not open `fxcm_m1_old/` or `fxcm_m1_holdout/`. Timestamps are UTC bar starts. Drop duplicate timestamps, sort, and raise ask to bid where quotes are crossed. Known holes: weeks of 2023-07-03, 2024-08-26, 2024-12-16 to 2025-01-06, and most of 2025-06-23. Never fill them.

**Clock.** Build local times with zone names (`Asia/Tokyo`, `America/New_York`, `Europe/London`) and convert per date. No fixed UTC offsets for NY or London.

**Prices.** "Mid at HH:MM" = (BidOpen+AskOpen)/2 of the bar stamped HH:MM. A decision at time t may use only opens stamped <= t and bars that ended by t.

**Fills.**
- Market buy at AskOpen, market sell at BidOpen, of the bar at the stated minute.
- If that bar is missing, use the next one within 2 min (entry) or 5 min (time exit); otherwise drop the day and count it.
- A short is closed on the ask, a long on the bid, for stops, targets and time exits.
- Stop: checked from the entry bar on. Fill at the stop, or at the bar open if it opened beyond it. Target: fill at the target exactly, never better.
- Stop and target in the same bar: count it as the stop.
- Stop checks end before the time-exit bar; the time exit fills at that bar's open.

**Cost.** The bid/ask spread is in the fills. Subtract 0.3 pip per round trip (headline); also show 0.8 and 1.5. Pip = 0.01 for JPY pairs, 0.0001 otherwise. Swap is not modelled; only T11 crosses 17:00 NY (long USDJPY).

**Stops.** The stop version is the test. "Twin" = the same trades without a stop, printed beside it for tests with a pure time exit only. The 30-pip stop is a disaster cap taken from the earlier information-only table, not to be tuned.

**One trade** at most per pair, per test, per day (per week for the Monday gap).

## 2. Calendars

- **CAL_W** (registered rule, unchanged): 5, 10, 15, 20, 25, min(30, last day) and last day of month; Saturday/Sunday moves to the previous weekday. Japanese holidays ignored. Used by T01 only. Code: `gotobi()` in `research_pdca/fix/code/fix.py`.
- **TBD** (Tokyo business day): weekday, not in the holiday list below, not 31 Dec, 1, 2 or 3 Jan.
- **CAL_H**: same dates as CAL_W, but each moves back to the previous TBD. Reason: banks set no customer fix on a holiday, so there is no flow.
- **ME_T**: last TBD of the month. **G_X** = CAL_H minus ME_T (the 30th of a 31-day month stays in G_X unless it is the last TBD).
- **ORD_T**: every TBD not in CAL_H (ordinary day). In 2022-01 to 2026-12-18 the calendar gives 379 CAL_H days, 59 ME_T days and 833 ORD_T days, before data holes.
- **ME_L**: last London business day of the month = last weekday, except 2024-03-29 -> 03-28 and 2026-08-31 -> 08-28. (Confirm period: 2015-08-31 -> 08-28, 2018-03-30 -> 03-29, 2020-08-31 -> 08-28, 2021-05-31 -> 05-28.) 31 December counts.
- The last month counts as having a month end only if its last business day is in the data.

Japanese weekday holidays (from `jpholiday`, identical in the `holidays` package):

```
2015 01-01 01-12 02-11 04-29 05-04 05-05 05-06 07-20 09-21 09-22 09-23 10-12 11-03 11-23 12-23
2016 01-01 01-11 02-11 03-21 04-29 05-03 05-04 05-05 07-18 08-11 09-19 09-22 10-10 11-03 11-23 12-23
2017 01-02 01-09 03-20 05-03 05-04 05-05 07-17 08-11 09-18 10-09 11-03 11-23
2018 01-01 01-08 02-12 03-21 04-30 05-03 05-04 07-16 09-17 09-24 10-08 11-23 12-24
2019 01-01 01-14 02-11 03-21 04-29 04-30 05-01 05-02 05-03 05-06 07-15 08-12 09-16 09-23 10-14 10-22 11-04
2020 01-01 01-13 02-11 02-24 03-20 04-29 05-04 05-05 05-06 07-23 07-24 08-10 09-21 09-22 11-03 11-23
2021 01-01 01-11 02-11 02-23 04-29 05-03 05-04 05-05 07-22 07-23 08-09 09-20 09-23 11-03 11-23
2022 01-10 02-11 02-23 03-21 04-29 05-03 05-04 05-05 07-18 08-11 09-19 09-23 10-10 11-03 11-23
2023 01-02 01-09 02-23 03-21 05-03 05-04 05-05 07-17 08-11 09-18 10-09 11-03 11-23
2024 01-01 01-08 02-12 02-23 03-20 04-29 05-03 05-06 07-15 08-12 09-16 09-23 10-14 11-04
2025 01-01 01-13 02-11 02-24 03-20 04-29 05-05 05-06 07-21 08-11 09-15 09-23 10-13 11-03 11-24
2026 01-01 01-12 02-11 02-23 03-20 04-29 05-04 05-05 05-06 07-20 08-11 09-21 09-22 09-23 10-12 11-03 11-23
```

## 3. Tests

### A. Tokyo 09:55 fix (times JST)

Mechanism: importers' dollar and euro buying is filled into the 09:55 fix. When it ends, the demand disappears and pre-hedged banks unwind. So: sell after, buy before.

| ID | Pair | Days | Side, entry -> exit | Extra condition | Stop | Twin | Control |
|---|---|---|---|---|---|---|---|
| T01 | EURJPY | CAL_W | Sell 09:55 -> 11:55 | none | 30 pips | yes | weekdays not in CAL_W |
| T02 | USDJPY | CAL_H | Sell 09:55 -> 11:55 | none | 30 | yes | ORD_T |
| T03 | USDJPY | ME_T | Sell 09:55 -> 11:55 | none | 30 | yes | ORD_T; also vs T04 |
| T04 | USDJPY | G_X | Sell 09:55 -> 11:55 | none | 30 | yes | ORD_T |
| T05 | EURJPY | ME_T | Sell 09:55 -> 11:55 | none | 30 | yes | ORD_T; also EURJPY G_X |
| T06 | USDJPY | CAL_H | Sell 09:55 -> 10:30 | none | 30 | yes | ORD_T, same window |
| T07 | USDJPY | CAL_H | Sell 09:55 -> 11:55 | DOWN (below) | 30 | yes | ORD_T with DOWN; also CAL_H without DOWN |
| T08 | USDJPY | CAL_H | Sell 09:55 -> 11:55 | RISE (below) | 30 | yes | ORD_T with RISE; also CAL_H without RISE |
| T09 | EURJPY | CAL_H | Sell 09:55 -> 11:55 | RISE | 30 | yes | ORD_T with RISE; also CAL_H without RISE |
| T10 | USDJPY | Fridays in ORD_T | Sell 09:55 -> 11:55 | none | 30 | yes | Mon-Thu in ORD_T |
| T11 | USDJPY | CAL_H | Buy 03:00 -> 09:55 | none | 30 | yes | ORD_T, same window |

- **DOWN**: SMA25 < SMA75 of daily closes. Daily close = mid close of the last bar before 17:00 NY. Use the latest NY day already closed at 09:55 JST. No trade until 75 closes exist (about mid-April 2022). Count a daily close only if that NY day has at least 600 bars.
- **RISE**: mid at 09:54 minus mid at 09:00 >= 5.0 pips (same number for both pairs). Drop the day if either bar is missing.
- T07-T09 answer "does the filter add anything?" Report (kept days minus removed days), not just the kept days. A better mean that comes with lower total pips per year is not an improvement; show both.
- T11: 03:00 JST can be a Monday before the market opens. Then there is no bar and the day drops out. Report the entry spread distribution.
- T01-T09 share most of their trades. They are not independent confirmations of each other.

### B. Month-end London 16:00 fix (times Europe/London)

Mechanism: hedgers and index funds must trade at the benchmark, so dealers push price into it and part of that comes back. The benchmark window ends 16:02:30, hence entry at 16:05. Pairs: EURUSD, GBPUSD, AUDUSD, USDJPY. One event = the mean of the pairs traded that day.

| ID | Days | Side, entry -> exit | Condition | Stop | Twin | Control |
|---|---|---|---|---|---|---|
| T12 | ME_L | Against M, 16:05 -> 17:00 | abs(M) > median of abs(M) on the prior 20 weekdays with data, per pair. M = mid 16:00 minus mid 15:00 | 1.0 x abs(M), min 10, max 30 pips | yes | other weekdays, same condition |
| T13 | ME_L | Sell USD (sell USDJPY, buy the others), 16:05 -> 18:00 | none | 30 | yes | other weekdays, same window |

### C. Option cuts (fade and pin)

There is no strike data, so both mechanisms are proxies. The control on "ordinary days" does not exist because cuts happen daily; the control is a **placebo clock**: the identical rule with every time shifted.

**Fade** (hedging flow stops after the cut). M = mid at the cut minus mid 30 min earlier. Trade against M if abs(M) > 1.5 x median of abs(M) over the prior 20 days with data. Enter at cut +5 min, exit at cut +45 min. Stop = abs(M), min 8, max 30 pips. No target. Twin: yes.

**Pin** (hedging pulls price to a big strike before the cut). Strikes = multiples of 50 pips (USDJPY 0.50, EURUSD 0.0050). At cut -60 min, d = nearest strike minus mid. Trade towards the strike if 10 <= abs(d) <= 20 pips. Target = the strike, checked on the exit side of the quote. Stop = abs(d) from the entry fill. Time exit at the cut. No twin.

| ID | Rule | Pairs | Cut | Days | Placebo cut |
|---|---|---|---|---|---|
| T14 | Fade | USDJPY, EURUSD | 10:00 New York | Mon-Fri | 12:00 New York |
| T15 | Fade | USDJPY | 15:00 Tokyo | TBD | 13:30 Tokyo |
| T16 | Pin | USDJPY, EURUSD | 10:00 New York | Mon-Fri | 12:00 New York |
| T17 | Pin | USDJPY | 15:00 Tokyo | TBD | 13:30 Tokyo |

Confounders to state in the report: US data at 10:00 NY and the equity open at 09:30; the Tokyo stock close was 15:00 until 2024-11-01 and 15:30 from 2024-11-05.

### D. Monday gap fill (times JST, all 5 pairs)

Mechanism: weekend prices are set in a thin market, and Tokyo liquidity corrects them. G = mid at 07:30 Monday minus Friday's last mid close before 17:00 NY. G is measured **at the entry**, so only the part still open is traded.

Enter against G at 07:30. Target = Friday's close (exit side of the quote). Stop = abs(G) from the entry fill. Time exit 15:00. Skip if the entry spread is above 0.2 x abs(G). No twin.

| ID | Size at entry | Reason for the band | Control |
|---|---|---|---|
| T18 | 8 <= abs(G) < 20 pips | small gaps are noise; below 8 pips cost eats the target | Tue-Fri: same rule, G from the previous 17:00 NY close, same band |
| T19 | 20 <= abs(G) <= 60 pips | larger overreaction; above 60 the loss is too big | same, for this band |

One event = the mean of the pairs traded that Monday. Japanese Monday holidays are kept (report them apart). Always show target hit, stop hit and time exit shares. The published 73% "gap filled" figure is a fill rate without a stop or cost, not a win rate.

### E. Quiet-hours mean reversion

Mechanism: with little informed flow, stretches are mostly liquidity noise. Same rule in three windows.

- Build M5 mid bars from M1 (bar stamped at its start). At each completed M5 bar: m = SMA20 of closes, s = population SD of the same 20 closes, z = (close - m) / s. Require 20 consecutive bars, each with at least one M1 bar.
- First bar in the window with abs(z) >= 2.0 that also passes the checks: trade towards m at the open of the next M1 bar.
- D = abs(close - m), frozen at the signal. Target = m; stop = 1.0 x D from the entry fill.
- Checks at the entry bar: D >= 3 x (current spread + 0.3) and spread <= 2.0 pips. If a check fails, wait for the next signal bar.
- Time exit 60 min after entry, or the hard exit time if earlier. One trade per pair per day. No twin (it would be the far-stop pattern the owner rejects).

| ID | Window | Entry decisions | Hard exit | Pairs | Days |
|---|---|---|---|---|---|
| T20 | After rollover, before Tokyo | 18:00-19:00 New York | 19:45 New York | EURUSD, GBPUSD | Sun-Thu NY evenings |
| T21 | Tokyo midday lull | 11:00-14:00 Tokyo | 14:45 Tokyo | EURUSD, GBPUSD | Mon-Fri |
| T22 | Late New York | 14:30-16:00 New York | 16:45 New York | EURUSD, GBPUSD, USDJPY | Mon-Fri |

Control for all three: the identical rule on the same pairs at 08:00-11:00 London (hard exit 11:45), an active session. Also print, for each window, the spread at entry (median, 90th percentile) and how many signals the cost check removed.

## 4. What every result row must show

n trades, n events (days or weeks), trades per year, **win % beside break-even % and mean net pips**, median, average win, average loss, t (on event means, so correlated pairs count once), worst trade, mean of the worst 5%, max drawdown, longest losing run, total pips by year, spans TRAIN 2022-23 / TEST 2024-01 to 2025-06 / LATE 2025-07 on, mean at 0.8 and 1.5 pip cost, exit-type shares, days dropped, the same line for the control, and test minus control with its t.

Break-even % = 100 x avg loss / (avg win + avg loss), net of cost, counting 0 as a loss. If average loss exceeds 1.3 x average win, mark the row **NEAR-TARGET SHAPE** and do not call its win rate good.

Multiplicity: one two-sided p per test from the event t; Benjamini-Hochberg over all 22, whether or not a test looks interesting. Tests with too few events still count as 22.

## 5. Gate from Discovery to Confirm

All must hold, on the stop version:

1. Mean net > 0 at 0.3 **and** at 0.8 pip cost.
2. Event t >= 2.0, and the p passes Benjamini-Hochberg at q = 0.10.
3. Mean net > 0 in at least 2 of 3 spans **and** in LATE. (The parent rule was -114 pips in 2026, so decay is a live risk.)
4. Better than its control; for C the placebo clock, for T07-T09 also better than the removed days.
5. Still > 0 without its best 5 events.
6. At least 40 events.
7. Not marked NEAR-TARGET SHAPE.

At most 4 tests go on, ranked by t. If none passes, say so; do not loosen a rule or add a variant. Results from T01, T03, T04 and T06 passing here are "consistent with what was already seen", nothing more.

**Power.** Earlier numbers imply a per-trade SD of about 24 pips for gotobi and 18 for month end (USDJPY). So about 350 gotobi trades need a mean near +2.6 pips for t = 2, and about 55 month ends need near +4.9. T03, T05, T12, T13, T19 and T10 (about 90 Fridays) can easily miss a real effect: a failure there means "not shown", not "disproved".

## 6. Confirm phase

- Write `PREREG.md` first (rule copied word for word, n expected, pass conditions), then run once. The script must refuse to run twice.
- Pass: mean net > 0 at 0.3 and 0.8, event t > 2, better than control, at least 5 of 7 years positive (for tests with under 20 events a year: at least 4 of 7), and not NEAR-TARGET SHAPE. If more than one test is confirmed at once, use Holm across them.
- Check that the 2015-21 file for the pair exists only at that point.

| Test | Can 2015-21 confirm it? |
|---|---|
| T01, T05, T09 | Yes, on EURJPY 2015-21, if that file is unused. T01 is the cleanest case: a frozen rule on a new pair. USDJPY 2015-21 results are correlated with it, so it is not fully independent |
| T12-T22 | Yes, on their pairs. USDJPY legs are only partly fresh (all-day post-fix results were seen) |
| T10, T11 | Mostly: the exact subset or window was not printed, but T11's claim is public for these years |
| T07, T08 | Only as a filter test: kept minus removed days. The parent's result there is known |
| T02, T03, T04, T06 | **No.** The split, the neighbour window or nearly the same trades have been seen. Only data after 2026-12-23 counts |

`fxcm_m1_holdout/` is not named by any test. GBPJPY and AUDJPY there have already been used once for the gotobi rule.

## 7. Implementation

- Three scripts at most in parallel, split by pair; load each pair once, cache only inside `research_pdca/flows/`. Target: about a minute each.
- Sanity check before any new number is read: with CAL_W, no stop, USDJPY 09:55 -> 11:55, the engine must reproduce n=348, 55.2% / 43.9%, +3.83 pips; EURJPY must give n=348, 57.5% / 44.7%, +4.58. Small differences from the 2-minute entry tolerance must be explained.
- Calendar check: 379 CAL_H and 59 ME_T days in 2022-01-01 to 2026-12-18.
- A second person recomputes every test that passes the gate from the text above, without reading the first code.
- Any ambiguity found later: choose the reading that is worse for the rule, and log it below before seeing the result.

## 8. Change log

Readings fixed by the implementer before any result was computed:

1. Data window: local trade dates up to 2026-12-18 (T20 also allows the Sunday NY evening 2022-01-02).
2. Signal prices (RISE, M at London/option cuts, pin mid at cut-60) need the exact bar; no tolerance. Entry and time-exit tolerances apply to fills only. Monday gap: G is measured on the entry bar.
3. E: a decision time (M5 bar start + 5 min) counts if start <= time <= end of the window, both ends included. "Next M1 bar" uses the 2-minute entry tolerance. "Signals removed by the cost check" counts signal bars rejected before the day's trade.
4. "Prior 20 weekdays/days with data" = prior 20 days of the same day set (all weekdays for T12; Mon-Fri or TBD for fades) on which M can be computed; the current day is excluded.
5. Gate 5 (without best 5 events): the lower of the two results from ranking events by summed pips or by mean pips. Gate 4 is judged on mean net pips per trade.
6. "CAL_H without DOWN/RISE" = the removed days (filter computable and false).
7. Test minus control t: Welch t on event means. Max drawdown and losing run: trades in entry-time order.
8. (Noted after the run; no rule changed.) Data holes beyond section 1: weekdays 2025-07-14..25 and 2026-05-04..08-07 are absent in all five pairs (about 119 of 1295 weekdays missing in total). Trades per month/year use the full calendar span, holes included.
