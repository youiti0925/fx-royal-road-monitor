# Countermeasures for the two causes of the failed confirmation: plan (written before any number)

Label: **experiment**. `study_gate.py` not passed, pictures not approved. All constants below are **AI assumptions**
(no owner-material sentence), except "about one trade a week" (owner).

## Data
USDJPY, entries 2022-02-11..2024-01-31, `own.load()` (rows < 2024-02-01). y1 to 2023-01-31, y2 from 2023-02-01.
Nothing on 2024-02-01 or later is computed. `fxcm_m1_holdout` / `fxcm_m1_old` not opened. These years are already used
(they chose both shapes), and the two causes were read from a later period: nothing here is a confirmation.

## Shapes (unchanged code)
- old: `v2.World.trades(v2.OLD)`, exit X0 (equals `zone_year2/check/own.py`, near target).
- v2:  `v2.World.trades(v2.V2)`, exit X2 (chart target).

## A filter is a veto on the finished entry list
Read once, at the close of the signal bar. No replacement entry is searched; the overlap rule is not re-run.
Daily bars: v2's New York 17:00 bars without the Friday one-minute bar, only bars closed at or before the signal time.
Written for buys (shorts mirrored). t = last closed daily bar.
- **K1**: close(t) > 20-day SMA(t).
- **K2**: close(t) > SMA20(t) AND the highest high of the last 10 daily bars is in the last 5 of them (ties: latest).
  Shorts: close < SMA20 and the lowest low of the last 10 in the last 5.
- **K3**: t minus the bar of the daily swing state's running extreme (`v2.legs`, state = `own.direction`) <= 10 bars.
- **M1**: E(t) = |close(t) - close(t-20)| / sum of (high - low) of the last 20 bars. Pass if E(t) > median of E over the
  up to 250 bars before t. Data starts 2022-01-03, so the median uses fewer than 250 values until about 2023-01
  (as few as about 9 at the first entries). Count of such entries is reported.
- **M2**: in the last 20 daily bars (fewer at the start), number of bars where the side of close vs SMA20 differs from
  the bar before <= 1.
- **M3**: visits = the shape's own half-pullback visits of the same wave frame (H1 or H4), both directions, excluding the
  entry's own visit. A visit is completed at the close of the first M15 bar after its touch bar that reaches the wave end
  (reach) or the wave start (fail); both in one bar = fail. Wave end/start = values on the touch bar. Only visits completed
  at or before the signal time count. Take the 5 most recently completed: pass if >= 3 reached. Fewer than 5 = veto.
- **Combination (fixed now): K2 AND M3** (one rule per cause; K2 asks that the leg is still moving, M3 asks that
  pullbacks have recently continued). No other combination is computed.

## Comparison
Unfiltered shape; and removal of the same number of trades at random: 1,000 draws (seed 92), drawn inside each year
(total = sum of the two years), and inside each quarter for quarter cells. p = share of draws with pips >= filtered.

## Reading (fixed now)
- A filter **counts** only if its pips are above the random-removal mean in BOTH years AND the two-year p <= .10.
  p <= .05 is noted as stronger. Totals alone decide nothing; higher than unfiltered is reported separately.
- Cells: 7 filters x 2 shapes = 14 versions (x 2 years, 9 quarters, total). Chance alone: above the mean in both years
  about 1 in 4 (~3.5 of 14); p <= .10 on the total about 1.4 of 14; both together fewer than 1.4. Versions are correlated.
- Weak quarters 2023Q1, 2023Q3: does the veto reduce the loss there without cutting the other quarters?
- Trades per week next to the owner's target of about one.
- Yen = pips x 100 (10,000 units). Losses = trades with pips <= 0. Max drawdown on closed trades in exit order.
- Best-supported version for the paper-test draft: among versions that count in both shapes; else "none".
- Look-ahead: rebuild from data cut at 2022-08-15, 2023-03-15, 2023-09-15; entries and all filter flags before the cut
  must be identical.
