# PREREG: royal road decides WHERE and WHICH WAY, the 20 SMA rebound decides WHEN (experiment)
Written 2026-12-27T12:53Z, before any outcome of these rows was computed. study_gate has NOT passed; nothing is owner-approved.
Data: USDJPY, entries 2022-02-11..2023-01-31 (year 1) and 2023-02-01..2024-01-31 (year 2). Both used many times: nothing here confirms anything.
Already seen before writing: sma_1h results (old/F/G/G1) and scene4 entry counts. No result of the combination below.

## Place and direction (research_pdca/scene4, imported unchanged)
- Sizes: big = daily and H4 wave frames (touches read on M15); small = H1 and M15 wave frames (touches on M5).
- KEPT from scene4: V2 wave states; classes a / b / c (F2); touch width 0.5 ATR of the reaction frame (F1); line depth 0.2..1.0 of the push;
  line scenes including broken-line retests; P2/P3 need bounce + flip >= 1 (K50 question 2).
- NOT USED in these rows: K50 other questions, "2 of 3 grounds", K56 (reward >= 2x), daily wall (K10), patterns, candle names, news.
  This is a side-by-side experiment, not a decision to remove them; removing any needs the owner (LESSONS 8).
- P1 = direction class only, no line. Class c needs a broken-line retest, so P1 has a and b only. P1 wave frame for targets: H4 (big), H1 (small).
- P2 = class + a scene4 line reached during this pullback (after the trend leg, at or before the trigger close) and the trigger closes on the trade side of it.
  For T0, P2 = scene4's own enter points with class a/b/c and bounce + flip >= 1.
- P3 = P2 + the line lies in scene4's 50%..61.8% zone (+-0.5 wave ATR) of the wave-frame push.
- Two wave frames give a line for one trigger: one entry, the higher frame's line.

## Timing
- T0 = scene4's own trigger (line reaction, bar of M15 big / M5 small). Stop form below, extreme = touch bar..entry bar. P1 has no T0.
- T0L = same entries with scene4's own stop (line - 0.5 wave ATR).
- T1 / T2 / T3 = H1 / M15 / M5, sma_1h reading G with its 75 SMA direction conditions removed (buy form; sell mirrored):
  trend leg: 19 closes in a row above a 20 SMA that is higher than 18 bars earlier, ended within 18 bars; a candle after it with low <= SMA20 + 0.25 ATR;
  trigger: bullish, body >= 2.3 x median body of the previous 20, close > SMA20, low <= SMA20 + 0.25 ATR; not tangled (close changed side of the 75 SMA <= 2 times in 36 bars).
  One trigger per dip. Removed: 75 slope, 20 above 75, close above the 75.

## Fills, stop, targets
- Fill: first 1m open at/after the trigger bar's close; buy at ask, sell at bid (spread floor 0.4 pip); 0.5 pip further off each trade.
  Stop and target in the same minute = loss. Gap through the stop fills at the open. No time limit; open at the data end closes there.
- Stop S1 = pullback extreme - 0.25 x (trigger close - extreme) (mirrored).
- X1 = 1:1 from the fill. X2 = nearest scene4 line (horizontal or slanted, bounce + flip >= 1, within 6 wave ATR) beyond the trigger close by more than the touch width.
  X3 = scene4's previous extreme (wave push end if the wave frame points the same way, else highest high / lowest low of the last 200 reaction bars).
- Stop or target already passed at the fill, or no target: no trade, counted.
- One open position per row (both directions). T1..T3: after a stop-out the next entry needs a candle clear of the 20 SMA zone, then a new touch (G1a).

## Rows and reading
2 sizes x 3 targets x (P1: T1,T2,T3; P2 and P3: T0,T0L,T1,T2,T3) = 78 rows x 2 years = 156 cells. All reported.
Chance alone would flag about 8 at p < 0.05 and about 2 at p < 0.01 (cells overlap, flags cluster).
Random: for each real entry, a random bar of the same timing frame with the same side, direction class and year (no line needed; class c = not a/b with a fresh turn),
same stop form (pullback length drawn from the real entries of that frame) and same target rule; pool = up to 600 random bars per group; 1,000 draws, seed 105;
mean, 95th percentile, p = share of draws >= real pips. The one-position rule is not applied to random entries.
Read against break-even win rate = average loss / (average win + average loss). No tuning after the results.

## Pictures (before any outcome)
P2 x T1 and P2 x T2, 8 each (4 big + 4 small), seed 105, from all qualifying triggers (before the one-position rule, which needs exits), cut at the entry bar.
