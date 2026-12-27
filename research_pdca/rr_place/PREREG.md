# PREREG rr_place (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any count or result of this study was computed (entry3 results were already known). Run once. No number search. Not changed afterwards.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.

## Question
Owner: 「同じ幅はおかしいだろ？」. Stop and target are each a place on the chart (M257/M258); enter only when the target place is clearly farther than the stop place (K56: 2x or more).

## Unchanged from entry3
Sizes big / small / tiny, bands, shapes, entries E1 (AI ASSUMPTION, not in the materials, against CORE K33), E2a (diagnostic, not per K28), E2, E3, entry price (ask for buy, bid for sell, open of the first minute after the signal bar),
stop = lower low - 0.5 x ATR14 of the shape timeframe (owner Q6/M164; mirror for sells), no trade if entry is at or beyond the stop, one open trade per band and one per direction per entry minute, costs (bid/ask + 0.5 pips).

## Target places (long; short mirrors)
- T1: near edge of the nearest opposite-role band (line timeframe, as known when the entry minute opens) strictly above the entry price. (owner Q7/M162)
  If there is none: T1 has no place and the signal is not traded (neither taken nor refused); counted as "no place". entry3 fell back to the shape height here; this study does not (the shape height is not a chart line).
- T2 (reading of K57 「直近の主要S/R」, AI reading): the lowest price among ALL swing highs of the line timeframe (marks B = wave_marks reversal with K) already KNOWN at the entry (confirmed on a closed line bar) that lies strictly above the entry price.
  "直近" is read as nearest in price, not latest in time. No age limit; a high that was exceeded earlier is not removed. Swings only since 2022-02-11.
- T12 = the nearer to the entry of T1 and T2 (whichever exists).

## Rule RR
R = (target - entry) / (entry - stop) at the entry price (costs not in R). taken: R >= 2.0. refused: R < 2.0. Run for T1 and for T12. No other filter.
The one-open-trade rule is applied inside each group by itself (a refused signal does not block a taken one), so taken + refused need not equal an unfiltered run.

## Exits
- plain: target or stop only. No time exit, no swing-break exit (entry3's k14 is removed). Still open at the end of its year: closed at the last price ("end"). Stop checked first inside a minute; gaps fill at the open (as before).
- BE (NOT in the materials: K59 notes half-profit / break-even are not in them; AI ASSUMPTION, comparison only): once the exit-side price has moved 1 x the stop distance in favour, from the NEXT minute the stop is the entry price.

## Before counting (else stop)
entry3's E2 x MM and E3 x Q7 rows (all sizes, year 1, year 2, both: trades, wins, losses, net pips) reproduced with entry3's own run().

## Counting
3 sizes x 4 entries x 2 targets x 2 groups x 2 exits = 96 rows, each x (year 1, year 2, both) = 288 cells; plus 96 x 4 half-years = 384.
Per cell: as entry3 (trades, W, L, win rate, net pips, yen at 10,000 units, average win / loss, median stop and target pips, median R, break-even win rate = |avg loss| / (avg win + |avg loss|),
trades per trading day and week, net without the 5 largest, random baseline: same count, buy/sell mix, holding in shape bars, random start in the same year, 1,000 draws, seed 123: mean, 95th, p).
Owner targets beside: small several a day (M200), big about 1 a week (M202).
"Distinguishable from chance": only taken x plain rows count (24 = 3 x 4 x 2); needs p < 0.05 / 24 AND net positive in both years.
"Taken beats refused": higher average net pips per trade in year 1 AND in year 2 (net pips also printed). Said per size x entry x target, plain exit.

## Cut-off check
20 random entries (seed 123; 7 big, 7 small, 6 tiny; drawn from the four entries' signals together): bands, that entry's signal list up to the signal, stop, T1, T2 rebuilt with all bars after the signal bar removed; identical.

## Pictures (fixed before results)
Small size, T1, plain exit, taken list of the entry with most taken trades (both years; tie order E1, E2a, E2, E3). n trades in time order, N = floor(n/8): trades 1, 1+N, ..., 1+7N (all if n < 8).
