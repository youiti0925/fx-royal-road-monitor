# PREREG wave_pick2 (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any wave_pick2 count, picture or split. Already known: wave_pick (R2/R3 keep a fall after 98% of it was won back) and axis_count / triple_dir results on this window. Run once. No number search. Closed list.
Data: USDJPY 2022-02-11..2024-01-31 only. Year 1 = to 2023-01-31, year 2 = from 2023-02-01.

## Part 1: rules
R2, R3: wave_pick/code/wp.py unchanged (H4 swings 2x / 3x ATR14).
R2x (R3x) = R2 (R3) plus, at each H4 close, after the usual start-moving step:
- retracement of the H4 close = (end - close) / (end - start), end = most extreme price from the start to this bar. If > 78.6% (body close; the wick does not count), the wave is void.
- New wave = the counter-move: opposite direction, start = the old wave's end (that extreme), end = the most extreme price after it (the same H4 bar if the extreme is this bar), growing as before (same start-moving rule).
- At most one void per H4 close. A close beyond the start is also beyond 78.6%, so the old 'drop, then wait' rule never fires in R2x / R3x.
- Between H4 closes only the end grows (H1 bars), as in wave_pick.
Counts (H1 bars, as wave_pick): valid share, median size / days, new waves per month, number of voids, share of bars per retracement band of the H1 close (<0 / 0-38.2 / 38.2-50 / 50-61.8 / 61.8-78.6 / 78.6-100 / >=100).

## Part 2: pictures
The 12 wave_pick times, two panels: い = R2x, う = R3x. docs/research/round141/wave_{end,mid}_1..6.png.

## Part 3: pullback ground with the fixed wave (R2x and R3x)
Trades: axis_count's lists unchanged (triple_dir row "none"; small and big; E1 = AI assumption, E2a, E2; exit RC+N, costs). Must reproduce triple_dir trade by trade, small E1 184 / +34, else stop. No filtering of the lists.
At entry (signal bar close T): direction and start = wave state at the last H4 close <= T. p2 = the shape's second bottom (buy) / top (sell).
End = most extreme shape-frame price (M5 small, M15 big) from the start H4 bar up to (not including) the p2 bar. retracement = (end - p2) / (end - start).
Groups (one per trade): no wave (none, or no leg before p2); against the wave (trade side != wave direction); with the wave: <0, 0-38.2, 38.2-50, 50-61.8 (both ends included = "pullback entry", materials K31), 61.8-78.6, >78.6.
Per group x year 1 / year 2 / both: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss, per week (weekdays / 5). Targets: small several a day, big about 1 a week.
Shuffle: statistic = mean pips of 50-61.8 minus mean pips of all other trades of the list; 'in zone' labels permuted inside each year, 1,000 draws, seed 123; p = share >= observed.
"Is the zone better than the other bands in both years": YES for a list only if in year 1 AND year 2 the zone's mean pips/trade is above each of: 0-38.2, 38.2-50, 61.8-78.6, against the wave (empty group skipped; empty zone = NO). Beating 'the rest' is shown separately.
Cells = 2 rules x 6 lists x 8 groups x 3 periods = 288, plus 36 p-values.

## Pictures of trades
Small, E1 list, R2x, group 50-61.8, sorted by entry time, n trades, N = floor(n/4): trades 1, 1+N, 1+2N, 1+3N (fewer than 4: all). Upper: H1 up to entry, >= 5 days, arrow and band. Lower: M5 with the trade and result. docs/research/round141/trade_1..4.png.

## Cut-off check
20 random H1 times (seed 123): R2, R3, R2x, R3x wave identical with later minute data removed. 20 random trades (seed 123): group and retracement rebuilt from data cut at T, identical.
