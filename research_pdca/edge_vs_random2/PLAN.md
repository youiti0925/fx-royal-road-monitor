# Plan: the owner's other ideas with the same stick (written before computing)

Experiment (M230, M243). Not the royal-road result; `study_gate.py` not passed. USDJPY, entries 2022-02-11..2024-01-31
(y1 to 2023-01-31, y2 from 2023-02-01). 1-minute bid/ask read only up to 2024-01-31. Nothing is chosen or tuned.
Every number marked (AI) is an AI assumption, not from the owner's material.

## Common
- "Has an edge": n >= 10 in each year, diff from baseline same sign in both years, p <= 0.01 both from the 1000 random
  draws AND with entries clustered by week. "worse" = same with a negative sign.
- "Makes money" is a separate column: mean pips after real spread > 0 in both years.
- Pips: 1 pip = 0.01 yen, fills on bid/ask, swap NOT included. Per year = total pips of that window year.

## A. Contraction then expansion (M213) (all definitions AI)
- Frames M15, H1, H4. Range_N = high - low (bid) of the last N bars, N = 8, 16, 32.
- Contraction: Range_N <= 10% (or 20%) quantile of the last 500 values of Range_N (current included). A new signal only
  N bars or more after the previous one. 18 lists.
- Expansion measure: range of the next N bars / median of those 500 values ("usual"). Also in pips.
- Orders at the signal close: buy stop = high + 0.1*R (triggers on ask), sell stop = low - 0.1*R (on bid), R = Range_N.
  First fill cancels the other. Both in one minute = a loss on the buy side. Gap through the level fills at the open.
- Stop = opposite edge (long: low, on bid; short: high, on ask). Target from the trigger level = 1R, 2R, or
  "sym" = the stop distance (1.1R). Stop may hit in the fill minute, target may not; same minute both = stop.
- Time limit: 3N bars from the signal, for filling and holding; then closed at market. Windows past the data end dropped.
- Triangles: deck_wave/code/both.py (SYM, WEDGE, FLAT_TOP, FLAT_BOTTOM, first_plain) on the 6 ladders, rebuilt on data
  cut at 2024-01-31; big ones compared with tables/both_scenes_big.csv. Window = shape width. Rows per ladder, big, small:
  (a) "outer": the recipe above on the shape's high / low; (b) "lines": the table's own atr03 triggers (K28), stop =
  the other line, target = 1x / 2x shape height or the stop distance.
- Baseline: for each signal 1000 random bars of the same frame, same UTC hour and half-year, same orders around the
  window ending there (same length, its own high/low). (b): the same price distances from that bar's close.
- Measures tested: next range / usual, fill rate, win rate (net pips > 0), net per trade in R (R = stop distance).
  Pips are reported, not tested (pip size scales with the window).

## B. Holding several days with the big flow
- Lists: (1) big-wave main-line list (core_rows lists, H4>M15 + H1>M15, one per scene);
  (2a) first touch of the 50-61.8% zone of an H4 wave (zonefirst, H4>M15, margin 0; push / turn / swing separately);
  (2b) the same on daily waves (same code, wave frame D, only the daily direction required, AI);
  (3a) first 4h bar closing in the daily direction (body and close vs previous close, AI) after the daily push low/high
  reference has just been newly set; (3b) the same after a daily direction flip only (AI);
  (4) every Monday 00:00 UTC (AI) in the direction of the last closed daily bar.
- Entry = next 1-minute open. ATR = daily ATR14 of the last closed NY day. H = 1, 3, 5, 10, 20 NY trading days.
- Measures: signed bid move (close to close) / ATR after H days (tested), pips after spread for the same hold (money),
  symmetric target/stop k = 1, 2 daily ATR, no time limit, unresolved dropped.
- Baseline "same direction": random M15 bars, same side, same "daily direction = side" flag, same UTC hour, half-year.
  Baseline "unconditional": random side, same hour and half-year. filter_earns = same-direction minus unconditional.
- Holdings overlap for many weeks, so week clustering still understates the error at 10 and 20 days.

## C. Time of day (reference, not in the owner's material) (sessions AI)
- Sessions, UTC: Tokyo 00-07, London 07-13, New York 13-21; rollover = 17:00-18:00 New York time (taken first).
  Other hours not counted.
- Lists: main-line small entries (core_rows lists, small ladders pooled); zone touch small (push / turn / swing).
- Symmetric test k = 1, 2, 3 entry-frame ATR14 as in edge_vs_random; baseline matched on side, daily+4h agree, UTC
  hour, half-year and the same session.

## Changed after the first run (no result was looked at)
Triangle shapes are found on the entry frame only, so H4>M15 and H1>M15 (and the other pairs) were the same scenes.
Rows are per entry frame instead: M15 (big), M5, M1, small (M5+M1).
