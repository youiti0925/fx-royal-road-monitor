# PREREG wave_base_rate (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. Written before any result of this folder. Run once. Closed list. No number search.
No trades, entries, exits or pips: base rates only.
Already known (the hint): zone_first "zone holds" turned 58.3% at 38.2 (formula 51.4) and 45.5% at 50 (formula 36.4), wick vs H4 close.
Data: USDJPY FXCM M1 bid, 2022-02-11..2024-01-31 only. Year 1 = touches before 2023-02-01, year 2 = from then. M5 bars for touches.

## Waves (state known at a bar close; used only for M5 bars starting at or after that close)
- R2x, R3x: wave_pick2/code/wx.py live_x on H4 (2x / 3x ATR14, void on H4 close beyond 78.6).
- Z2, Z3: plain H4 zigzag (wave_pick reversal, 2x / 3x ATR14), no live/void logic. Two legs are watched at once: the last confirmed leg
  (P[-2]->P[-1]) and the developing leg from P[-1]. A leg = (direction, start pivot); watched while it is one of the two.
- H1x: the R3x rule (live_x, 3x) on H1 bars.
Wave = start price S + current end E (most extreme price so far: the state at the last close, then M5 highs/lows after it). size = |E - S|.

## Touch event
One per (wave, end E, level L), L = 23.6, 38.2, 50, 61.8% back from E: the FIRST M5 bar after the end bar whose low/high reaches L.
Kept only if the wave is watched at that bar. Dropped (counted): that bar also makes a new extreme beyond E, or also reaches 78.6.
The event is measured from that bar's CLOSE (real and baseline start at the same price), over the bars after it.

## Outcomes (both barriers in one M5 bar, or neither before the data ends = unresolved, left out)
- touch: a = price beyond E first (touch), b = 78.6% touched first.
- close: the same two prices, H4 close beyond them (first H4 close after the touch bar).
- sym: price at L + 0.25 size (with the wave) vs L - 0.25 size, touch, as asked. Events whose touch bar already reached either are left out.
  Levels are centred on L, the start is the bar close, so chance is not exactly 50%: read it against the baselines.
- sym0: close of the touch bar +- 0.25 size, touch. Equal distances from the start price: the clean 50% direction test.
share = a / (a + b).

## Baselines
1. boot: M5 moves (high, low, close minus previous close) cut into trading days (New York + 7h date). A long series of randomly drawn days
   of the SAME year (with replacement; the year's drift stays in it). Per event 500 paths, each starting on a random day at the touch's time
   of day, cut at the same number of bars as the real data still had. Chance p_i = a/(a+b) over those paths.
2. flip: the real path after the touch and its mirror image around the touch-bar close; p_i = share of a among the resolved of the two.
Baseline mean = mean p_i over the events whose real outcome resolved. p = exact Poisson-binomial tail with those p_i:
one-sided P(X >= observed) for touch and close; two-sided (2 x smaller tail) for sym and sym0. sym0 is also tested against 0.5 (binomial).
Events at one level of one wave do not overlap (the next end needs the earlier event's new extreme); across waves / levels they are not
independent, so p is if anything too small.

## Cells
- main: 5 rules x 4 levels x 4 outcomes x 2 years = 160.
- age (touch bar close minus end-bar close, clock hours, weekends included): <12, 12-48, >48 = 480.
- with / against the next larger wave at the touch: R2x in R3x, H1x in R3x (H4) = 128.
Total 768 cells ("both years" rows are printed but not tested as cells).
"Continuation beats chance" = touch or close, one rule x level, BOTH years p(boot) < 0.05/160. Also reported: the same at 0.05/768, and at raw 0.05.
Also reported (not part of the answer): only the first event of each wave per level (touch and sym0, main).

## Checks
- Null world: 3 series made of shuffled days (seed 1,2,3; same moves, no memory), whole pipeline: share must be near boot chance.
- Cut-off: 20 random events (seed 123), data removed after the touch bar: same event (time, S, E) comes out.

## Picture
docs/research/round147/base_rate.png (2400 px): R3x touch, share vs boot chance per level, year 1 and year 2; one example wave =
the middle one by time of the resolved R3x 50% events.
