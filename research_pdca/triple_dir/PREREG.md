# PREREG triple_dir (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any direction label, filtered count or result was computed. Purpose: diagnosis, not a new candidate.
Already known: all run_cut2 results on this window (incl. the W rows), the wave_marks recognition figures, and that the W candidate failed its later-period check.
Run once. No number search. Row list closed. Data: USDJPY 2022-02-11..2024-01-31 only. Year 1 = to 2023-01-31, year 2 = from 2023-02-01. Half-years from 2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01.

## Unchanged (run_cut2)
Small = lines H1/H4, shapes M5. Big = lines H4/daily, shapes M15. Entries E1 (AI ASSUMPTION, not in the materials), E2a, E2. Exit RC+N (E1: N not applied), costs, one trade per band.
rc2.trade / rc2.run are imported unchanged; the run_cut2 worlds and signal caches are read. A direction filter removes signals BEFORE run (same place as W), so trade lists differ between rows.
Before anything else: RC+N trades of small and big must equal run_cut2/tables/trades_{size}.csv trade by trade (small E2 47 / +252, small E1 184 / +34), else stop.

## Direction (CORE K13; swing size is owner-undecided K16, which timeframe rules is owner-undecided K12: all below are AI assumptions)
Swings = wave_marks method B (reversal of 2 x ATR14; functions copied, marks.py not imported). Bars from scene4 load_bars (bid).
State at a bar close, from the swing list known at that close: up = the last two highs rise AND the last two lows rise (strictly, no tolerance); down = both fall; else none.
Fewer than two highs or two lows = none (counted as "unknown" separately). K14 (body-close break of the last pullback low ends the trend) is NOT applied.
D1 = H4, D2 = H1, D3 = daily. The state used = last bar of that frame that ended at or before the entry signal bar's close.
(a swing is known only after price has moved 2 x ATR away from it).

## Rows (closed, 8)
none; D1 (buy only if D1 up, sell only if down); D2; D1D2 (side = D1 = D2); D3D1 (side = D3 = D1); antiD1 (side = -D1, D1 up or down); D1none (D1 none or unknown); W (run_cut2's W row: 24 h move to the first bottom, AI assumption).
The same D1/D2/D3 (H4/H1/daily) are used for both sizes.

## Counting
2 sizes x 3 entries x 8 rows = 48 cells per period (year1, year2, both = 144), plus 192 half-year cells.
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss, trades per week (targets: small several a day, big about 1 a week),
net without the 5 largest, random baseline (1,000 draws, seed 123, same count / buy-sell mix / holding time in shape bars, random start in the same year, costs paid): mean, 95th, p.
"With beats against in both years": net per trade of D1/D2/D1D2/D3D1 compared with antiD1 (for D1 the direct complement) and with the against-row of the same D (printed as per-trade averages of the no-filter trades split by state, no new cells).
"Distinguishable from chance" only if p < 0.05/48 over both years and both years positive. "Positive in every half-year": net > 0 in all four.
W overlap: W-row trades split into with / against / none by D1; and no-filter trades cross-tabulated W keep/drop x D1 state.

## Pictures (fixed now)
Small E1. Rows D1D2 and antiD1, entry-time order, n trades, N = floor(n/4): trades 1, 1+N, 1+2N, 1+3N of each. Upper panel H1 candles up to the entry (>= 3 days, long enough to show the swings used), lower panel M5.

## Cut-off check
20 random trades (seed 123; over the 2 sizes, 3 entries, 8 rows): signal rebuilt with bars after the signal bar removed; D1/D2/D3 recomputed from minute data cut at the signal bar's close; W value; exit re-run on cut data. Identical.
