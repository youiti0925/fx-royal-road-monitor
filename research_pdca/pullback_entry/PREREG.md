# PREREG pullback_entry (実験 / experiment; study gate not passed)
Written before any PB result was computed or drawn. Nothing below is added or adjusted afterwards.
Question: dow_ride gets on at the far end of each swing. Is it better to wait for the pullback and get on when it has ended? Entry places compared; exit unchanged.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). H1 and H4. Year 2 = from 2023-02-01.
Marks: wave_marks B (2 x ATR14 reversal, wick high/low), used only from the bar where known.
"Rising" (sell: falling) = later of two known marks beyond the earlier by more than 0.5 ATR14 (ATR at the later mark), as dow_ride.
Long shown; short is the mirror.

## Entries (fill at next bar open)
- X0: dow_ride unchanged (last two lows rising, bar closes above last known high). Must reproduce H1 -1,321 / -254, H4 +767 / +317, else stop.
- PB1: on the bar where a new swing low becomes known: that low is rising vs the previous known low AND the last two known highs are rising. No break of the high needed. One entry per low.
- PB2: PB1 and the higher frame is up at that bar's close (last two highs rising and last two lows rising, B marks). H1 -> H4 state; H4 -> daily state. Only higher bars already closed are used.
- PB3: PB2 and new low <= previous swing high (the second-latest known high, which the latest high broke) + 0.5 ATR14 (ATR at the low). Any depth below is allowed (wick).

## Exit (all four, as dow_ride)
Level = the low known at entry (PB: the new low). Moves only in the ride's favour to any newly known low. Bar close beyond the level -> off at next open. Then flat. No stop, no target.
An entry signal while already riding (either side) is skipped (not kept for later). Exit is tested first on the same bar.
Fills, costs (ask at least bid+0.4, extra 0.5 pips), year split: dow_ride / sma_ride2.

## Order: PREREG, pictures (H1 2022-03-14..04-04 and 2023-08-28..09-18; H4 two years in 10 strips), then totals.

## Counting
Variant x frame x year x (all/buy/sell) = 4 x 2 x 2 x 3 = 48 cells (plus two-year sums). rides, wins (pips>0), losses, win rate, pips, yen (10,000 units, 1 pip = 100 yen), average win/loss, median entry distance (fill price minus the low used as first level, in ATR at signal bar; bid), rides per week (owner target: small waves several a day, big waves 1 a week), pips without the 10 largest rides, buy and hold,
random: 1,000 draws per cell of the rule's own (holding length, side) pairs placed without overlap: mean, 95th pct, p = share >= rule. Seed 118.
