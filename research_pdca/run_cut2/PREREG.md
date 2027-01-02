# PREREG run_cut2 (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any exit, count or result of run_cut2 was computed. Already known: entry3, run_cut (RC) and situation2 results.
Run once. No number search. Variant list closed. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Year 1 = to 2023-01-31, year 2 = from 2023-02-01. Half-years start 2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01.

Owner: 「自分が信じてる方向に伸びる分にはいいよ、逆にいったら引かないとだめだろ」(M344) 「それプラス勢いないときは撤退だろ」(M345) 「損切りそんなに下にして損させたいの？」(M346).

## Unchanged
Shapes, bands, sizes, bars (shape frame M15 big / M5 small / M1 tiny), entries E1 (AI ASSUMPTION, not in the materials), E2a, E2, E3, entry at next bar open, costs
(bid/ask, ask >= bid + 0.4 pips, + 0.5 pips), one open trade per band and one per direction per entry minute (applied per entry x row, so trade lists differ between rows):
research_pdca/entry3/PREREG.md. RC exit: research_pdca/run_cut/PREREG.md (stairs; initial stop on touch; year end closes).
Long written, short is the mirror.

## N (near stop; designer's reading of K36 / K33 / K53, AI assumption)
E2a, E2, E3 only. At each shape-bar close from the entry bar on: bid close < neckline (the signal's neckline, no buffer; a wick alone does not count) = the break failed;
exit at the next bar's open. The far shape stop stays active on touch. The RC stairs stay. E1: N is not applied (row RC+N of E1 equals RC).
"N distance" = entry price - neckline (E1: entry - initial stop), in pips, before the 0.5 pip extra cost. It can be <= 0 if the entry opens beyond the neckline (counted).

## F rows (each alone on top of RC+N; all AI assumptions). "Entry bar" = the shape bar that opens at the entry minute.
F1 stall: n = number of shape bars from the first bottom's bar to the entry bar. At the close of the n-th bar after the entry bar (once, only then): if no bar after the entry bar
  had a bid high above the entry bar's bid high, exit at the next open. (short: bid low below the entry bar's low)
F2 MACD: MACD(12,26,9) on shape-bar bid closes (EMA, adjust=False, first 34 bars unused), histogram signed in the trade's direction. At a shape-bar close: the signed histogram
  fell at each of the last 3 closes (all 3 closes at or after the entry bar's close) and none of those 3 bars made a new extreme since entry (bid high above every earlier bar from the entry bar on):
  exit at the next open. Whether the histogram was on the trade's side at the signal bar is counted, not used.
F3 deep giveback: best open profit = best minute bid high (short: best ask low) from the entry minute through the bar, minus entry. Armed once best >= N distance (and > 0).
  At a shape-bar close: if armed and bid close < entry + best / 2, exit at the next open.
Label when several close tests fire on one bar: levels first (the higher of stairs / neckline for a long), then F.

## W (flow filter; hypothesis from situation2 on reused data, AI assumption)
The situation2 A24dir reading unchanged: v = (bid close of the first-bottom shape bar - M1 close 1,440 M1 bars earlier) x side. Skip the signal if v < 0. Unknown (not enough history) is kept.
(It is measured up to the first bottom, not up to the entry.)

## Rows (closed): RC, RC+N, RC+N+F1, RC+N+F2, RC+N+F3, RC+N+W, RC+N+F3+W
## Before counting (else stop)
RC rows must equal run_cut/tables/trades_{size}.csv trade by trade (side, minutes, pips); small E2 45 trades +281, tiny E2 237 / -711.

## Counting
3 sizes x 4 entries x 7 rows = 84 cells per period (year1, year2, both = 252), plus 336 half-year cells.
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss, largest loss, median N distance, gave-back against the initial stop
distance (run_cut's definition) and against the N distance (MFE >= 1 x and net <= 0), trades per trading day and week, net without the 5 largest,
random baseline (1,000 draws, seed 123; same count, buy/sell mix, holding time in shape bars, random start in the same year, costs paid): mean, 95th percentile, p.
"Distinguishable from chance" only if p < 0.05/84 over both years and both years positive. "Positive in every half-year": net > 0 in all four.
Targets printed beside: small several a day, big about 1 a week.

## Pictures (fixed now)
Small size, E2, row RC+N+F3, entry-time order, n trades, N = floor(n/8): trades 1, 1+N, ..., 1+7N.

## Cut-off check
20 random trades (seed 123; 7 big, 7 small, 6 tiny; over all entries and rows): entry signal rebuilt with all bars after the signal bar removed; W value from bars cut at the first-bottom bar;
exit re-run with shape bars removed after the exit-signal bar and minute bars after the exit minute; identical.
