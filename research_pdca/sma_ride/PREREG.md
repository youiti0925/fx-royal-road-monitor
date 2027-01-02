# PREREG sma_ride (experiment; study gate not passed). Written before any outcome was computed or drawn.
Question (owner): can one decide by the moving average only and keep riding: on, off, on the other way?
Data: USDJPY FXCM m1, 2022-02-11..2024-01-31 (used many times before; nothing here is a confirmation). Nothing outside it, not even for warm-up.
Frames: M15, H1, H4 (bars as range_fix: scene4 load_bars; H4 NY-aligned, Friday-17:00 bar dropped).

## Rules (decided at a bar close, filled at the first minute open at/after that close)
- A: close > SMA20 -> long; close < SMA20 -> short; equal -> keep.
- B: SMA20 > SMA75 -> long; SMA20 < SMA75 -> short; equal -> keep.
- C: A's side only when it matches the SMA75 slope (SMA75 now minus one bar before); otherwise flat.
- A+box, B+box, C+box: same, but flat while an H4 "2+2 main" box (range_fix/code/box.py, MAIN) is KNOWN: from the close of the bar it
  became known until the close of the bar that ends it. After it ends, rejoin the rule's current side.
3 frames x 6 = 18 rows x 2 years = 36 cells. All shown.

## Counting
- Year 1 = 2022-02-11..2023-01-31, year 2 = 2023-02-01..2024-01-31. Each year starts flat and closes at its last minute.
- All rows of one frame start at the first bar that has SMA75 and its slope.
- Buy at ask, sell at bid (ask floored at bid + 0.4 pip, own.Walk); plus 0.5 pip once per ride. Gaps fill at the gap price. No swap, no slippage beyond this.
- A ride = one unbroken stretch of one side. 1 pip = 100 yen (10,000 units).
- Max drawdown: on the minute-by-minute open+closed result.
- Box split and months: the minute-by-minute result change is put in the minute it happens (costs at the entry/exit minute).
- Compare: (i) buy and hold over the same window; (ii) 1,000 random always-in sequences with the same number of rides
  (flip times drawn from the frame's fill minutes, random first side, alternating, same costs). p = share of random totals >= the row's total.
  Seed 108. For C and +box rows the random ones are never flat (as asked), so exposure differs.
- Chance alone at p<0.05 flags about 1.8 of 36 cells (cells overlap heavily).

## Pictures (before totals are read)
A on H1 and B on H4, in the same two 21-day windows (start on a Monday), seed 108:
- back-and-forth: one H4 main box drawn at random; window centred on its drawn span.
- wave: a random window that overlaps no box's drawn span and whose |last close - first close| >= 0.6 x (highest high - lowest low), H4 bars.
  (0.6 is the AI's assumption; price only, not the result.)

## Addendum (after the first count)
The plain-loop recheck (code/check.py) differed in 6 of 36 cells (at most 23 pips): float noise in the rolling mean made some exact
ties "a side". Fixed to the registered rule (equal -> keep, slope 0 -> flat); recounted; 0 mismatches. No rule changed.
