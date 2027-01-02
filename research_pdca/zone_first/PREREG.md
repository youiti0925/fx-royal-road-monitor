# PREREG zone_first (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any count, trade, split or picture of this study. Already known: zone_shape (old zone list 59 / +854 E2a, 28 / +796 E2) and zone_entry_diag (38 of 59 had already passed 61.8 before entry; median 160 h from wave end). The designer has seen the losers sheet.
This is a defect fix of the list building, not a new method. Run once. Closed list. No number search.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01; half-years start 2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01.

## Unchanged from zone_shape (code imported)
M5 double bottom/top detector, E2a (first M5 close beyond neckline), E2 = K28 (first close beyond by > 0.3 ATR and next close further), stop, entry at next minute open, waves R3x (primary) and R2x (beside), wave side only, exit RC+N, costs, drop of signals already beyond stop, year-end forced close.

## Terms
s = +1 buy / -1 sell. i1, i2 = first / second point M5 bar, t = signal bar. S = wave start; E = wave end = extreme M5 price from the start of the wave's H4 bar up to (not incl.) i2; e = its M5 bar. size = s*(E-S). pct(price) = s*(E-price)/size*100. p2 = price of the second point.

## Lists (each rebuilt from signals)
- F (first arrival): (i) 50 <= pct(p2) <= 61.8 (K31). (ii) no M5 bar in e+1 .. i1-1 has its wick beyond 61.8 (empty range passes; counted). (iii) with D = lowest low (buy) / highest high (sell) of bars e+1 .. t: not s*(p2-D) > 0.5*ATR14(M5, at i2). (ii),(iii) = d2a, d2b of zone_entry_diag.
- Fwide (AI ASSUMPTION): same, (i) replaced by 38.2 <= pct(p2) <= 61.8. (ii) keeps 61.8.
- One open trade per wave (wave = side + start H4 bar), per rule x entry x year, among that list's qualifying signals only: a signal is skipped while a trade of the same list and wave is still open. Shallow or non-qualifying trades no longer block. A wave may give a later trade after the first has closed.
- F1, Fwide1 (beside): only the first trade of each wave in F / Fwide.
- old (reference): zone_shape's list (all-depth 0..78.6 one-open, then 50..61.8). Must reproduce R3x E2a 59 / +854 and E2 28 / +796, else stop.
- notfirst (reference, complement): signals with 50 <= pct(p2) <= 61.8 that fail (ii) or (iii), one open per wave among themselves.

## Rows
2 rules x 2 entries x 6 lists = 24 rows; each year 1, year 2, both, four half-years (168 cells).
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win, average loss, median pips, largest loss, per week (weekdays/5), net without the 5 largest, net without the best JST entry day (largest day sum), median calendar hours from the start of bar e to the entry minute (weekends included), random baseline exactly as zone_shape (200 bars per trade from the same year, same wave direction, own low/high in the same band as the trade's p2; 1,000 draws; seed 123; no one-open rule; pool is NOT restricted to first arrivals).
Targets printed: big (R3x) about 1 a week, small several a day.
F vs notfirst: mean pips per trade, year 1 and year 2; "better in both years" = higher in each. Label shuffle inside year, 10,000 draws, seed 123, p one-sided.
"Distinguishable from chance": random p < 0.05/24 over both years AND both years net positive.

## Zone holds (no shapes, no trades)
Arrival at depth f: for each live wave (rule) and end e, the first M5 bar n > e where the wick reaches pct >= f before price exceeds E (E = running extreme up to the bar before n). Wave state = last H4 close <= end of bar n; if the level was already touched after e while that wave was not yet live, the event is dropped (counted). Only arrivals inside the two years.
Outcome: "turned" = a later M5 wick beyond E comes first; "failed" = an H4 body close beyond 78.6% (of that E and S) comes first; else unresolved (excluded from the share). If both in the same H4 bar, the M5 order decides (H4 close is at the bar end).
f = 50 (zone 50-61.8) and f = 38.2 (band 38.2-50, for F-wide). Share turned = turned / (turned + failed), year 1, year 2, both.
Beside: (a) shuffled zone (AI ASSUMPTION): each real arrival's E and e kept, size replaced by the size of a randomly drawn real arrival of the same f; arrival and 78.6 line recomputed with that size (no arrival if price exceeds E first, or never); 200 draws, seed 123; mean share, 5th-95th, p = share of draws >= real. (b) random-walk reference (AI ASSUMPTION, wick/close difference ignored): (78.6 - f)/78.6.
Missed turns / failed pullbacks: each arrival is marked "with shape" if the F (f=50) or Fwide (f=38.2) qualifying signals of that entry include one of the same wave and same e. Counts of turned/failed x with/without shape, in arrivals and in waves.
Funnel per rule x entry x (F, Fwide): waves live at some M5 bar in the two years -> waves with an arrival -> of those, waves with a qualifying signal -> of those, waves with a trade -> trades. Qualifying waves with no recorded arrival are counted separately.

## Pictures (docs/research/round146/first_1.png, first_2.png)
R3x, E2a, F, entry-time order, n trades: n <= 12 all; else N = floor(n/12): trades 1, 1+N, .., 1+11N. 6 per sheet, 3 rows x 2 columns, 2400 px wide: H1 candles from before the wave start to the entry, one thick arrow S->E, shaded zone 50-61.8, entry mark, result in words.

## Cut-off check
20 random trades (seed 123) of all F and Fwide lists: shape from M5 cut at t; wave, pct, (ii), (iii) from H4/M5 cut at t's close; exit re-run with data after the exit removed. Identical.
