# PREREG axis_count (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any label, count or split result was computed. Already known: all run_cut2 / triple_dir / dir_label results on this window (no single ground beat random).
Run once. No number search. Closed list. Data: USDJPY 2022-02-11..2024-01-31 only (bid bars). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
NO FILTER: every no-filter shape trade of triple_dir (row "none") is only labelled.

## Trades (unchanged, triple_dir / run_cut2)
Small = lines on H1 bars (entry3 bands), shape M5. Big = lines on H4 bars, shape M15. Entries E1 (AI ASSUMPTION, not in the materials), E2a, E2. Exit RC+N, costs, one trade per band.
Before anything else: the lists must equal triple_dir/tables/trades_{size}.csv rows "none" trade by trade, and small E1 = 184 trades / +34; else stop.

## Labels (only what is known at the signal bar's close T)
- B (shape): always present.
- dir: dir_label L1 on H4, swings 2 x ATR14, at the last H4 bar ended <= T: up / down / BRK-up / BRK-down / none. D ground = L1 up for a buy, down for a sell. BRK and none are NOT "with".
- A: H4 swing list (2 x ATR14, alternating) as known at T. Buy: leg end = the latest known swing HIGH whose H4 bar ended <= the start of the shape's second-bottom bar; leg start = the swing low just before it in the list. Sell mirrored.
  retracement % = (end - p2) / (end - start) x 100, p2 = the shape's second bottom (top). A = 50 <= % <= 61.8. A-wide = 38.2 <= % <= 78.6 (AI assumption, shown apart). No such leg = A absent, % unknown.
- C (flip): line-timeframe bars (small H1, big H4) that ended at or before the start of the first-bottom bar; band = the signal's lo..hi. Buy: r = the latest close below lo. Walking back from r while close <= hi (the stretch on the other side), at least 20 closes are below lo (AI assumption: 20), and after r at least one close is above hi. Sell mirrored.
  K36's "held twice" and "broken strongly" are NOT checked by C.

## Splits (closed; per size x entry; year 1, year 2, both)
(1) n3 = number of {A, C, D} present: 0,1,2,3 (the parent task's count).
(1m) materials' K29/K30 axis count = B + A + C (1,2,3). Direction is not one of the K29 axes.
(2) A, C, D each present vs absent.
(3) A present vs absent beside A-wide present vs absent.
(4) retracement % bins: unknown, <0, 0-10, ... 90-100, >=100; trades, wins, net pips (both years, and each year).
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss. Per week = trades / (weekdays of the period / 5). Targets: small several a day, big about 1 a week.
L1 state counts are printed.

## "More grounds go with better results"
Statistic: least-squares slope of net pips per trade on the count (n3; also the materials' count). Shuffle: counts permuted among trades inside each year, 1,000 draws, seed 123; p = share of draws with slope >= observed (both years = slope of the pooled trades under the same within-year shuffles).
Answer YES for a size x entry only if slope > 0 AND p < 0.05 in BOTH years; otherwise NO (the slope signs are printed too).
12 size x entry x count tests x (year 1, year 2, both). The three entries and two counts share trades: not independent.

## Pictures (fixed now)
Pool = all trades of both sizes and three entries, one per (size, signal bar, side), keeping the first entry in E1, E2a, E2. Group "three" = n3 = 3, group "zero" = n3 = 0. Sorted by entry time (then size), n trades, N = floor(n/3): trades 1, 1+N, 1+2N. Fewer than 3: all.
Upper: H1 up to the entry, >= 5 days and long enough to show the leg. Lower: the shape frame (M5 small, M15 big) with the trade.

## Cut-off check
20 random trades (seed 123, over 2 sizes x 3 entries): signal, dir, leg, %, A, A-wide, C and the exit rebuilt from data cut at T (exit: cut at the exit minute). Identical.
