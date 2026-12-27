# PREREG sma_ride2 (実験 / experiment; study gate not passed). Written before any sma_ride2 outcome was computed or drawn.
Question (owner): 「平均線だけで乗って降りてって、どこで乗ってるの？それなりに来た時に乗るって理解してるんだよね？」
Get on only after the move has clearly got going, not at the cross. The materials give no number for "clearly": see ASSUMPTIONS.csv.
Data, frames, fills, costs, years: exactly as ../sma_ride/PREREG.md (engine imported from ../sma_ride/code/ride.py). H1 and H4 only.

## Variants (fixed; nothing added or tuned)
- A0: sma_ride rule A unchanged (always in). Must reproduce A H1 +2,167 / +56 and A H4 -52 / -435; otherwise stop.
- A "cross segment" = an unbroken stretch of A0's side. In E1-E3 one gets on at the first bar of a segment meeting the condition, and
  stays until the segment ends (first close back across SMA20), then flat until the next condition. If the bar that ends a ride
  already meets the condition for the other side, one gets on the other side at once.
  - E1: (close - SMA20) on the segment's side >= 1.0 x ATR14 of that bar.
  - E2: 3 consecutive closes strictly beyond SMA20 on that side.
  - E3: close strictly beyond SMA20 AND (SMA20 now - SMA20 3 bars before) has that side's sign.

## Order
PREREG, then pictures (the two 3-week H1 windows of sma_ride, same seed 108), then totals.

## Counting
- Per variant x frame x year: rides, W (pips>0), L, win rate, pips, yen (1 pip = 100 yen), share of minutes in the market, average win,
  average loss, pips without the 10 largest rides.
- Compare: buy and hold (as sma_ride); random: 1,000 draws per cell. Each draw takes the variant's own (holding length in fill bars,
  side) pairs, shuffles them and places them at random without overlap on the year's fill bars; same prices and costs.
  p = share of draws >= the variant's total. Seed 114.
- 3 new variants x 2 frames x 2 years = 12 cells are looked at (plus 4 baseline cells), on data used many times. No confirmation.
