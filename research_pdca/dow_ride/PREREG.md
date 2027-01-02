# PREREG dow_ride (実験 / experiment; study gate not passed). Written before any dow_ride outcome was computed or drawn.
Why: the SMA ride is thrown off at every pullback that touches SMA20. A person stays on while pullback lows keep rising (K13, K14).
USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). H1 and H4, each on its own marks. No moving average in the rule.
Everything below is fixed. No parameter search, no variants. All numbers are AI assumptions (ASSUMPTIONS.csv).

## Marks
wave_marks method B (turn = 2 x ATR14 reversal, wick high/low), code reused from ../wave_marks/code/marks.py. A mark is used only from the bar it becomes known.

## Rule DOW (sell = mirror)
- "Rising" = the later of two known marks is more than 0.5 ATR14 above the earlier (equal within 0.5 ATR = not rising).
- State up (definition only): last two highs rising and last two lows rising.
- Get on: last two known lows rising AND a bar CLOSES above the last known high. Fill at the next bar's open.
  Each high mark triggers once (the first such close), also if already riding or flat after an exit.
  The get-on test does not ask that the previous two highs were rising: the close above the last high is the renewal.
- Exit level: the last known low at entry. It only moves up, to any newly known low above the current level (any amount).
- Get off: a bar CLOSES below the level (wick does not count, K14). Fill at the next bar's open. Then flat until the next entry
  (the other side may enter on the same bar). No stop, no target.
- Fills, costs (ask-bid, ask at least bid+0.4, extra 0.5 pips), year split (year 2 from 2023-02-01; a ride standing at the year
  start is taken at its first minute; closed at the year end): exactly ../sma_ride2.

## Order
PREREG, then pictures (H1: the two 3-week windows of sma_ride2; H4: all two years in 10 strips), then totals.

## Counting
Per frame x year x (all / buys / sells): rides, wins (pips>0), losses, win rate, pips, yen (10,000 units, 1 pip = 100 yen),
share of minutes in market, average win, average loss, average win / average loss, median holding time, rides per week,
pips without the 10 largest rides. Compare: buy and hold, sma_ride2 A0 (same period), random: 1,000 draws per cell taking the
rule's own (holding length in bars, side) pairs, shuffled and placed without overlap; mean, 95th pct, p = share >= the rule. Seed 115.
The two years rose overall: buy results include that rise.
