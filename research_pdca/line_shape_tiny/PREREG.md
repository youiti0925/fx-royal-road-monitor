# PREREG line_shape_tiny (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any tiny-version signal, count or result was computed. The big (line_shape, line_shape2) and small (line_shape_small) results were already known.
Run once. No number search. Not changed afterwards.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.

## What it is
line_shape_small with every slot moved one more step down and nothing else changed (owner's M171 example 「1 時間足で波を見て、1 分足で入る」).
line_shape_small/code/small.py slots(), trades() and the LS / LS2 / LT / watch_lines code are imported unchanged; only the bars differ.
| role | big | small | tiny (this) |
| line frame: two-touch lines (marks B), band widths (ATR), flip/break (K28), life, state for noagainst, hold-exit swings and body close | H4 | H1 | M15 |
| swing lines (every swing high/low, marks B) | daily | H4 | H1 |
| shape frame and clock for entry (bar close -> next minute) and random baseline | M15 | M5 | M1 |
M15 / H1 bars as scene4 load_bars makes them (bid OHLC, UTC floor, ATR14). M1 bars: the same builder as small's M5 with a 1-minute floor.

## Rules (line_shape_small/PREREG.md with H1 -> M15, H4 -> H1, M5 -> M1)
- Bands: L1 (price held twice on M15) + L2 (H1 swing points); linked within 0.5 M15 ATR; role; flips on a K28 break (0.3 M15 ATR + next close); line ends on the break back.
- Shape (M1 marks B): two lows within 0.5 M1 ATR, both within a right-role band +/- 0.25 M15 ATR, price came from the right side, no whole M1 bar >= 1 M15 ATR beyond the far side;
  neckline = the high between; first close beyond neckline + 0.3 M1 ATR, next M1 close higher; mirror for shorts.
- Stop: lower low - 0.5 M1 ATR. One open trade per band, one per direction per entry minute.
- Entry "breakout": first minute after the confirming M1 bar. Entry "retest": within 12 M1 bars back to the neckline, then a bar closing beyond it in the trade direction; cancel if the stop is reached.
- Exits: hold (stop, or M15 body close through the last known M15 swing); tp (nearer of measured move and next opposite band); mm (measured move); Q7 (next opposite band, measured move if none).
  mm, tp and Q7 also keep the stop and the M15 swing exit.
- Variants: breakout x {hold, tp, mm, q7} and retest x {mm, q7}, each x {all, noagainst (skip if the M15 state is opposite)} = 12.
- Costs: FXCM bid/ask (ask >= bid + 0.4 pips) + 0.5 pips per trade. 10,000 units: 1 pip = 100 yen.

## Before counting
The same code path (slots()) given H1 / H4 / M5 must give breakout-mm-all 46 trades / +88 net pips and retest-mm-all 18 / +134, else stop.

## Counting
12 variants x (year1, year2, both) x (all, buy, sell) = 108 cells, plus 12 variants x 4 half-years = 48 cells.
Half-years by entry time: 2022-02-11..07-31, 2022-08-01..2023-01-31, 2023-02-01..07-31, 2023-08-01..2024-01-31 (trades are the yearly runs, only grouped).
Per cell: trades, wins (net > 0), losses, win rate, net / gross / cost pips, yen, average win / loss, median stop, median reward-to-risk at entry, median holding time, trades per trading day and week,
net without the 5 largest, net if each trade cost 0.5 pips more. Trading day = weekday date (New York time + 7 h) with data, from the 15th M15 bar's close.
Random baseline: same count, buy/sell mix and holding time in M1 bars, random start in the same year, costs paid, 1,000 draws, seed 123: mean, 95th percentile, p.
Funnel as line_shape_small. Owner targets to print beside counts: small wave several a day (M200); big wave about 1 a week (M202).

## Cut-off check
20 random entries (seed 123; 10 from breakout-mm, 10 from retest-mm): lines, bands, shapes, both targets rebuilt with all bars after the signal / bounce time removed; must be identical.

## Pictures (fixed before results)
- Close-ups (M1): breakout-mm all, both years in time order, n trades, N = floor(n/12) (1 if n < 12): trade numbers 1, 1+N, ..., 1+11N.
- M15 overviews: one week per year, 2022-06-06..2022-06-10 and 2023-06-05..2023-06-09 (New York trading days; the second Monday of June), bands as known bar by bar, all breakout-mm and retest-mm entries.
