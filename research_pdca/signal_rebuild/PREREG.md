# PREREG signal_rebuild (実験 / EXPERIMENT; not the royal-road verification; study_gate NOT passed)
"Cause found in the previous round (broad_outcome, four_causes, small_final): the entry signal — after a counter-move, one H1/M15 bar closing back in the trend direction — has no edge (about 45% wins with equal-size wins and losses; no better than random entry times). Filters and exits were changed, the signal was not."
"What this round changes: ONLY the entry signal. It is replaced by the entry of the owner's materials."
観測専用 / READY通知不可 / 売買未使用. Written 2026-12-29 before any detection or outcome. USDJPY 2022-02-11..2024-01-31 (development years,
used dozens of times). Nothing here is proof.

## Earlier studies that tried neck-break / retest / candle signals (RESULTS_LEDGER), and the difference
- 12/23 LEVEL_BREAK_RETEST (856 tests, 48.2% vs break-even 50.6%, 5 pairs): level break + return, no pattern at a pullback end.
- line_shape / _small / _tiny / line_shape2, confirm_line_shape (12/27): M15/M5/M1 double neck break or retest ONLY at horizontal H4/H1 bands
  (retest-q7 9-8 +517, retest-mm 53-45 -144; confirm 7-32). Band gate cut most scenes; exits differed per cell.
- zone_scenes / zone_shape / zone_shape2 / confirm_zone_shape (12/27): M5 double neck break classified by wave depth (+854 dev; confirm 9-26 +92);
  retest variant 5-2 / 2-5.
- topdown (12/29) v1-v7: daily -> H4 -> H1 top-down gates, H1 neck retest (v4 1-10 -500 pips, v7 2-6): under 0.35 a week.
- broad_outcome (12/29): neck_broken / returned_to_neck / trigger body were only FACTS on the one-bar entry; the entry itself was never moved.
- triple/wave/cond_score studies recorded candle shape as a filter.
DIFFERENT HERE: the pattern / retest / candle IS the entry; scenes are broad (side = H4 or H1 Dow direction, counter-move >= 1 ATR, nothing
else); no band, depth or top-down gate; measured with symmetric +1R / +2R so the exit cannot hide the signal; against S0 and random entries.

## Setting
- BIG: side = H4 Dow direction (dow.py, M166), counter-move >= 1 ATR(H4); signals on M15. SMALL: H1 direction, >= 1 ATR(H1); signals on M5.
- Pullback episode (signal-timeframe bars): starts at the latest extreme E in the side direction, ends when a bar passes E or the side changes;
  "armed" from the first bar where E - worst-since >= 1 ATR. Signals only on armed bars of the episode.
- Words below are for buys; sells are the mirror.

## Signals (fixed now)
- S0: broad_scenes one-bar signal exactly (H1 bars BIG / M15 bars SMALL; list recomputed by the same code). Stop = pullback low - 0.5 ATR of its
  own timeframe (H1 / M15).  S0m (extra control, added by me): the same one-bar rule on M15 / M5, so timeframe and signal can be told apart.
- Pivots: zigzag 2 x ATR14 of the signal timeframe, only pivots already confirmed at the time.
- Double bottom: L1, neck H (confirmed), L2 = lowest low after the neck; |L2-L1| <= 0.5 ATR (K34); L1 after E; lower of L1/L2 within 0.5 ATR of
  the pullback low. Inverse H&S: LS, N1, head, N2, RS = lowest after N2; head below both shoulders by > 0.5 ATR; |LS-RS| <= 1.0 ATR;
  |N1-N2| <= 1.0 ATR; neck = the higher of N1, N2 (horizontal); LS after E; head within 0.5 ATR of the pullback low.
- Break (K28): the first bull bar whose CLOSE is >= neck + 0.3 ATR, and the next bar closes higher. One entry per break.
- S1: that break; enter at the open after the confirming (next) bar. S1p (side variant = the task's plain words): first body close above the
  neck, no 0.3 ATR, no next bar; enter next open. S2p = retest after S1p.
- S2: S1, then within 48 bars (same episode) a low <= neck + 0.3 ATR (returned), never below neck - 1.0 ATR (K43), and the first bar at/after
  that return with close > open and close > neck; enter next open.
- S3: on an armed bar that makes (with the bar before, for engulfing) the lowest low so far of the episode: bullish engulfing (previous bar
  bearish, this body covers its body) or pin bar (bull body, lower wick >= 2 x body, lower wick > upper wick). A further S3 needs a lower low.
- S4: S2's window, first bar that closes bull above the neck AND is such an engulfing / pin bar with its low (or the previous low) <= neck + 0.3 ATR.
- Stop S1-S4: pattern end - 0.5 ATR of the signal timeframe (double: lower of L1/L2; IHS: right shoulder, K53; S3: low of the candle(s)).

## Outcomes (fills and costs of broad_outcome)
Entry = first minute after the signal bar closes; ask/bid, spread floor 0.4 pip; 0.5 pip cost; first touch on minute data; stop first in the
same minute; gapped stop fills at the open; time limit BIG 10 / SMALL 3 trading days; trades overlapping the 2023-06-30..07-09 hole skipped.
R = entry fill - stop. (a) +1R before -1R, (b) +2R before -1R, (c) X3: half at target 1 then stop to entry, rest at target 2
(targets computed as in broad_scenes: nearest major level / whole-flow leg end). 10,000 units; yen = pips x 100.

## Comparisons
- with S0 (and S0m).
- R1: random entry time among the armed bars of the SAME pullback, same side, same stop distance; 1,000 draws. p = share of draws whose mean
  pips (also win rate) >= the signal's (+1 rule). Note: where a pullback ends is only known later, so R1 is not a tradable baseline.
- R2: same, but any armed bar of the same side and year (uses no future information).
- Per year (year 1 = entry before 2023-02-01 UTC): entries, wins-losses, win rate vs break-even, net pips, yen, per week (BIG; target ~1) /
  per weekday (SMALL; several a day), net without the best 5.
- "The signal fixed the cause" = yes only if it beats BOTH random baselines (p < 0.05) on +1R over both years together AND net pips > 0 in each year.
## Cut-off check
30 random entries (seed 20261229) rebuilt from data ending at the signal time: same entry bar, stop and targets.
## Sample pictures
Before any counting: per signal, seed 20261229 picks a random moment, the first entry after it is drawn (one BIG, one SMALL), no outcome.
