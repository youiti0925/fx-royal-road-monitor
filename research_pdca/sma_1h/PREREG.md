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

## Addendum G — written 2026-12-27T12:45Z, before any G picture or count
Old and F rows were already computed and seen. G is given by the coordinator as a closer reading of the drawings of slides 5/7/8; old and F are unchanged and shown beside it. All numbers below are read from the pictures (pixels), not from results.
Measured: slide 7 (1 bar = 14 px on its axis): closes above the 20 SMA run from bar 18 to bar 36 (19 bars) before the dip; trigger at bar 52 (16 bars after the run ends); trigger body 63 px = 5.0 x the median body of the 20 candles before (12.5 px). Slide 5: same first leg; marked candle at bar 54 (18 bars after the run ends), body 35 px = 2.3 x the median (15.5 px).
G buy (sell mirrored), 1H, all at the trigger bar i:
1. 75 SMA rising: >= 1.0 ATR over 24 bars.
2. Trend leg: some bar e in [i-18, i-1] ends >= 19 consecutive closes above the 20 SMA, with 20 above 75 on all 19 and SMA20[e] > SMA20[e-18].
3. Dip: some candle after e, up to i, has low <= SMA20 + 0.25 ATR. It may go under the 75 SMA.
4. Clear candle: close > open, body >= k x median body of the previous 20 candles, close above BOTH SMA20 and SMA75, and its low <= higher of the two + 0.25 ATR (it starts at the lines). k = 2.3 (used), looser 1.5, stricter 5.0; all three reported.
5. Not tangled: as F.5.
One entry per dip: a new signal needs a touching candle after the previous entry of that side.
Stops: S1 (pullback low = lowest low after e up to i), S2; target 1:1; with and without early exit. Rows: 3 k x 2 stops x 2 exits = 12, x 2 years. Fills and costs as above.
Random: same side, year, hour, among bars where 1 and 5 hold and a leg (2) ended within the last 18 bars; same stop construction and same width; 1,000 draws.
Hand check of the drawings (not run by code): slide 7 and slide 8 pass; slide 5 FAILS condition 4 (its marked candle closes under the 75 SMA).
Pictures: 8 random G (k=2.3) signals, seed 1023, docs/research/round102/g_entry_1..8.png.

## Addendum G1 / G2 — written 2026-12-27T12:49Z, before any G1 or G2 count or picture
POST-HOC: the G losers have been looked at card by card. G1 and G2 were asked for because of what those cards show, on the same two years. Any better number here is not evidence. Old, F and G stay unchanged and are listed beside them. No stop cap, no stop/target search.
Slide 8 measured again (pixels): the rally is 18 bars from the low to the trigger; it goes THROUGH the 20 SMA (up to about 3 median bodies above it) and up to the 75 SMA; the trigger body is 54 px = 2.8 x the median body of the 20 candles before (19 px); no rally candle is bigger than it. The text says 「接触」, the drawing shoots through. S1 applied to the drawing: stop = 75 px from the trigger close = 3.9 median bodies = 1.4 x the trigger body.
G1 = G (k = 2.3) with one open position at most (both directions together); a signal whose next-bar open comes before the open trade has exited is skipped. After a stop-out, no new entry in the same direction until a new pullback (AI assumption, both as rows):
 G1a: after the exit bar, a candle entirely clear of the zone on the trend side (buy: low > SMA20 + 0.25 ATR) and then a new touching candle.
 G1b: a whole new trend leg (19 closes beyond the 20 SMA, as G) after the exit bar.
G2 = G1 (G2a on G1a, G2b on G1b) plus the pullback as slides 7/8 draw it (gradual, the trigger candle stands out):
 (i) the extreme the pullback starts from (buy: highest high of the 48 bars before the trigger; sell: lowest low) is at least 18 bars before the trigger (slide 8: 18, slide 7: 19 from the peak);
 (ii) no candle against the trade direction between that extreme and the trigger has a body larger than the trigger's.
 The 48-bar lookback is AI. Condition (i) is what stops a quick V rebound.
Rows: {G1a, G1b, G2a, G2b} x {S1, S2} x {no early exit, early exit} x {all, buys, sells}; old, F, G (S1, no early exit) shown also by side. Random as before (same side, year, hour; G state; for G2 also condition (i) at the random bar); the random bars do not apply the one-position rule.
Pictures: G2a with S1, seed 1025: 3 random sells and 5 random from all the other G2a signals, docs/research/round102/g2_entry_1..8.png and g2_sheet.png.
