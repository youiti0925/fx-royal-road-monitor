# PREREG: event rules frozen for the locked test (2021 onward)

Written 2026-12-23 by the judge, after the discovery run on 2015-2020 and before any 2021+ price was read for these rules.
This file is the `LOCKED_PREREG.md` that DESIGN.md section 7 asks for.

**Frozen: 1 rule (T01). The limit was 3.** T02 to T15 are closed and may not be retried in another form.
T13 and T14 had only 16 events ("insufficient"); they are not carried.

## オーナー向けの要約 (owner summary, Japanese)

- 15 本のうち、2015-2020 の合格線を越えたのは **1 本だけ** (T01: FOMC 発表の 24 時間前から 15 分前まで、ユーロ・ポンド・豪ドルを対ドルで買う)。
- 別のプログラムで計算し直しても同じ数字になった (46 回、平均 +12.65 pips、勝率 63.0%、損益分岐の勝率 36.9%)。
- **勝率 70% ではない。** 63% で、うち 2 回はほぼゼロの勝ち。「70%」とは呼べない。
- 年 8 回しかなく、利益の 4 割近くは 2 回 (2015-04-29、2020-11-05 米大統領選の直後) から出ている。この 2 回を除くと平均 +8.4 pips。
- まだ「見つけた期間の成績」にすぎない。2021 年以降で一度だけ確かめ、下の条件を全部満たしたときだけ「使える」と言う。満たさなければ終わり。
- 2021 年以降は、他のルール (ゴトー日、チャートパターンなど) の研究では既に使われた。この発表ルールには使っていない。

## 1. The rule (T01), exact

| item | value |
|---|---|
| Events | Scheduled FOMC statements in `events.csv` (sha256 `63e6ea10729855a59d4cbf7d4008a4ca828b69ac29fcb0f6b6cfb3b2f5146c83`): `type == FOMC`, `unscheduled == 0`, time present, confidence not `date_only` or `unverified`. T = `ts_utc`, always 14:00 New York. Locked phase: every such row with T >= 2021-01-01 (48 rows, 2021-01-27 to 2026-12-09) |
| Pairs and side | Long EURUSD, long GBPUSD, long AUDUSD, equal size, all three or none |
| Entry | Ask open of the first M1 bar at or after T − 24 h (within 5 min, else the event is skipped and counted) |
| Exit | Bid open of the first bar at or after T − 15 min (within 5 min, else skipped and counted) |
| Stop | Per pair, 1.0 × ATR20 below the entry price. ATR20 = mean (mid high − mid low) of the last 20 UTC weekdays with at least 720 bars, strictly before the UTC date of the entry, within 45 days. Triggered by bid low, checked from the entry bar to the bar before the exit. Fill = the lower of the stop and that bar's bid open; inside a stress window also the bid close |
| Target | None. (V70, a target at half the stop distance, is shown beside the rule and can never change the verdict) |
| Event value | Mean net pips of the three pairs. One FOMC = one number |
| Cost | Real bid and ask of that minute, plus 0.3 pip round trip (L1). A fill within 5 min after any timed calendar row (35 min for BOJ) pays 1.0 pip more (L1) or 2.0 (L2). L3 = L1 plus 1.0 pip round trip |
| Placebo | Same New York weekday and clock time 7, 14, 21 and 28 days before and after, with no calendar row of any type on that UTC date or the one before, inside the phase. Placebo value of an event = mean of its placebo days that traded |
| Coin flip | Same entries, exits, stops and costs, long or short basket at random per event, 2,000 draws, seed 20261223 |
| Data cleaning | Duplicate minutes dropped, ask raised to bid where ask < bid, bars from Friday 17:00 to Sunday 17:00 New York dropped |

## 2. Frozen code

| file | sha256 | role |
|---|---|---|
| `judge_t01.py` | `e92de76ef960702da601097d9bf596563f4ce57cebbce1b92dcc400d3b94be65` | **The frozen runner.** Self-contained, imports neither file below. Runs both phases with the same functions |
| `engine.py` | `a0343ad84f3aec4dc14ee8215d67c4ead642df106d1a841cac88480026340902` | Discovery engine (cannot open 2021+) |
| `run.py` | `b1996d99131c58d0ee04adcf86d171b0b29d0e8769c578865bae48318ae0f7b6` | Discovery statistics and gate |
| `DESIGN.md` | `9aa8d696ca812a6639e725a6956f6044e0f767f73be934f72e54af3dbd01527e` | Design fixed before results |

`judge_t01.py` refuses the locked phase unless the flag `--confirm-open-locked` is given **and** this file contains the sha256 of the script as it is on disk. A changed script cannot run. It also refuses a second locked run once `judge_t01_locked.txt` exists.

Confirm-phase procedure, once:

```
sha256sum judge_t01.py        # must equal the hash above
python3 judge_t01.py cache EURUSD locked --confirm-open-locked
python3 judge_t01.py cache GBPUSD locked --confirm-open-locked
python3 judge_t01.py cache AUDUSD locked --confirm-open-locked
python3 judge_t01.py run locked --confirm-open-locked
```

Locked files read: `fxcm_m1_old/{PAIR}_m1_2020` (rows from 2020-11-01, for ATR warm-up only; no trade before 2021-01-01), `fxcm_m1_old/{PAIR}_m1_2021`, `fxcm_m1/{PAIR}_m1_2022..2026`. No holdout file is needed or opened.

The locked loader path has never been executed (that would have opened the data). If it stops on a file-format error **before any result is printed**, only the file reading in `files` and `build_cache` may be repaired; the new hash and the diff go into this file first. `trade`, `basket`, `Calendar`, the statistics and the conditions may not change.

## 3. Discovery result that earned the freeze (2015-2020)

Recomputed by `judge_t01.py`; the 46 event values agree with `engine.py` to 0.0005 pip.

| measure | value |
|---|---|
| FOMC events / traded | 47 / 46 (2015-01-28 skipped: no 20 prior days) |
| Win rate / break-even win rate, L1 | 63.0% / 36.9% (two "wins" are below +0.001 pip) |
| Mean / median net pips per event, L1 | +12.65 / +12.70 |
| L2, L3 mean | +12.65, +11.65 |
| t of the mean | 2.65 |
| Placebo difference | +14.93, t 2.95, one-sided p 0.0025 (engine: +14.84, t 2.94; see defect 1) |
| Coin-flip p | 0.0025 |
| Per pair, L1 | EURUSD +15.81, GBPUSD +16.16, AUDUSD +5.99 |
| Years positive | 6 of 6. Without 2020: +9.11. Without the best 3 events: +7.04 |
| Worst event, L2 / mean stop | −35.1 / 88 pips per pair. No event beyond −(stop + 10) |
| Max drawdown / total, L1 | 78 / 582 pips |
| Entry 5 min later | +12.63 |
| V70 (display only) | 71.7% wins, break-even 46.4%, mean +11.20 |

All seven discovery conditions of DESIGN.md section 6 hold. Significance: the larger of the two p values is 0.0025, below 0.10 / 15 = 0.0067, so Benjamini-Hochberg over the 15 tests is met whatever the other 14 give.

Extra checks by the judge (not gates):

- Without 2015-04-29 (+120.6, weak US GDP that morning) and 2020-11-05 (+93.7, two days after the US election): n 44, mean +8.36, t 2.17, placebo difference +11.11, t 2.48.
- Halves: 2015-17 mean +13.64 (t 1.79), 2018-20 mean +11.67 (t 1.98).
- Sign test 29 of 46, p 0.052. 5%-winsorised mean +10.89, t 2.72. Bootstrap P(mean <= 0) = 0.002.
- Events against 220 distinct placebo days (mean −2.96): Welch t 2.80.
- The move comes in the last 12 hours (T − 12 h to T − 6 h: +7.9 pips; T − 6 h to T − 15 min: +6.9). The first 12 hours give nothing.
- Without the 8 events that had another calendar event inside the window: +8.87 (from `results_report.txt`).

## 4. Locked pass conditions (DESIGN.md section 7, unchanged). All required

1. Traded events >= 40. Fewer = INSUFFICIENT, not a pass.
2. Mean event value > 0 at L1, L2 and L3.
3. Mean at L1 >= 4.22 pips (the larger of 1.0 and one third of the discovery mean 12.65).
4. Placebo-difference one-sided p <= 0.05 (Holm with one carried rule).
5. Placebo difference > 0 with t >= 1.65.
6. Mean at L1 positive in at least 4 of the 6 calendar years 2021 to 2026. A year without events counts as not positive.
7. No event worse than −(mean stop distance of that event + 10 pips) at L2, and maximum drawdown at L1 no larger than the total net pips.

Verdict: PASS, FAIL or INSUFFICIENT, printed by the script. One run. No change of rule, parameter, basket, cost or event list afterwards. A fail closes the rule.

Reporting rules for the locked result:

- Win rate is always shown with break-even win rate and mean net pips at L1, L2 and L3.
- The words "70% win rate" may not be used for T01: the discovery win rate is 63.0%, below the 70% that the design requires in both periods. V70 is display only.
- The script also prints L3 minus 1.5 pips as a swap allowance. This is not a condition; the true swap is not measured.

## 5. What the judge found wrong or weak

1. **Exit bar without a time limit (engine.py `exit_index`).** If no bar exists at the exit time, the engine exits at the next bar, however late. For T01 this hit no real event (all 46 exits are at T − 15 min exactly) but it let placebo days on 25 December 2019 and 1 January 2020 trade and close a day later. `judge_t01.py` skips such days. Effect: placebo difference +14.93 instead of +14.84.
2. **Spread in the data is thinner than a retail account.** EURUSD median 0.2 pip; ask is below bid in some price of 7.6% of EURUSD minutes (GBPUSD 4.1%, AUDUSD 3.3%), and the cleaning sets that spread to zero. 20 of the 276 T01 fills sit on such a bar. L1 therefore understates a Japanese retail cost; L3 (+1.0 pip) is the realistic line. T01 stays at +11.65 there. For the short-window tests this weakness works in favour of the rules, and they failed anyway.
3. **Swap not modelled.** The position crosses one New York 17:00 roll (three days' swap when the meeting is on a Thursday). Long EURUSD usually pays. Not measured.
4. **Two events carry 37% of the profit**, and both have another clear cause (see section 3). The rule still passes without them, but more weakly.
5. **Mechanism is borrowed.** The cited pre-FOMC drift is an equity result; "risk-on means weaker dollar" is an added step. No dealer or customer flow is shown, unlike gotobi.
6. **Size of risk.** Three correlated pairs, stops about 88 pips each. A single pair has lost 114 pips in one event.
7. **Power of the locked test is modest.** With about 45 events and a spread of about 34 pips per event, condition 5 needs a placebo difference near +8.5 pips. If the true effect is about +9 (the figure without 2020), the chance of passing is roughly one half. A fail will not prove there is no effect; a pass will still be a 63%-win, 8-times-a-year rule.
8. **Overlapping placebo days.** Neighbouring FOMC dates share placebo days, which the paired t ignores. The Welch test on distinct days (t 2.80) gives the same answer.
9. Checked and found sound: no look-ahead (ATR uses days before the entry date, direction is fixed, entry and exit times are known a year ahead); all 47 FOMC times are 14:00 New York and the cancelled March 2020 meeting is not in the list; no fill of T01 is inside a stress window; events do not overlap, so one event is one independent unit; the three pairs are averaged, not counted three times; stop, gap, same-minute and stress fills pass unit tests in both codes.

## 6. Stated openly

- 2021-26 was used by other studies in this repo (gotobi, patterns, levels, breakouts, trend), though not for these event rules.
- The designer and the judge know the broad market history of 2021-26 as general knowledge. That is why the pass conditions use the placebo difference and not the raw mean alone.
- FOMC times for 2021-26 come from the Federal Reserve pages and are all 14:00 New York; they were not checked against prices.
- No 2021+ price file was opened in writing this document. `judge_t01.py` was run only with `discovery`.

## 7. Files

All in `/home/user/fx-royal-road-monitor/research_pdca/events/`: `judge_t01.py`, `judge_t01_discovery.txt`, `judge_t01_discovery_events.csv`, `cache_judge/` (discovery caches of the three pairs, 464 MB, can be rebuilt with `python3 judge_t01.py cache PAIR discovery`).
