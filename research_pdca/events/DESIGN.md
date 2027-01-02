# Announcement (event) study: design fixed before any directional result

Written 2026-12-23, before any return, win rate or direction statistic for these rules was computed on any year.
The only price information seen so far is the size of the 1-minute range around each event in 2015-2020 (calendar time check), which carries no direction.

## オーナー向けの要約 (owner summary, Japanese)

- 目的: 重要発表 (FOMC・雇用統計・CPI・ECB・日銀・英中銀) の前後に、手作業か簡単なプログラムで実行でき、コストを引いても残る売買ルールがあるかを調べる。
- 試すルールは **15 本だけ** (上限 20 本のうち残り 5 本は使わず放棄)。結果を見てからルールを足したり直したりしない。
- 見つける期間は 2015-2020。2021 年以降は鍵をかけ、見つける期間の合格ルールだけを **一度だけ** 確認する。
- 勝率は必ず「損益分岐の勝率」「コスト後の平均 pips」と並べて出す。利確を近く損切りを遠くして作っただけの高勝率は合格にしない。
- 正直な見通し: 1 種類の発表は 6 年で 47〜72 回しかない。よほど大きな効き目でないと合格線に届かない。「件数不足で判定できない」は「効かない」とは別の結論として書く。
- 2021 年以降のデータは、他のルール (ゴトー日、チャートパターンなど) の研究では既に使われている。今回の発表ルールには使っていない。また設計者 (AI) は 2021-26 年の相場の大きな流れ (円安、日銀の政策変更など) を一般知識として知っている。そのため向きを固定したルールは「発表のない同じ時刻の日」との差で判定する。

## 1. Data, split, loader rules

- M1 bid/ask CSV, UTC. Discovery files: `data/ohlc/fxcm_m1_old/{PAIR}_m1_{2015..2020}.csv.gz` for USDJPY EURUSD GBPUSD AUDUSD EURJPY GBPJPY AUDJPY.
- Discovery = 2015-01-01 to 2020-12-31. LOCKED = 2021-01-01 onward.
- The loader takes a `phase` argument. With `phase="discovery"` it refuses any file whose name has year >= 2021 (note that `fxcm_m1_old` contains a 2021 file) and asserts `max(ts) < 2021-01-01` on every frame. Events with `ts_utc >= 2021-01-01` are dropped before any price is read. Placebo days are also limited to the phase.
- Locked phase files: 2021 from `fxcm_m1_old`, 2022-26 from `fxcm_m1` (five pairs) and GBPJPY, AUDJPY only from `fxcm_m1_holdout`. No other holdout pair is opened.
- One process. Load only the windows needed per event (from 22 days before to 2 days after) and cache as parquet or npz under `research_pdca/events/cache/`.
- Calendar: `events.csv`, sha256 `63e6ea10729855a59d4cbf7d4008a4ca828b69ac29fcb0f6b6cfb3b2f5146c83`. If the file changes, the change is listed in the report.
- Events used: `unscheduled == 0`, `ts_utc` not blank, `confidence` not in (`date_only`, `unverified`). Expected counts, discovery / locked: FOMC 47/48, NFP 72/71, CPI 72/71, ECB 48/48, BOJ 53/47, BOE 54/48.
- Excluded events still count as "event days" when choosing placebo days.

## 2. Definitions shared by all tests

- **T** = `ts_utc` of the event. For BOJ, T is the meeting end, which is before the release. No BOJ rule uses the release minute.
- **Pip** = 0.01 for JPY pairs, 0.0001 for others. **Mid** = (bid + ask) / 2.
- **ATR20** of a pair = mean of (mid high − mid low) over the last 20 completed UTC weekdays before the event's UTC date. Past data only.
- **Baskets** (event currency against others):
  - USD events (FOMC, NFP, CPI): USDJPY, EURUSD, GBPUSD, AUDUSD. Primary pair USDJPY.
  - ECB: EURUSD, EURJPY. Primary EURUSD.
  - BOE: GBPUSD, GBPJPY. Primary GBPUSD.
  - BOJ: USDJPY, EURJPY, GBPJPY, AUDJPY. Primary USDJPY.
- **Reaction** over a window [a, b] = mean over the basket of (mid open at b − mid open at a) / ATR20, each pair signed so that plus means the event currency rose. Direction D = sign of the reaction. **Reaction filter**: trade only if |reaction| >= 0.25. Otherwise there is no trade for that event.
- A basket trade takes every pair of the basket in the same event-currency direction, with the same times.
- **Event value** x_e = mean over the basket pairs of net pips. One event gives one number. The primary pair alone is also reported.
- Fills. Entry at time t: long at AskOpen of bar t, short at BidOpen of bar t. Time exit: long at BidOpen, short at AskOpen of the first bar at or after the exit time. If there is no bar within 5 minutes of the entry time, the event is skipped and counted as skipped.
- Stop. Long: triggered in the first bar with BidLow <= stop. Fill = min(stop, BidOpen of that bar). If the bar is inside a stress window, fill = min(stop, BidOpen, BidClose). Short is the mirror with ask prices. Stops are evaluated from the entry bar on.
- Target (V70 variant only): fills at the target price exactly, no improvement. Stop and target in the same minute = stop.
- No position is held over a weekend. All exits are before Friday 16:55 New York.
- **Stress window** = [T, T+5 min]. For BOJ = [T, T+35 min], because the release minute is unknown.
- **Cost levels**. Real bid/ask at that minute is always paid through the fill rules above. Slippage on top:
  - L1: 0.15 pip per side (0.3 round trip). Any fill (entry, stop, exit) inside a stress window: plus 1.0 pip on that side.
  - L2: as L1 but plus 2.0 pips on stress-window fills.
  - L3: as L1 plus an extra 1.0 pip round trip on every trade (a broker wider than this data).
- **V70 variant** (reported for every test, never part of a gate): same rule plus a target at half the stop distance. Its break-even win rate is near 67% before cost.
- Reported for every test and variant, side by side: events, clusters, win rate, break-even win rate (mean loss / (mean win + mean loss), net), mean net pips at L1, L2, L3, clustered t, placebo difference, coin-flip p, years positive, worst event, maximum drawdown.
- The label "70% win rate" may be used only if win rate >= 70% and win rate − break-even win rate >= 5 points at L1, in discovery and in the locked test.

## 3. The 15 tests

Stops are per pair, measured from the entry price. "NY" = America/New_York local time, so daylight saving is followed.

| id | events | mechanism and reason | direction | entry | exit | stop |
|---|---|---|---|---|---|---|
| T01 | FOMC | Drift before FOMC. Equities rise in the 24 hours before FOMC (Lucca and Moench 2015). Risk-on usually means a weaker dollar. | Fixed: short USD. Long EURUSD, GBPUSD, AUDUSD (USDJPY left out: risk-on also weakens the yen) | T − 24 h | T − 15 min | 1.0 ATR20 |
| T02 | FOMC | Foreign currencies earn a premium against the dollar across the FOMC announcement (Mueller, Tahbaz-Salehi and Vedolin 2017). | Fixed: short USD, same three pairs | T − 15 min | T + 120 min | 1.0 ATR20 |
| T03 | all six | Positioning unwind. Traders who rode the last day's move cut risk before a release. Logical reason only. | Against the reaction over the 24 h ending at entry | T − 6 h. BOJ: 23:30 UTC the evening before | T − 15 min. BOJ: 02:00 UTC | 0.5 ATR20 |
| T04 | NFP, CPI | Quiet pre-release range, then breakout orders (the usual retail method). Order flow keeps moving price for minutes after news (Evans and Lyons 2005; Love and Payne 2008). | Breakout side. Pairs USDJPY and EURUSD, each on its own | See T04 note | T + 60 min | Other side of the range |
| T05 | NFP, CPI | Delayed continuation after the spread is normal again (same sources). | With the reaction T − 5 min to T + 30 min | T + 30 min | T + 240 min | 0.5 ATR20 |
| T06 | NFP, CPI | Delayed reversal. Data news is priced within minutes (Andersen, Bollerslev, Diebold and Vega 2003), so the first half hour may overshoot. | Against the same reaction | T + 30 min | T + 240 min | 0.5 ATR20 |
| T07 | FOMC, ECB, BOE | Continuation after the press conference. Drift after policy decisions (Brooks, Katz and Lustig 2018; Neuhierl and Weber 2019). | With the reaction T − 5 min to entry | FOMC T + 90 min. ECB T + 120 min. BOE T + 90 min | FOMC: next day 07:00 UTC. ECB, BOE: T + 6 h | FOMC 1.0, others 0.5 ATR20 |
| T08 | FOMC, ECB, BOE | Reversal after the press conference. The first reading of a statement is often revised. Logical reason only. | Against the same reaction | as T07 | as T07 | as T07 |
| T09 | NFP, CPI | End-of-day reversal. London leaves around 11:00 NY and day positions are closed. Published work on intraday momentum (Elaut, Frömmel and Lampaert 2018) points the other way, so this is a weak prior. | Against the reaction T − 5 min to 11:00 NY | 11:00 NY | 16:55 NY | 0.5 ATR20 |
| T10 | all six | Day-after continuation. Order-flow effects of news last for days (Evans and Lyons 2005). | With the reaction T − 5 min to 20:55 UTC on the event day | Next weekday 07:00 UTC | 20:55 UTC that day | 1.0 ATR20 |
| T11 | all six | Day-after reversal. Mirror of T10. | Against the same reaction | as T10 | as T10 | 1.0 ATR20 |
| T12 | BOJ | Yen selling into the BOJ in hope of easing. Logical reason only, and tied to the easing years. | Fixed: long all four yen pairs | 00:00 UTC | 02:00 UTC | 0.5 ATR20 |
| T13 | BOJ | The release comes at Tokyo lunchtime in thin trading. London and New York then extend the move. | With the reaction T − 5 min to 08:00 UTC | 08:00 UTC, after the press conference | 15:00 UTC | 0.5 ATR20 |
| T14 | BOJ | The same thin-market move is an overshoot that London corrects. Mirror of T13. | Against the same reaction | 08:00 UTC | 15:00 UTC | 0.5 ATR20 |
| T15 | gotobi days | Does the known gotobi rule change when a big event is due? Importers' dollar buying is fixed, but other traders may stay out. Direction of the difference is not known in advance. | The existing rule: sell USDJPY | 09:55 JST | 11:55 JST | none, as in the base rule |

Notes.

- **T04**. Range = highest mid high and lowest mid low over [T − 60 min, T − 1 min]. Buy stop at range high + 2 pips, sell stop at range low − 2 pips, live in [T, T + 5 min]. The first order filled cancels the other. No fill in 5 minutes means no trade. Buy fill = the worst (highest) of the order level, AskOpen and AskClose of the trigger bar, plus stress slippage. Sell is the mirror. If both levels are touched in the same bar, the trade is taken on the side that loses by that bar's close. Stop = the opposite order level. The honest prior is that cost kills this rule.
- **T03, BOJ**. All BOJ `ts_utc` values are 02:18 UTC or later, so the 02:00 UTC exit is before the release. The code asserts this for every BOJ event.
- **T12**. The window crosses the Tokyo fix. Placebo days must have the same gotobi flag as the event day.
- **T15**. Gotobi days come from the existing function `gotobi_days` in `research_pdca/confluence/trackA/cload.py` and the rule from `docs/research/gotobi_fix.md`, unchanged. "Event-near" day = a scheduled event of any of the six types has T inside the 24 hours after 09:55 JST of that day. Statistic = mean net of event-near gotobi days minus mean net of other gotobi days, tested two-sided. A pass gives only a filter for the existing rule. The gotobi rule was itself found on 2022-26 and confirmed on 2015-21, so for T15 neither period is unseen for the base rule. Only the split by event is new.
- **Month-end**. No test. A direction rule for month-end needs equity returns, which this repo does not have. Every table gets a descriptive split "event in the last two business days of the month, yes or no". It cannot make a rule pass.
- **BOJ late release**. A late BOJ release is said to signal a policy change. It gives no direction and the release time is not in the calendar, so it is not tested.
- If an event of another type falls between the start of the reaction window and the exit, the trade is kept and flagged. Results without flagged trades are shown as a robustness line.
- Five test slots are left unused and are forfeited. Nothing may be added after results are seen.

## 4. Controls

- **Placebo days (same clock time, no event)**. For each event: days with the same weekday within 30 calendar days before or after, in the same phase, on which no calendar row of any type (used or excluded) falls on that UTC date or the date before. For T10 and T11 the day before the placebo reaction day must also be clear. The full rule, including the reaction filter, is run at the same local clock time. The placebo value of an event is the mean over its placebo days that traded. Placebo days selected by the reaction filter are days with a large move and no event, which is the right comparison for "is it the event or just any big move".
- **Placebo difference** = mean over events of (x_e − placebo value), with the clustered t of section 5. Events with no placebo trade are left out of this difference and counted.
- **Coin flip**. Same events, entries, exits, stops and costs, with one random direction per event. 2,000 draws, seed 20261223. p_coin = share of draws whose mean net at L1 is at or above the observed mean. For T04 the coin flips which order is taken as filled. Not applicable to T15.
- For fixed-direction tests (T01, T02, T12) the gate statistic is the placebo difference, not the raw mean. A general trend of the dollar or the yen in a period must not pass as an event effect.

## 5. Statistics

- **Cluster**. Sort a test's trades by entry time. Trades whose [reaction start, exit] windows overlap, or that fall on the same UTC date, form one cluster. One event is one row. One cluster is one independent unit.
- **Clustered t**. N events, G clusters, mean m. S_g = sum over events in cluster g of (x_e − m). SE = sqrt(G / (G − 1) × sum of S_g²) / N. t = m / SE, with G − 1 degrees of freedom, one-sided p. T15 is two-sided, with each gotobi day as its own cluster.
- **Power, stated in advance**. With about 50 events, only an effect near 0.4 standard deviations per event can reach the gate. With 144 it is about 0.25, and with about 345 about 0.15. A test that fails for lack of events is reported as "insufficient", not as "no edge".

## 6. Discovery gate (2015-2020). All conditions must hold

1. **Events**: N >= 40 traded events and G >= 30 clusters. Otherwise the verdict is "insufficient".
2. **Net after cost**: mean event value > 0 at L1, L2 and L3. Mean on the primary pair alone > 0 at L1.
3. **Significance**: p_test = the larger of the clustered-t p and p_coin, at L1. For T01, T02 and T12 the clustered-t p is that of the placebo difference. Benjamini-Hochberg at q = 0.10 over all 15 tests. An insufficient or unrun test enters with p = 1. In addition t >= 2.0.
4. **Years**: mean net at L1 positive in at least 4 of the 6 years. Mean net still positive after removing the best year. Mean net still positive after removing the 3 best events.
5. **Controls**: placebo difference > 0 with clustered t >= 1.65, and p_coin <= 0.05.
6. **Worst loss**: worst event value at L2 no worse than −(mean stop distance of that event + 10 pips). Maximum drawdown of the event sequence at L1 no larger than the total net pips of the period.
7. **Timing**: with the entry 5 minutes later, mean net at L1 stays positive.

T15 uses conditions 1 (for the event-near group), 3 (two-sided) and 4 (the sign of the difference is the same in at least 4 of 6 years).

Per-type lines inside pooled tests are descriptive. A single type may not be carried to the locked test on its own.

## 7. Locked test (2021-01-01 onward)

- Opened only for tests that pass every discovery condition. If none passes, the locked data stays closed for these rules.
- Before opening: the code is frozen, its sha256 and the list of carried tests are written to `LOCKED_PREREG.md` in this folder. One run. No change of rule, parameter, basket, cost or event list afterwards. A failed test is closed and not retried in another form.
- Pass conditions, all required:
  1. N >= 40 traded events.
  2. Mean event value > 0 at L1, L2 and L3.
  3. Mean net at L1 >= 1.0 pip and >= one third of the discovery mean.
  4. Clustered-t one-sided p passes Holm at 0.05 across the k carried tests. For fixed-direction tests this is the placebo difference. T15: two-sided, same sign as discovery.
  5. Placebo difference > 0 with t >= 1.65.
  6. Mean net at L1 positive in at least 4 of the 6 calendar years 2021-2026.
  7. Worst-loss and drawdown bounds as in discovery condition 6.
- Verdicts: PASS, FAIL, or INSUFFICIENT. The V70 variant is shown beside the base rule and cannot change the verdict.
- Stated openly in every report: 2021-26 was used by other studies in this repo (gotobi, patterns, levels, breakouts, trend), though not for these event rules; the event times for 2021-26 were not price-checked; NFP and CPI dates for 2021-26 have no independent check; the designer knows the broad market history of those years.

## 8. Run order

1. Loader and cache with the lock assertion. Check on 3 events by hand that fills, spreads and stress windows are right, without printing returns by direction.
2. Engine for one trade with stop logic, tested on synthetic bars (gap through a stop, same-minute stop and target).
3. Placebo-day selector and clustering, tested without prices.
4. All 15 tests in one script, split so that each command returns in about a minute. All results are written to one table in one go, so that no test is tuned after seeing another.
5. Report with the full table, including failed and insufficient tests.
