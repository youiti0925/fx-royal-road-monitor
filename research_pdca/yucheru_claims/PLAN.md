# ユーちぇる claims test (experiment). Written before any result of this folder; no tuning after

Another trader's method (fundamentals for direction, chart for exits; 100-300 pips swing), separate from the owner's royal
road. No video of his was watched. `study_gate.py` not passed, no picture approved. Source: `docs/research/youtube_methods/yucheru/REPORT.md`.
"(A)" = assumption by the AI, not given by him.

## Data, fills, years
- USDJPY FXCM M1 bid/ask, read only < 2024-02-01 (`zone_year2/check/own.load`). Outcomes 2022-02-11..2024-01-31.
  y1 = to 2023-01-31, y2 = from 2023-02-01. A trade/event belongs to the year of its entry.
- Daily bar = NY 17:00 to 17:00. Buy fills at ask, closes at bid (spread floor 0.4), plus 0.5 pip per position. No swap.
- Stop and target in the same minute = stop. On a limit-entry minute only the adverse side counts. (A)
- Open at data end = closed at the last price. 1000 random draws, seed 1; p = share of draws >= real.

## Releases
- CPI and jobs dates: ALFRED release-date list (rid=10, rid=50), 8:30 NY. Dropped as not the headline report (A):
  2022-02-08, 2023-02-10 (CPI revisions), 2024-01-10 (not the jobs report).
- FOMC, 14:00 NY, from memory (A): 2022-03-16, 05-04, 06-15, 07-27, 09-21, 11-02, 12-14; 2023-02-01, 03-22, 05-03,
  06-14, 07-26, 09-20, 11-01, 12-13; 2024-01-31.
- p0 = bid close of the minute before the release. p30 = bid close of the 30th minute after. News direction = sign(p30-p0).
  Entry = first minute open at release+31 min (A). The 30 minutes are (A).

## C1 (6 cells: follow and fade x 1/3/5 days; CPI+jobs+FOMC pooled; per type is listed, never flagged)
- Follow: news side; stop at p0 ("full retrace"); else out at the same clock time N trading days later (A: days).
  Entry already beyond p0 = no trade.
- Fade: first minute within 5 trading days (A) after entry whose bid reaches p0; enter at the next minute open against the
  news side; no stop (none given); out N trading days later.
- Random: same side, same NY clock time and weekday, a non-release day of the same year, same stop distance (follow), same exit.

## C2 (1 cell)
- Bias = news side from release+31 until the next release's +31 (same side = position kept) or until p0 is retraced (then flat).
  State before 2022-02-11 from the 2022-02-10 CPI.
- Beside: price rule (daily close vs 20-day average, big_trend R6) and always-long, same fills.
- Random: the same number of fake releases on non-release days (same year, same weekday and clock), same construction.
- Yardstick 1,100 pips a month; max drawdown (H1 marks); calendar quarters.

## C3 (2 cells: bounce 20, 40 pips)
- Large day: range >= 1.5 x mean range of the 20 days before (A). Level = (high+low)/2. Up candle = support, down = resistance.
  Close must be on the candle's side of the level (A).
- Touch: first minute in the next 5 daily bars where bid reaches the level. Bounce = +X from the level before -X (bid).
  Neither by data end = dropped. Trade pips: limit at the level (filled at ask/bid touch), target X, stop X, costs.
- Random: a random day of the same year, level at the same distance from that day's close, same side, same rules.

## C4 (2 cells: bounce 20, 40)
- Weekly (NY 17:00 Sunday to Friday) H/L/C of last week: P=(H+L+C)/3, R1=2P-L, S1=2P-H, R2=P+(H-L), S2=P-(H-L),
  R3=H+2(P-L), S3=L-2(H-P). (A: classic formula; R4/R5 not used.)
- First touch of each level in the week, from the side of the week's open. Same bounce and trade rules as C3.
- Random: a random week of the same year, level at the same distance from that week's open.
- "Pivot and trendline both broken" is skipped: no trendline rule given, and it was on DXY (no data here).

## C5 (4 cells: S&P / Nikkei x fall <= -1% / -2%, close to close)
- FRED SP500, NIKKEI225. Fall on date d: short USDJPY from 18:00 NY of d to 16:55 NY of the next FX day (A: times; the
  close is not used before it is public). Random: same side, same weekday, same year. Same-day correlation: info only.

## C6 (1 cell)
- FRED DFII10 above / below its 20-day average = long / short, used from the next trading day (as `rates_direction`).
  Random: `big_trend` control (same changes at random daily closes) and shift control. Beside the price rule.

## C7 (8 cells)
- Trading day = daily bar ending Mon-Fri. Last 3 and first 3 of each month (the two windows, separately) vs other days:
  (a) mean daily range in pips, (b) mean buy pips (open to close after spread and 0.5).
- Last trading day of the month: London 15:00-16:00 and 16:00-17:00 (A): (a) mean absolute move, (b) mean buy pips.
- Random: the same number of days drawn from all trading days of the year. No trade rule was given: (a) is not a trade.

## C8 (3 cells: claim is LOWER than random)
- US federal holidays: 2022 02-21, 05-30, 06-20, 07-04, 09-05, 10-10, 11-11, 11-24, 12-26; 2023 01-02, 01-16, 02-20,
  05-29, 06-19, 07-04, 09-04, 10-09, 11-10, 11-23, 12-25; 2024 01-15. (A: list from memory; days with < 600 minutes of
  prices dropped.)
- (a) daily range, (b) efficiency |close-open|/range, (c) next day's move in the holiday's direction, pips before costs.
- Random: non-holiday days, same year and weekday. p = share of draws <= real.

## C9 (2 cells: target 100, 200 pips)
- Allowed side: C2 bias and the price rule agree.
- Places, limit orders in that side: a live C3 level (5 days) or this week's pivot levels; the order exists only while the
  price is beyond the level on the far side (above it for a buy). Each level fills once. One position at a time (A).
- Stop (he gave none, A): C3 level = the large candle's far end; pivot level = the next pivot level beyond (none beyond
  S3/R3, so no buy at S3 or sell at R3). Plus spread + 1 pip.
- Exit: stop, target, or the C2 bias leaving that side ("invalidation").
- Trades per week, pips per month, max drawdown.
- Random: for each trade a random minute of the same year when the allowed side was the same; market entry, same stop and
  target distance, same invalidation.

## Flags
- Flag = beyond the random mean (higher; C8 lower) in BOTH years, and for a trade also positive pips in both.
- 29 cells. With no edge about 0.25 x 29 = 7 cells would be flagged (cells overlap). Strict: p <= .05 both years (~0.07 cells).
