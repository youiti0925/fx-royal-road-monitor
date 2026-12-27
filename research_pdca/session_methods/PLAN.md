# Session / level methods of other traders: plan (written before any outcome was computed)

**EXPERIMENT on other people's methods. Separate from the owner's royal road. `study_gate.py` not passed, pictures not
approved.** USDJPY, entries 2022-02-11..2024-01-31 (y1 to 2023-01-31, y2 from 2023-02-01), data < 2024-02-01
(`own.load()`). Development years, already used. No tuning after results. "A:" = assumption (not in the source).
Sources = `docs/research/youtube_methods/videos/`; M16, M18, M21 pages re-read 2026-12-27 through a summarising tool.

## Common
- Bid/ask from 1m data (ask floor bid+0.4 pip). Signals on bid. Fill = open of the minute after the signal bar closes.
  Stop first in a shared minute; stop gap fills at the open. Time exit = first 1m open at/after the time.
  Extra cost +0.0 / +0.5 (main) / +1.0 pip. A: open at data end = last close.
- Buys and sells exact mirrors. A: trade days Monday-Friday of the session date.
- A: a "break" whose candle is not named in the source = first 1m CLOSE beyond the level.

## Methods
- **S1 (M20)** "Tokyo range 09:00-15:00 JST; London 08:00-17:00 London: first 15-min CLOSE beyond range -> enter next
  open. Stop: other side of range. No target: exit at London close. Max 1/day." London = Europe/London local time
  (16:00-01:00 JST summer, 17:00-02:00 winter; the source's hours, not 16-24). No trail (optional in source).
  A: no trade if fill already beyond the stop. **S1b** (task): stop = range middle.
- **S2 (M22)** "Box: first London hour, or Tokyo 9-15 JST. Break either direction; stop = one box width, target 1x or 2x
  width; flat at date change; max 1 long + 1 short/day." A: Tokyo box (London-hour box not tested). A: break window
  15:00 -> 24:00 JST; date change = 00:00 JST. A: stop/target measured from the fill. Rows S2x1, S2x2.
- **S3 (M16)** 「東京市場（9:00～11:30）の最高値と最安値を記録する」「欧州時間（15:00以降）にそのレンジをブレイクしたらエントリー」
  「損切り：20pips程度」「利確：30～50pips」. A: window 15:00-24:00, flat 24:00 JST, one trade a day. Rows t30, t50.
- **S4 (M21)** 3-minute chart; "The 5:54 AM PKT candle" (= the 9:54-9:57 JST 3m bar); "First confirmation at 6:30 AM PKT,
  then every 15 minutes until 8:30 AM PKT" (10:30..12:30 JST); "Clean break above/below the magic candle's range";
  "Stop-Loss: Opposite side of the Tokyo session high/low"; R:R 1.5. A: clean = the last closed 3m bar at a checkpoint
  is wholly outside the range. A: Tokyo high/low = 09:00 JST to the checkpoint. A: first clean break only (1/day).
  A: the source gives no time exit; flat at New York 17:00 of that day.
- **S5 (M10)** "Price goes from below the middle to +1σ: buy. Stop: back to middle. Target: touch of 2σ." M5 and M15.
  A: 20-bar SMA and population SD on bid closes. A: signal = first close >= +1σ after a close below the middle.
  A: stop and target are touches of the last closed bar's bands (moving). A: no trade if fill is already past either.
  One position at a time per frame. All hours.
- **S6 (M12)** "flat narrow bands = no trade; when they open, enter in that direction." Task: A: squeeze = width (±2σ) in
  the lowest 20% of the last 100 bars; follow the first close outside ±2σ. A: the squeeze stays armed 20 bars.
  Stop = touch of the middle band (moving). Exit = a frame bar closes back inside 1σ (next minute open). M5, M15. One at a time.
- **S7 (M02/M03/M05/M09)** "sell when an obvious recent low breaks, buy when a recent high breaks." A: levels = previous
  day's high/low (New York 17:00 day) and the latest confirmed daily swing high/low (5 bars each side). First 1m close
  beyond, once per level (the previous-day level once per day; a swing level once ever). A: same minute and side = one
  trade. A: stop 10 pips, target 20 pips (task; M02 gives neither). Overlap allowed. No time exit.
  **S7b**: M03's own sizes: target "typically 1-2 pips" (A: 2), stop "occasionally >5 pips" (A: 5).
  M09's trendline is not coded (line drawing is judgment).
- **S7r (M29/M32 reverse)** same break events; A: first M5 close back inside the level within 60 minutes of the break ->
  trade against the break. A: stop = spike extreme since the break + spread + 1 pip. Target = range middle (task);
  A: range = previous day for previous-day levels, last swing high-low for swing levels. No trade if fill is past it.
- **S8 (M18)** SKIPPED, not codeable: the page gives only parameter names (「勢いを測る本数（直近6本）」「前日と逆向き」), no
  definition of momentum or of what is opposite to what.
- **S9 control** = matched random for every row: 1000 draws per entry from the same year, side and JST hour, same
  stop/target pip distances and same time exit (S5/S6: same moving-band exits, drawn only from minutes where those exits
  are not already triggered). Mean, 95th, p = share >= real.

## Reporting
- Cells: S1, S1b, S2x1, S2x2, S3t30, S3t50, S4, S5M5, S5M15, S6M5, S6M15, S7, S7b, S7r = 14, x 2 years (S8 none).
- FLAG only if at +0.5 total > 0 AND above the random mean in BOTH years. With no edge at most about 14/4 = 3.5 cells would
  be above random twice (fewer also positive).
- Extra columns: daily trend filter (last closed daily close above its 20-day SMA = buys only, below = sells only),
  applied to the taken trades (not a new search). Owner's yardstick 1,100 pips a month; small trades: several a day.
- Max drawdown on closed trades. Cards (seed 92, before/after): flagged cells, else the two least bad (highest minimum of
  the two years' pips per trade at +0.5, >= 10 trades each year).
