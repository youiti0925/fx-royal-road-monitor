# eye_test : does reading a chart by eye say anything? (EXPERIMENT / 実験)
Fixed 2026-12-29, before any label exists. Not the royal-road verification; study_gate not used.

## Pictures
- USDJPY, 2022-02-11..2024-01-31 only (fxcm_m1; no holdout, no old).
- 120 H1 closes. Seed 20261229. Trading days (New York 17:00 roll) at least 3 apart; one random close per day.
- Needs 8 weeks behind; none after 2024-01-11 00:00 UTC; none whose 8 weeks behind or 2 weeks ahead touch the
  data hole 2023-06-30..07-09 (8 weeks, not 4, because the H4 panel shows 8 weeks).
- H4 8 weeks (newest candle may be unfinished) and H1 2 weeks, bid prices, only M1 rows before the decision time.
- Last close = 100.00; 60 of 120 mirrored (200 - price); shuffled names; no dates; no lines or indicators.

## Answers
CSV: id, decision (buy/sell/wait), stop, target (chart units), reason.

## Scoring (code/score.py)
- Entry: open of the first M5 bar at/after the decision time (buy at ask, sell at bid). Cost: spread + 0.5 pip.
- Stop/target: picture levels turned back to real prices (undo mirror and scale). Mirrored "buy" = real sell.
- Walk M5 bars, at most 2880 bars (10 trading days). Buy is watched on bid, sell on ask. Stop and target in one bar = stop.
  Stop gapped through: filled at the open. Target: filled at the target. Neither: close of the last bar.
- Skipped and listed: unknown id, duplicate, missing answer, bad decision, missing level, stop/target on the wrong
  side of 100, level already passed at the entry bar. "wait" is counted.
- Win = net pips > 0. yen = pips x 100 (10,000 units). R = net pips / stop distance.
- Totals also by real side, mirrored flag, before / from 2023-02-01.

## Baselines (same trades; same stop/target distances measured from each side's own fill)
a. every side flipped
b. 1,000 random sides: mean, 95th percentile, p = (1 + runs >= actual) / 1001
c. side = sign of the last 5 trading days' move (120 H1 closes back) up to the decision

## Reading the result
- "The eye says something" only if net pips beats the random sides with p < 0.05. Otherwise: not shown.
- About 120 trades at most: a small edge cannot be detected. One labeling run; no re-labeling after seeing scores.
