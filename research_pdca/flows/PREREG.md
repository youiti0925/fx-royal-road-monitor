# PREREG: flows, confirmation on 2015-21

Written 2026-12-23, before any 2015-21 EURJPY price was opened. `fxcm_m1_old/` was neither opened nor listed while writing this.

**Two rules are registered, C1 and C2, both on EURJPY.** They are nested (C2's days are almost all inside C1's), so this is one idea looked at twice, not two findings.

## 1. Rules (frozen)

Common to both. Section 1 of `DESIGN.md` applies word for word; the parts that matter:

- Pair EURJPY, M1 bid/ask, `data/ohlc/fxcm_m1_old/`. Local dates 2015-01-05 to 2021-12-31.
- **Sell at BidOpen of the 09:55 JST bar. Buy back at AskOpen of the 11:55 JST bar.**
- If the bar is missing: next bar within 2 min (entry) or 5 min (exit), else drop the day and count it. Never fill holes.
- **Stop 30.0 pips** above the entry fill, checked on AskHigh from the entry bar up to the bar before the exit bar. Fill at the stop, or at AskOpen if the bar opened beyond it. No target.
- Pip 0.01. Cost: real spread + 0.3 pip per round trip (headline). Also 0.8 and 1.5.
- No other filter. No change to time, stop, days or pair after the run.

| ID | From | Days | Calendar days 2015-21 (before data holes) | Controls (same trade, same stop) |
|---|---|---|---|---|
| **C1** | T05 | **ME_T**: last Tokyo business day of each month | 84 | (a) ORD_T, 1180 days; (b) G_X, 446 days |
| **C2** | T01 | **CAL_W**: 5, 10, 15, 20, 25, min(30, last day), last day of month; Saturday/Sunday moves to the previous weekday; Japanese holidays ignored | 538 | all weekdays not in CAL_W |

ME_T, ORD_T and G_X are defined in `DESIGN.md` section 2, with its 2015-21 holiday list. `engine.py` holds only the 2022-26 list: the confirm script must add the 2015-21 list and assert the counts above over 2015-01 to 2021-12 (CAL_W 538, ME_T 84, G_X 446; ORD_T 1180 counts from 2015-01-01).

Mechanism: Japanese importers' dollar and euro buying is concentrated at the 09:55 fix, with more of it at month end. After the fix that demand is gone and price gives part of it back. This is a proposed explanation; no flow data was checked.

## 2. Discovery numbers (2022-26, not evidence)

| | n | Win / break-even | Mean net pips | t | By span | At 0.8 / 1.5 | Worst | Max drawdown | Minus control (Welch t) |
|---|---|---|---|---|---|---|---|---|---|
| C1 | 54 | 83.3% / 40.2% | +18.52 | 5.64 | +14.67 / +24.51 / +18.27 | +18.02 / +17.32 | -30 | 30 | vs ORD_T 5.76; vs G_X 4.67 |
| C2 | 348 | 56.6% / 43.8% | +4.57 | 3.57 | +3.09 / +7.50 / +3.58 | +4.07 / +3.37 | -30 | 144 | 3.86 |

- With 22 tests, Bonferroni at 5% needs about |t| 3.1 for C2 and 3.2 for C1. Both clear it. This does not count the many earlier tests in this repo.
- **C2 is carried largely by month end.** Without the ME_T days it has 295 trades, 51.9% / 45.8%, +2.06 pips, t = 1.54. (Computed while judging, from the existing discovery trades.)
- C1 has only 54 trades and is the best line of the table, so expect shrinkage. **83% is not a forecast.** Half the discovery mean (about +9 pips) would still be a strong result.
- C1 trades about once a month. Even if it passes, it does not by itself meet the owner's wish for steady, frequent trades.

## 3. Pass conditions (fixed now)

All must hold, for each rule separately, on the version with the stop:

1. Mean net > 0 at 0.3 **and** at 0.8 pip.
2. t of the daily net pips (0.3 cost) is positive and passes **Holm over 2 tests**, two-sided, family level 5%: the smaller p must be <= 0.025, and only then the other must be <= 0.05. In t terms, about **2.28 (C1) / 2.25 (C2)** for the first. For the second, t must also be **above 2.0**.
3. Mean net above the control. C1 must beat **both** controls. The Welch t is always printed; if it is below 2, the write-up must say the difference from ordinary days is not established.
4. Positive total in at least **5 of 7** calendar years (2015-21). For C1 this is stricter than the 4 of 7 in `DESIGN.md`.
5. Win rate above break-even. This is the same statement as condition 1 at 0.3, not extra evidence.
6. Average loss not above 1.3 x average win (no near-target shape).
7. Enough data: at least 60 trades for C1 and 400 for C2. Below that the result is "inconclusive", neither pass nor fail.

A 70% win rate is a goal, **not** a pass condition: report whether it was reached, always beside break-even and mean net pips.

How to read the outcome:

- Both pass: the EURJPY fix sell is confirmed on this sample, strongest at month end.
- Only C1 passes: month end only; the wider gotobi rule on EURJPY is dropped.
- Only C2 passes: the month-end claim is dropped.
- Neither: closed. No variant, other time, other stop or other pair is tried on this data.

## 4. How the run is done

- One run, one script (`code/confirm.py`), opening only the EURJPY files in `fxcm_m1_old/`. It must refuse to run if its output exists.
- Before it opens the old data, the same code must reproduce the discovery lines on 2022-26: C1 n=54, +18.52; C2 n=348, +4.57.
- If the EURJPY 2015-21 file is missing, it may be fetched from the same source. If it cannot be, stop; do not substitute another pair.
- A crash before any result is printed may be fixed and rerun, and must be logged here. A bug found after results are seen must be reported together with both sets of numbers.
- Print for each rule and control: n, days dropped, win / break-even, mean, median, average win and loss, t, p, worst trade, mean of worst 5%, max drawdown, longest losing run, each year, costs 0.8 and 1.5, entry spread median and 90th percentile, share stopped.
- Diagnostics that can never rescue or promote a rule: the no-stop twins, and C2 without the ME_T days.
- Afterwards a second implementation, written from this text without reading the first code, must give the same trades.

## 5. How unseen this sample really is

- EURJPY 2015-21: no earlier use was found in the repo's docs and code. It is treated as unseen.
- **USDJPY gotobi days 2015-21 are not fully unseen.** That sample was opened for the original rule (+3.0 pips, 7 of 7 years) and again for its target/stop version. Any result on USDJPY gotobi days there, including any subset, is a re-reading and not a confirmation.
- **This also weakens C1 and C2.** They use the same days and hours, and EURJPY shares its yen leg with USDJPY. In discovery the trade results correlate 0.78 (C2 with T02, 332 shared days) and 0.81 (C1 with T03, 54 days). USDJPY month end pooled over 2015-26 was also already known to be good (+5.43 pips). A pass was therefore likely in advance. It would show that the effect carries over to EURJPY in those years, not that a second, separate edge exists.
- Neither rule tests whether the effect lasts after 2026. USDJPY lost 114 pips in 2026 on the original rule. Only live or paper fills after 2026-12-23 can answer that, along with the broker's real spread at 09:55.

## 6. Not registered

| Test | Reason |
|---|---|
| T06, T02, T03 | Passed the gate, but on USDJPY gotobi days, where 2015-21 has already been used. `DESIGN.md` section 6 fixed in advance that they cannot be confirmed there. They can only be followed on data after 2026-12-23 |
| T09 | Passed the gate literally, but its filter adds nothing: kept minus removed +0.93 pips (t = 0.35), with less than half the total pips. It would be a third look at the same EURJPY trades |
| T04, T07, T08 | Failed the gate |
| T10-T22 | Failed the gate. Fridays, the pre-fix buy, London month end, option cuts, Monday gap and quiet hours stay closed |

The gate's top 4 by t were T05, T06, T01, T02. Two slots are left empty on purpose and are not passed down to T03 or T09.
