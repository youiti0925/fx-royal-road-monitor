# Exit design: plan (written before any outcome was computed)

Experiment, not a study of record (M230/M243). `study_gate.py` not passed. USDJPY, entries 2022-02-11..2024-01-31,
data `< 2024-02-01` (`own.load()`); nothing later is read. Two years reported separately.

## Entry (frozen)
`zone_year2/check/own.py` imported unchanged: visits, E2 bar, `entry_row` filter, `once` dedup. The same entry list for all 20 cells.

## 20 cells, no more. Buys; sells mirrored. L = signal-bar data, ATR = M15 ATR14 at the signal bar
- S1 frozen: C - 1.5*(C - (z - 0.786(z-a) - 0.5 ATR)).
- S2: lowest M15 low from the touch bar to the signal bar - 0.5 ATR (the pullback's own extreme).
- S3: signal bar low - 0.5 ATR (the turn bar failing).
- S4: last confirmed M15 swing low (2 bars each side) below C, - 0.5 ATR (last structure).
- T1 frozen: C + 0.2*(z - C).
- T2: z, the wave extreme (the material's natural target).
- T3: fill + 2 x risk (K56 minimum).
- T4: half off at fill + 1 risk, then stop to the fill price (from the next minute), rest to z.
  If z is nearer than 1 risk, everything exits at z.
- T5: no target; stop ratchets to each newly confirmed M15 swing low (2 each side) - 0.5 ATR (ATR of the
  confirming bar), active from the minute after that bar closes; never moves down.

My choices (not in the material): 0.5 ATR buffer on S3/S4/T5, "below C" in S4, T4 corner case, stop to fill price.

## Fills (main reading)
Market at first 1m open >= signal time + 1 min; buy at ask (spread floor 0.4), exit on bid; sells reverse; 0.5 pip extra
per trade. Stop and target in one minute = stop. Gaps fill at the open. risk = |fill - stop|; R = (pips - 0.5)/risk.
If the price is already at/through the stop at the fill, no trade (counted). Open at data end: closed at last price (counted).

## Reported per cell and year
n, win %, avg R, total R, total pips, max drawdown R (by exit time), longest losing run (by entry), total R without
best 5, median holding hours. Baselines: (a) random E2-eligible bar inside the same visits (bars[1:], ok, same year),
same cell rules rebuilt at that bar, 1000 draws, p = share of draw totals >= real total R; also (a') random bar with the
real trade's stop distance (pips); (b) entry at the touch bar (own list and dedup).
MFE before the stop (S1-S4, no time limit; the stop minute's high excluded): share reaching 1R, 2R, 3R, 5R.

## Reading
"Good" = total R > 0 in both years AND above the random (a) mean in both years. "Strong" = also p <= 0.05 both years.
Chance count: each random draw uses the same random bar per trade across all 20 cells; count how many cells of that
fake entry rule are "good"/"strong". No cell is picked by total alone.
