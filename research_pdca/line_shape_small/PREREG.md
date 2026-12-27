# PREREG line_shape_small (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any small-version signal, count or result was computed. LS / LS2 (big version) results were already known. Run once. No number search. Not changed afterwards.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.

## What it is
LS / LS2 (line_shape, line_shape2) with every timeframe one step down and nothing else changed. The LS / LS2 / LT / watch_lines code is imported unchanged;
only the bars put into its slots differ:
| role | big (LS) | small (this) |
| line frame: two-touch lines (marks B), band widths (ATR), flip/break (K28), life, H state for noagainst, hold-exit swings and body close | H4 | H1 |
| swing lines (every swing high/low, marks B) | daily | H4 (same H4 bars as the big version) |
| shape frame and clock for entry (bar close -> next minute) and random baseline | M15 | M5 |
H1 / H4 bars as scene4 load_bars makes them (H4 with the same Friday filter). M5 bars: the same builder as M15 (bid OHLC, UTC floor, ATR14).
Not built: the big version's second shape frame (H1 shapes) moved down (= M15 shapes).

## Rules (as LS PREREG, with H4 -> H1, D -> H4, M15 -> M5)
- Bands: watch_lines L1 (price held twice on H1) + L2 (H4 swing points); linked within 0.5 H1 ATR; role; flips on a K28 break (0.3 H1 ATR + next close); line ends on the break back.
- Shape (M5 marks B): two lows within 0.5 M5 ATR, both within a right-role band +/- 0.25 H1 ATR, price came from the right side, no whole M5 bar >= 1 H1 ATR beyond the far side;
  neckline = the high between; first close beyond neckline + 0.3 M5 ATR, next M5 close higher; mirror for shorts.
- Stop: lower low - 0.5 M5 ATR. One open trade per band, one per direction per entry minute.
- Entry "breakout": first minute after the confirming M5 bar. Entry "retest": within 12 M5 bars back to the neckline, then a bar closing beyond it in the trade direction; cancel if the stop is reached.
- Exits: hold (stop, or H1 body close through the last known H1 swing); tp (nearer of measured move and next opposite band; LS rule); mm (measured move); Q7 (next opposite band, measured move if none).
  mm, tp and Q7 also keep the stop and the H1 swing exit, as in LS / LS2.
- Variants: breakout x {hold, tp, mm, Q7} and retest x {mm, Q7}, each x {all, noagainst (skip if the H1 state is opposite)} = 12. "mm" for breakout entry is the LS2 measured-move target applied to the LS entry.
- Costs: FXCM bid/ask (ask >= bid + 0.4 pips) + 0.5 pips per trade. 10,000 units: 1 pip = 100 yen.

## Before counting
The same slot-filling function, given H4 / daily / M15, must reproduce LS-all-tp 12 / 9W 3L / +69, LS-all-hold 12 / -923 and LS-retest-mm 7 / +86, else stop.

## Counting
12 variants x (year1, year2, both) x (all, buy, sell) = 108 cells. Per cell: trades, wins (net pips > 0), losses, win rate, pips net and gross, yen, average win / loss, median stop pips,
median reward-to-risk at entry, trades per trading day and per week, total without the 5 largest, costs paid (gross - net).
Gross = the bid-to-bid move (spread and 0.5 pips not paid). Trading day = a weekday date (New York time + 7 h) with data, counted from the 15th H1 bar's close; per week = per day x 5.
Random baseline as LS: same side and holding time in M5 bars, random start in the same year, costs paid, 1,000 draws, seed 123: mean, 95th percentile, p.
Funnel as LS funnel.py plus signals, retest and trades. Band count and width described (no rule).
Owner targets to print beside the counts: small wave several a day (M200); big wave about 1 a week.

## Cut-off check
20 random entries (seed 123; 10 from breakout-mm, 10 from retest-mm trades): lines, bands, shapes, both targets rebuilt with all bars after the signal / bounce time removed; must be identical.

## Pictures (fixed before results)
Close-ups: breakout-mm all, both years in time order, n trades, N = floor(n/12) (1 if n < 12): trade numbers 1, 1+N, ..., 1+11N.
H1 overview strips: months 2022-06 and 2023-06; in each, days 1-10, 11-20, 21-end = 6 pictures; bands as known bar by bar, all breakout-mm and retest-mm entries in the period.
