# PREREG situation (実験 / EXPERIMENT, description only; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any trade was split by any reading. Already known: entry3 overall results (not these splits).
Not changed afterwards. No reading, bin or threshold is added later. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Year 1 = entry before 2023-02-01, year 2 = from 2023-02-01.

## Trades
entry3/tables/trades_small.csv and trades_tiny.csv, unchanged. Entries: E1-MM, E2a-MM, E2-MM, E3-MM, E1-N. net pips as in those files (costs paid).
Line / shape timeframes: small H1 / M5, tiny M15 / M1. A = the signal's line-frame ATR14. All readings use only bars closed at or before the entry minute
(5 and 7 use bars at or before the first bottom/top and band states known by then). "with" = same direction as the trade side; buys written, sells mirrored.

## Readings (14), bins, and the two bins compared (first vs second)
1a Dow (marks B, k=2, equal width 0.5 ATR) one timeframe above the lines (small H4, tiny H1): with / against / neutral. Test: with vs against.
1b Dow two above (small D, tiny H4): same.
2a SMA75 slope (sign of SMA75 now - one bar ago) on 12 x the shape timeframe (small H1, tiny M12): with / against. (On small this is the same as 2b.)
2b SMA75 slope on the line timeframe: with / against.
3a SMA20 vs SMA75 order, line timeframe: with (20 above 75 for a buy) / against.
3b Tangled: SMA20-SMA75 changed sign within the last 20 line bars (20 = AI assumption; materials give no number): no / yes.
4a MACD(12,26,9) histogram sign, line timeframe: with / against.
4b Histogram change from the previous bar: with (rising for a buy) / against.
5a Net close move over the 12 shape bars ending at the first bottom/top (close[i1] - close[i1-12]): with / against.
5b Size of that move: fast (> 2 A) / not fast (2 = AI assumption). Test: not fast vs fast.
6 Inside an open range_fix3 E2 box (H4; known and not yet closed out): yes / no.
7a Band role: original / flipped. Original = the role the band's oldest member line had the first time it appeared equals the trade's role.
7b Earlier touches of the band before the first bottom/top: 1 / 2 / 3+. A touch = a visit of line bars into [bottom - 0.25 A, top + 0.25 A], counted from the oldest member's first point;
   a new visit only after a whole bar 1 A outside. 0 counts as 1. Test: 1 vs 3+.
8 Day's range so far (NY 17:00 day, M1) already larger than the mean range of the previous 20 days (20 = AI assumption): no / yes.
Zero values / not enough history = "unknown" (Dow with no label yet, etc.): reported, left out of the test. A zero sign counts as "neutral".

## Test
A combination = reading x entry (14 x 5 = 70). It passes only if the SAME bin of the compared pair has the higher net pips per trade than the other in all four cells:
(small, year1), (small, year2), (tiny, year1), (tiny, year2). An empty bin in any cell = fail. No minimum count; the smallest bin count is printed.
Chance: 1,000 shuffles (seed 123). Within each size x year, the situation rows (all readings together) are permuted over the trades, using one random key per signal so entries that share signals move together.
Report: number of passes, mean and 95th percentile of passes under shuffling, share of shuffles with at least as many passes.
A passing reading is a hypothesis found on reused data, not a rule.

## Picture
One picture: the passing combinations; if none, the 3 nearest (most cells won by the same bin, then largest sum of per-trade differences).
