# PREREG — experiment, not a verification (written 2026-12-27T12:34Z, before any outcome of this method was computed)

Status: scripts/study_gate.py has NOT passed. No picture is owner-approved. Counting is under M230/M243 (experiment years only). Data: USDJPY, entries 2022-02-11..2023-01-31 (year 1) and 2023-02-01..2024-01-31 (year 2). These years were used many times. Already seen before writing this: signal counts of the middle reading (142 / 158), share of flat bars (4851 / 12149), 12 pictures cut at the entry bar. No win/loss or pips.

## Middle reading (definitions in code/detect.py; alternatives in ASSUMPTIONS.csv)
1H bid candles; SMA20, SMA75 of closes; ATR14 (Wilder). Buys (sells mirrored):
- direction: (SMA75[i] - SMA75[i-24]) / ATR >= 1.0 at the trigger bar.
- pullback: after a candle with low > SMA20 + 0.25 ATR, a candle with low <= SMA20 + 0.25 ATR.
- trigger (within 3 bars of the last such touch): close > open, body >= 0.5 ATR, close > SMA20. One entry per pullback.
- cluster row: previous 6 candles span <= 2 ATR, one low <= SMA20 + 0.25 ATR, high - SMA20 <= 2 ATR; candle closes above their high, above SMA20, bullish, body >= 0.5 ATR; direction as above; then 6 bars pause.
- filter OFF = only the sign of the 75 SMA change (no threshold).

## Fills and exits (code/count.py)
- Entry: open of the first M1 bar at/after the trigger candle's close (next 1H bar open). Buy at ask, sell at bid; spread floor 0.4 pip (own.py, as v2.py). A further 0.5 pip is taken off every trade.
- Stops: S1 = pullback low - 0.25 x (trigger close - pullback low). S2 = trigger candle low - (spread + 1 pip). S3 = SMA20 - 0.5 ATR. If the stop is already touched at the fill: "no trade", counted.
- Target: fill + (fill - stop). Stop and target in the same minute = loss. A gap through the stop fills at the open. No time limit; still open at 2024-01-31 23:59 closes there.
- Early exit: first 1H candle after entry that closes below SMA20 -> exit at the next bar open (only after one close on the trend side).
- Every signal is counted (overlapping positions allowed). Win = pips > 0 after all costs. Yen = pips x 100 (10,000 units). Max drawdown from the running total in exit order.

## Rows (fixed; all reported, none dropped)
Main 24: {basic, cluster} x {S1, S2, S3} x {no early exit, early exit} x {filter on, off}.
Sensitivity 13 (basic, S1, no early exit, filter on, one change each): slope 0.5; slope 2.0; 20 above 75 required; near 0; near 0.5; window 1; window 6; any bullish candle; body >= 1.5 ATR; break of previous high; break of the pre-pullback high (24 bars); cluster 4/1.5 (cluster row); cluster 8/2.5 (cluster row).
Plus 1: basic S1 filter on with the intrabar early exit (touch of the last closed SMA20).
Total 38 rows x 2 years = 76 cells.

## Random comparison
For each real entry: random bars with the same side, same direction state (same filter), same year and same UTC hour; same stop formula, target and exit rule; for S1 the random bar's "pullback low" is the lowest low of as many bars as the real pullback had. 1,000 draws of the row total (seed 102): mean, 95th percentile, p = share of draws >= real total pips. Second comparison: same, but the random bar gets the real trade's stop width in ATR units (same width).
76 cells: chance alone would flag about 4 at p < 0.05 and about 1 at p < 0.01 (cells overlap, so flags cluster).

## Reading rule
Compare win rate with the deck's 78% and with the row's break-even = average loss / (average win + average loss). Nothing here confirms anything.

## Addition: second material (ai_fx, 12 pages, M319) — written 2026-12-27T12:35Z
Written after the owner's second material arrived; the 38 rows above had been computed but their results had not been opened. No outcome of the rules below had been computed. Code: code/count_ai.py. No stop/target search anywhere.
- AI1 (p.3): USDJPY 4H (NY-17 anchored, Friday-17:00 stub bars dropped as v2.py). SMA20 crosses SMA75 on a closed bar -> entry at the next bar's open. Up cross buy, down cross sell (the page shows only the buy). Take profit 10 pips, stop 10 pips from the fill. Every cross is counted.
- AI2-D1 (p.11): EMA20 (alpha 2/21) instead of SMA20, same cross of SMA75; only in the direction of the daily trend, D1 = last closed daily close above (buy) / below (sell) the daily 20 EMA.
- AI2-D2: same, D2 = daily 20 EMA higher (buy) / lower (sell) than 5 closed days earlier.
- Both daily readings are AI assumptions (the material gives none). 10/10 kept.
- Period 2022-02-11..2024-01-31 only (the material's own test year 2024 is not touched beyond January), split in the same two years. Fills, spread, +0.5 pip, stop-first as above. Break-even with 10/10 and 0.5 pip = 52.5%.
- Random: same side, same 4H state (which average is above; for AI2 also the daily filter), same year, same New York hour of bar start; same 10/10; 1,000 draws, seed 102.
- Cells now 38 + 3 = 41 rows x 2 years = 82.

## Addendum F — written 2026-12-27T12:42Z, before any F count or F picture
Why: the owner looked at entry_8.png and asked why it is a buy (20 SMA under the 75 SMA and falling, price under the 75 SMA). The old rows above were already computed and seen. F was given by the coordinator from that question, not chosen from results. The old middle reading is unchanged and counted beside it.
F = an old middle-reading signal that ALSO passes all of these at the trigger bar (buys; sells mirrored). F is a filter, so F entries are a subset of the old ones:
1. 75 SMA rising (already required: >= 1.0 ATR over 24 bars).
2. 20 SMA above 75 SMA (slide 9 GO).
3. 20 SMA not falling: SMA20[i] >= SMA20[i-3]. (3 bars: AI assumption.)
4. Every candle from the first touch of the pullback to the trigger has its low above the 75 SMA of that bar. Cluster rows: the same over the cluster candles and the break candle.
5. Not tangled (AI reading of slide 9 STOP, where closes cross the 75 SMA about 6 times in 38 bars): in the last 36 bars the close changed side of the 75 SMA at most 2 times.
Known before counting: conditions 2 and 4 would reject the deck's own buy drawings on slides 5 and 7.
Rows: {basic, cluster} x {S1, S2, S3} x {no early exit, early exit}, filter on; the same 12 for old, F and "removed by F".
Random: as before. For F the pool also has to satisfy conditions 2, 3, 5 and (with the same number of bars as the real pullback) 4. For old and removed the pool is as before. Both random comparisons (same construction, same width), 1,000 draws.
F pictures: 8 random F basic signals, seed 1022, docs/research/round102/f_entry_1..8.png.
