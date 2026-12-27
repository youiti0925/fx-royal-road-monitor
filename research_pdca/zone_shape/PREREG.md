# PREREG zone_shape (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any zone_shape count, trade, result or picture. Already known: wave_pick2 (only 1-10 trades in 50-61.8 when the shape also had to sit on a band; small E1 184), run_cut2, entry3, line_shape2 (915 M15 doubles, 56 at a band).
Run once. No number search. Closed list. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01; half-years start 2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01.

## Shapes (the small version: M5 bars; detector of entry3/code/e3.py, band test removed, nothing else changed)
Swing points = the same reversal() (same K) on M5. Double = last three swing points, |p1 - p2| <= 0.5 ATR14(M5) at p2. p2 = second bottom (buy) / top (sell); neckline = the point between.
- E2a: first M5 close beyond the neckline after p2 (before the second end is known: lost, as before).
- E2 (K28): first close beyond the neckline by > 0.3 ATR, and the next close goes further.
- E1 (AI ASSUMPTION, not in the materials): first reversal close at the second bottom/top, no neckline break (rule of entry3). One per (side, first bottom).
- Stop = 0.5 ATR beyond the lower bottom / higher top; a signal whose stop is already touched is dropped (as before). Entry = next minute open.
Removed: everything about horizontal bands (two ends at a band, right side, band broken, band alive, one signal per band, line warm-up).

## Wave (wave_pick2/code/wx.py, unchanged)
R3x (larger) and R2x (smaller) live waves on H4, void on an H4 body close beyond 78.6%. State = last H4 close <= signal bar close T.
Retracement = wave_pick2/code/part3.group(): end = extreme M5 price from the wave start H4 bar up to (not incl.) the p2 bar; (end - p2)/(end - start).
Taken: only shapes on the wave's side (K08: up wave buys, down wave sells). Bands: 0-38.2 [0,38.2), 38.2-50 [38.2,50), zone 50-61.8 [50,61.8] (K31), 61.8-78.6 (61.8,78.6]. Outside 0..78.6, against the wave, or no wave: not traded (counted).

## Third ground "with band"
The signal (side, signal bar, first and second point) is also in the old band-required list (W.ls for E2; entry3 S["E2a"], S["E1"]). Otherwise "without". The number of old signals not found in the new list is printed.

## One open trade per wave
Per rule x entry x year: signals in time order; a signal is skipped while a trade of the same wave (direction + start H4 bar) is still open (exit minute >= its entry minute). This is across all bands (a shallow trade can block a zone trade; blocked counts printed per band).

## Exit, costs
run_cut2/code/rc2.trade(), row "RC+N", unchanged: stairs, neckline close exit (not for E1, so E1 = RC), initial stop on touch, year end closes. bid/ask, ask >= bid + 0.4 pips, + 0.5 pips. 1 pip = 100 yen at 10,000 units.
Before counting: rc2.run on the old banded E1/E2a/E2 lists must equal run_cut2/tables/trades_small.csv trade by trade, else stop.

## Counting
Rows: 2 wave rules x 3 entries x (4 bands + all four together) x (all / with band / without band) = 90, each for year 1, year 2, both, four half-years (630 cells).
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen, average win, average loss, largest loss, per weekday, per week, net without the 5 largest, random baseline.
Targets printed: small several a day, big about 1 a week.
Random baseline: for each real trade, 200 M5 bar closes drawn with replacement (seed 123) from the same year's bars where the same wave rule has the same direction and that bar's own low (buy) / high (sell), measured against the wave extreme before that bar, is in the same band;
entry at the next minute open, initial stop and neckline at the same price distance from the entry as the real trade's, same exit function. 1,000 draws: one of the 200 per real trade, summed. No one-open rule in the random draws. p = share of draws >= observed net. For with/without rows the pool is the same.
Zone test: statistic = mean pips of zone trades minus mean pips of the other three bands' trades of the same list (and same with/without filter); zone labels shuffled inside each year, 1,000 draws, seed 123; p = share >= observed.
"Zone positive in both years": net > 0 in year 1 and year 2. "Zone better than the other bands in both years": in both years its mean pips/trade is above each of the three other bands (empty zone = NO).
"Distinguishable from chance": random-baseline p < 0.05/90 over both years and both years positive.

## Pictures
R3x, E2a, zone, entry-time order, n trades, N = floor(n/8): trades 1, 1+N, ..., 1+7N (n < 8: all). docs/research/round142/zone_1..8.png.

## Cut-off check
20 random trades (seed 123, over all lists): shape found again from M5 bars cut at the signal bar; wave and retracement from H4/M5 bars cut at T; with/without flag from M5 bars cut at T (old bands from the cached world);
exit re-run with M5 and minute data removed after the exit minute. Identical.
