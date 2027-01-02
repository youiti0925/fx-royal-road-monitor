# PREREG situation2 (実験 / EXPERIMENT, description only; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any trade was split by any reading below. Already known: entry3 overall results and the situation (14 readings) splits. Not changed afterwards.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = entry before 2023-02-01, year 2 = from 2023-02-01.

## Trades
entry3/tables/trades_{small,tiny}.csv unchanged. E1-MM, E1-N, E2a-MM, E2-MM, E3-MM. net pips as there (costs paid).
T = entry minute. Every reading uses only bars closed at or before T. M1 = bid bars. "Minutes / hours back" count M1 or M5 bars that exist (weekends and gaps do not count).
A = the signal's line-frame ATR14 (small: H1 ATR14, tiny: M15 ATR14; no multiplier). Buys written, sells mirrored.

## A. Long approach (H = 3, 6, 24 hours)
net = close at the end of the shape bar of the first bottom/top, minus the M1 close H*60 M1 bars earlier. v = net x side / A. Not enough history = unknown.
- A{H}dir: with (v > 0: price was already moving the trade's way) / against (v < 0: the trade fades the move). Compare with vs against.
- A{H}size: |v| in terciles small / mid / large. Cut points from YEAR 1 unique signals only, per size and per H, applied unchanged to year 2. Compare large vs small.
- A{H}hard (the cross of the two above; the designer's observation "bought after a hard fall"): hard-against (against AND large) / other. Compare those two.

## B. Position at entry (price = last M1 close at T; 0 = low, 1 = high; sells use 1 - position)
- Bday: range so far of the NY 17:00 day. Bweek: that day plus the previous 4 weekday NY days (unknown if fewer than 4).
  lower (< 1/3) / middle / upper (> 2/3). Compare lower vs upper.

## C. Clock
- C1 session by entry time JST: early 07-09, Tokyo 09-15, London 15-21, NewYork 21-02 (incl. US data times), late 02-07 (start included, end excluded).
- C2 weekday of the NY 17:00 trading day (Mon..Fri; so a Saturday early morning JST counts as Fri).
  Each category is compared with all other trades (category vs rest): 5 + 5 comparisons.

## D. Big bar (a crude stand-in for news; NOT a news calendar)
M5 bars from M1. Big = range > 3 x mean range of the previous 288 M5 bars (24 h of trading; the bar itself excluded). 3 x is an AI assumption.
Minutes from the close of the last big bar to T (clock minutes): <30 / 30-180 / >180. Compare <30 vs >180.
No big bar yet or first 288 bars = unknown.

## Test
Comparisons: 9 (A) + 2 (B) + 10 (C) + 1 (D) = 22, x 5 entries = 110 combinations.
Pass = the same side of the comparison has higher net pips per trade than the other in all four cells (small y1, small y2, tiny y1, tiny y2). Empty side in any cell = fail. No minimum count; counts are printed.
Chance: 1,000 shuffles (seed 123): within size x year, the rows of readings (all together) are permuted over trades with one random key per signal. Report passes, shuffled mean, 95th percentile, share >= observed (also per family).
Stricter check, for passes only: the better side on its own has net pips > 0 in each of the four cells. Listed separately.
A pass is a hypothesis found on reused data, not a rule.
