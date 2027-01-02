# PREREG dir_label (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any L1 label, share, forward move or filtered count was computed. Already known: all triple_dir results on this window and its pictures (with_4 showed a stale "down").
Run once. No number search. Closed list. Data: USDJPY 2022-02-11..2024-01-31 only (bid; scene4 load_bars H4/H1). Year 1 = to 2023-01-31, year 2 = from 2023-02-01 (by the bar's end time).

## Swings (known at each bar's close only)
- 2ATR: triple_dir/wave_marks method B (reversal of 2 x ATR14; td.reversal).
- 5-5, 10-10: bar p is a swing high if its high is strictly above the N highs before AND the N highs after (low mirrored); known at the close of bar p+N.
  Same-type swings in a row: scene4 core.put (the list alternates; the more extreme one is kept).

## Labels
- L0 (triple_dir): up = last two swing highs rise and last two lows rise (strictly); down = both fall; else none. Fewer than two of each = none.
- L1 (K13 + K14): state is re-read from L0 when the swing list changes, and kept otherwise. Then at every bar close:
  down and close > most recent known swing high -> BRK-up; up and close < most recent known swing low -> BRK-down. A wick beyond the level changes nothing.
  In BRK-up / BRK-down L0 is not read. A swing that becomes known after the break, on a bar at or after the break bar, ends it: a low higher than the low before it -> up; a high lower than the high before it -> down.
  AI addition: while in BRK, a body close beyond the opposite level (BRK-up: below the last known low; BRK-down: above the last known high) -> the other BRK.
  So in L1 a trend also ends (-> none) when a new swing makes L0 mixed, as in L0.
- L1k (side variant, only for Part 1 shares/changes/forward move): as L1, but once up or down the state is NOT re-read from L0; only the K14 break ends it (literal K14: "continues until broken"). Range then only exists before the first trend. Not used in Part 2 or pictures.

## Part 1 (no trades)
Frames H4, H1 x swings 2ATR, 5-5, 10-10 x labels L0, L1, L1k = 18 labels.
Per label: share of bars of its own frame in each of up / down / BRK-up / BRK-down / none; state changes per month (changes / (days of data / 30.44)).
Forward move: for every H1 bar i: (close[i+24] - close[i]) / ATR14(H1)[i]; state = the label's last bar ended at or before H1 bar i's end. Per year: mean by state, and all-bar mean.
Statistic: spread = mean(up) - mean(down). Baseline: the state series of that year is circularly shifted by a random offset (>= 120 H1 bars from 0 either way), 1,000 draws, seed 123; p = share of draws with spread >= observed.
"Yes" for a label = up mean > down mean AND p < 0.05 in BOTH years. Anything else = "no". Cells: 36 spread cells (18 labels x 2 years); 180 state-mean cells shown.
(About 0.05 x 36 = 1.8 single-year passes are expected by luck.)

## Part 2 (trades)
triple_dir's Ctx("small") unchanged (run_cut2 worlds, entries E1 (AI assumption), E2a, E2, exit RC+N, costs). First reproduce small E1 none 184 trades / +34 and D1 65 / -347; else stop.
Label: H4, 2ATR, L1, read at the signal bar's close. Rows: with (L1 = side), against (L1 = -side), BRK (BRK-up or BRK-down), none. Filter removes signals before run (as triple_dir), so rows do not add up to the no-filter row.
L0 rows (D1, antiD1, D1none) are recomputed and printed beside them. 3 entries x 4 rows x 2 years = 24 L1 cells.
"With beats against" = net pips per trade of with > against, in that year (net totals also printed).

## Part 3 (pictures, fixed now)
14 days from the first Monday (00:00 JST) of 2022-04, 2022-08, 2022-12, 2023-04, 2023-08, 2023-12; H1 candles; shading = L1 of H4 at each H1 bar's close.
Two sets (2ATR, 5-5). One more picture: 2023-07-20 .. 07-31 JST, H4 2ATR, L0 left, L1 right. 13 pictures.

## Check
20 random H1 bar ends (seed 123): all 18 labels recomputed from minute data cut at that time must equal the full-data value. Synthetic test: wick-only pierce keeps the trend; body close ends it.
