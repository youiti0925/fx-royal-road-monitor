# News surprise vs forecast on USDJPY (experiment). Written before any outcome of this folder; no tuning after

Another trader's method (ユーちぇる: US data vs forecast gives direction), separate from the owner's royal road.
`study_gate.py` not passed, no picture approved. Outcomes 2022-02-11..2024-01-31; y1 to 2023-01-31, y2 from 2023-02-01.
USDJPY is read only before 2024-02-01 (same loader as `../yucheru_claims`). "(A)" = assumption by the AI.

## Data
- Forecast and actual: Hugging Face mirror of the Forex Factory calendar (`SOURCES.md`). "Forecast" is FF's consensus as
  stored in a later scrape; it is not an archived pre-release snapshot.
- Release day/time: the file's clock is broken for part of the rows. Day = file UTC day, +1 if its hour >= 18 (not for FOMC).
  Time = 08:30 NY (CPI, jobs, retail), 10:00 (ISM), 14:00 (FOMC). CPI/jobs/retail days checked against ALFRED: all match.
- Core CPI y/y: no forecast obtained, not used.

## Surprise sign (+ = dollar positive)
- s(series) = sign(actual - forecast) as published (rounded); unemployment rate reversed: sign(forecast - actual).
- One event per release. Release sign = sign of the sum of its series signs; 0 = no signal (A: equal votes).
  CPI: core m/m, m/m, y/y (higher = +). Jobs: payrolls (higher = +), unemployment (lower = +). Retail: headline, core
  (higher = +). ISM manufacturing, ISM services: one series each (higher = +). FOMC: rate above forecast = +.
- ALL = every release above. MAJOR = CPI, jobs, FOMC (the events of `yucheru_claims`).

## Fills
- p0 = bid close of the minute before the release. Buy at ask, sell at bid (spread floor 0.4), +0.5 pip per position, no swap.
- "N days" = same NY clock time N weekdays later. Unconditional / random = same side, same weekday and NY clock, a day of the
  same year without any of these releases. 1000 draws, seed 1; p = share of draws >= real.

## S1 direction (before costs, bid to bid). 5 horizons x 2 pools = 10 cells
- 30m: p0 to the bid close of minute 30. rest of day: open of minute 31 to 16:55 NY (A). 1/3/5d: open of minute 31 to N days.
- Hit rate = share with sign(move) = s (move 0 = miss). Pips = sum of s x move. Both beside the random days.
- Listed, not flagged: each release type; core m/m alone, payrolls alone.
- The price-proxy (first-30-minute sign) is put beside it on the same events for rest of day and 1/3/5d.

## S2 trade. 3 exits x 2 versions x 2 pools = 12 cells
- Entry: open of minute release+5, side s. Exit after 1/3/5 days.
- S2a: also out when p0 is retraced; if the price at entry is not beyond p0 on side s, no trade (material already dead).
- S2b: time exit only.
- Proxy beside: `yucheru_claims` C1 follow (side = first 30 minutes, entry +31, stop p0), same events (releases with s != 0,
  and also all releases of the pool). Random: same side/clock/weekday, same stop distance (S2a), same exit.
- Total pips, per trade, win %, max drawdown of closed trades (by exit time), pips/month = total / 23.7 months (per year:
  its own months) beside 1,100. Trades may overlap; 1 unit each.

## S3 disagreement. 2 cells (1d, 3d), ALL; MAJOR listed
- Events with s != 0, sign(p30 - p0) != 0 and different. From the open of minute 31: does the s side or the price side win
  over 1 / 3 days (bid to bid). Cell = surprise side pips and win rate beside random days.

## S4 bias state. 2 cells (combined, surprise alone)
- Bias = s of the latest MAJOR release, from its minute +5 until the next MAJOR release's +5 (s = 0 there: flat).
  No full-retrace exit. State before the window from the last release before it.
- Price rule = daily close vs 20-day average (`big_trend` R6). Combined = position only when both agree.
- Pips/month, max drawdown, trades. Reference (not flagged): price rule alone, proxy news bias (C2) alone and combined.
- Random: the same signs placed on non-release days of the same year, weekday and clock.

## Flags
- 26 cells. Flag = beyond the random mean in BOTH years (and positive pips in both for trades; S1 judged on pips).
  With no edge about 0.25 x 26 = 6.5 cells would be flagged (cells overlap, so clumps are likely). Strict: p <= .05 both years
  (~0.07 cells).
