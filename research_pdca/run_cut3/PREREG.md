# PREREG run_cut3 (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any room, K decision, count or result of run_cut3 was computed. Already known: entry3, rr_place, run_cut, run_cut2 results (same data).
Run once. No number search. Row list closed. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Year 1 = to 2023-01-31, year 2 = from 2023-02-01. Half-years start 2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01.
Owner: 「利確が損切りの 2 倍以上ある時だけ入る って今あるの？」(M347).

## Materials
- K56 "Reward is at least 2 times the risk (RR 1:2 or better), computed from the entry, stop and target fixed before entry; below 2.0 there is no trade."
- K57 "The target is a real chart objective: the measured move of the pattern or the nearest major opposite support/resistance; it is not placed at an arbitrary distance just to reach 2.0."

## Unchanged
Sizes big / small / tiny (line frame 4h / 1h / 15m, shape frame 15m / 5m / 1m), bands, shapes, entries E2a, E2, E3, entry at next shape-bar open, costs, one open trade per band and one per
direction per entry minute: entry3. Exits: run_cut stairs + initial (far) stop on touch; run_cut2 N (shape-bar body close back through the neckline, next open), F3, W. No fixed target.

## K (room test at entry; designer's reading of K56, AI assumption). Long written; short mirrors.
- entry = ask at the entry minute's open (short: bid).
- T1 = near edge of the nearest opposite-role band of the line timeframe strictly ahead of entry (rr_place, as known at the entry minute).
  T2 = nearest (in price) swing high of the line timeframe already known at entry and strictly ahead of entry (rr_place; all swings since 2022-02-11, no age limit).
  place = the nearer of T1 and T2 (whichever exists). room = place - entry (pips; cost not subtracted).
- risk_neck = (entry - neckline) + 0.5 pip (the spread is already inside entry - bid neckline). May be <= 0.5.
- floor (AI assumption; number borrowed from the owner's Q6 「少し」= ATR x 0.5, which was said about the stop, not about this) = 0.5 x ATR14 of the shape timeframe at the signal bar.
  risk = max(risk_neck, floor). The floor is used only in the test; the exits are not moved by it.
- take only if room >= 2 x risk. No place ahead on either side = the ratio cannot be computed = not taken (K56: target fixed before entry).
- The test is applied to each signal before the one-open-trade rules (as W). So a refused signal does not block a taken one, and taken + refused need not equal RC+N.

## Rows (closed), per size x entry E2a / E2 / E3
RC+N (old); RC+N+K; RC+N+K+W; RC+N+K+F3; RC+N+K+F3+W; RC+N+notK (every signal K does not take, incl. "no place"; the no-place part is also counted inside it).
3 x 3 x 6 = 54 row cells (both years), x 3 periods = 162, plus 216 half-year cells.

## Before counting (else stop)
RC+N rows must equal run_cut2/tables/trades_{size}.csv trade by trade (side, minutes, pips). small E2 47 trades +252; tiny E2 as run_cut2.

## Counting
trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss, median risk and median room (pips, at entry; room over trades that have a place),
entries where the floor raises the risk, and (RC+N only) entries whose K decision the floor changes;
winners that went past the place = winners whose best exit-side price from entry to exit reached the place or more (also: winners whose exit price is beyond the place);
gave back = best price >= risk (above) and net <= 0; losses larger than risk;
trades per trading day and week; net without the 5 largest; four half-years;
random baseline: same count, buy/sell mix, holding time in shape bars, random start in the same year, 1,000 draws, seed 123: mean, 95th percentile, p.
Owner targets beside: small several a day (M200), big about 1 a week (M202).
"Taken beats refused": RC+N+K vs RC+N+notK, higher average net pips per trade in year 1 AND in year 2 (net also printed).
"Distinguishable from chance": p < 0.05/54 over both years AND both years net > 0. "Positive in every half-year": net > 0 in all four.
No row is called best without saying 54 rows were looked at (84 more in run_cut2 on the same data).

## Pictures (fixed now)
Small size, E2a, row RC+N+K, entry-time order, n trades, N = floor(n/8): trades 1, 1+N, ..., 1+7N (all if n < 8). Drawn by the study's own code.
「負けたら」 at the neckline = risk_neck; if the floor applied, the floored risk is also written; 「○倍」 = room / risk.

## Cut-off check
20 random trades (seed 123; 7 big, 7 small, 6 tiny; over all entries and rows): entry signal, T1, T2, floor, K decision rebuilt with all bars after the signal bar removed; W from bars cut at the first-bottom bar;
exit re-run with shape bars removed after the exit-signal bar and minute bars after the exit minute; identical.
