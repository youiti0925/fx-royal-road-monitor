# PREREG fade_signs 「実験」 (EXPERIMENT; study gate not passed). Written before any fade_signs result was computed or drawn.
Question (owner M332/M333): a way to SEE that a move has lost force, to take profit or get off before giving the gain back.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). H1 and H4. Year 2 = from 2023-02-01.
Rides = research_pdca/dow_ride (entries and X0 exits unchanged). First its totals are reproduced (H1 -1321/-254, H4 +767/+317); else stop.
No parameter search, no variants, nothing added or adjusted after results.

## Common
- Signs are written for a long ride; a short ride is the mirror (prices and MACD multiplied by -1).
- Every sign is decided at a bar close with data up to that bar. Ride bars = the bars after the entry bar close up to the bar whose close ends the ride.
- A "firing" is an event: the first bar where the condition turns on (previous bar off). F1 and F6 fire when the latest known small high changes and passes the test.
- "In profit" = open pips at that bar close (closing-side price, minus entry, minus 0.5) > 0.
- ATR = ATR14 of that bar.

## Signs
- F1 lower high: marks C (1.5 x ATR reversal, only once known); the latest known small high is below the one before it.
- F2 stalling: at least 7 ride bars; the ride high is older than the last 6 bars (no higher high in them) AND mean body of the last 3 bars < 50% of mean body of the 3 before.
- F3 strong opposite candle: down bar with body >= 1.5 x ATR; or a bar making a new ride high with upper wick >= 2 x body (wick > 0) and close in the lower half of the bar.
- F4 stopped at a level: L = a major high (marks A, 3 x ATR, known by the previous bar) or a multiple of 0.50, with close < L and high >= L - 0.2 ATR.
- F5 (material, sma_1h slide 11) close re-crosses SMA20 against the ride. The slide's "stall" warning has no definition and is not coded.
- F6 (material, masterclass slides 15/18) MACD divergence: latest known small high (marks C) above the one before, MACD line (12,26) at that bar lower than at the earlier one.
- F7 (material, owner 10 steps step 7 + slide 16) MACD line (12,26) crosses below its signal line (9).

## Part 1
Best open profit = best minute price on the closing side while the ride is held (bid high / ask low), minus entry, minus 0.5; not below the realised pips.
Given back = best - realised. "Big winner lost": best >= +50 (H1) / >= +150 (H4) and realised <= 0.

## Part 3
Each firing while a ride is open and in profit. From that bar's bid close, over the next 12 bars (minute by minute): which comes first,
1 ATR against the ride or 1 ATR with it (same minute both, or neither = "none"). Share = against / (against + with).
Baseline = in-profit bars of rides where the sign did not fire. Permutation p (10,000 draws, seed 116): the same number of bars drawn at random
from all in-profit ride bars of that cell; p = fraction of draws with share >= the sign's (one-sided). Bars are not independent, so p is optimistic.
Also: mean open pips at the firing, mean best of those rides, share of firings where the ride's best had already happened.
7 signs x 2 timeframes x 2 years = 28 cells are looked at; about 1-2 would pass p < 0.05 by luck.

## Part 4
X0 = dow_ride. Xk-full = fill at the next bar's open after the first firing of Fk while in profit (nothing changes if X0 ends first); no re-entry until
dow_ride's next entry. Xk-half = half of Xk-full plus half of X0. Given back = best while held - realised (half: average of the two halves).
Per frame x year: rides, wins (pips>0), losses, win rate, pips, yen (10,000 units, 1 pip = 100 yen), average win / loss, given back.
The totals include no swap; the two years rose overall.

## Order
PREREG, pictures (H1 two windows, H4 strips 1, 4, 5), then totals.
