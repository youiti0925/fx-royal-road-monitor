# PREREG tp_places 「実験」 (EXPERIMENT; study gate not passed). Written before any tp_places result was computed or drawn.
Question: does taking profit at a chart PLACE (the next higher-timeframe swing high/low), fixed before price gets there, beat getting off at a random in-profit moment?
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). H1 and H4. Year 2 = from 2023-02-01.
Rides = research_pdca/dow_ride (entries unchanged). First X0 totals are reproduced (H1 -1321/-254, H4 +767/+317); else stop.
No parameter search, no variants; nothing added or adjusted after results. Text is for a long; a short is the mirror.

## Level
- Higher frame: H4 bars for H1 rides, daily bars for H4 rides. Marks = wave_marks method B (2 x ATR14 reversal, wick), all marks since 2022-02-11.
- "Known at time T" = the mark list as of the last higher bar whose end is <= T.
- L1 = the lowest known swing high price strictly above the entry price (the fill price, ask), known at the entry minute. Short: highest known swing low strictly below the entry (bid). No such mark = no target: the ride is X0.
- Reached = first minute, from the entry minute while X0 still holds (X0's exit minute excluded unless the ride is closed at year end), whose bid high >= L1 (short: ask low <= L1). Fill = L1 (never better), minus 0.5 pips extra, as dow_ride.
- L2 (ladder) = the lowest known swing high strictly above L1, known at the minute L1 is reached (same test from that minute on; may fill in the same minute).

## Exits
- X0: dow_ride as is.
- P1-full: all off at L1, else X0. P1-half: half off at L1, half as X0.
- P2: half off at L1, the other half at L2, else X0 (no L2 = X0).
- P3: P1-half; after L1 is reached, the remaining half also gets off at the next bar's open after the first trading-frame bar close (bar closing after the touch minute, before X0 ends) that is below the entry price (bid close; short: above). X0's own line still applies, so the effective line is the higher of the two.
- R (control): all off at the next bar's open after a bar close drawn uniformly from the ride's bar closes with open profit > 0 (after costs), same rows as fade_signs; a ride with none is X0. 1,000 independent draws, seed 117. R-half = (R + X0)/2.

## Counting (per frame x year x exit)
Rides, wins (pips>0), losses, win rate, pips, yen (10,000 units; 1 pip = 100 yen), average win, average loss, given back
(best open profit while that part was held, minus its result, as fade_signs; halves averaged), rides with an L1, rides where L1 was reached,
(P2) rides where L2 was reached, median (L1 - entry) / ATR14 of the trading frame at the signal bar. R: mean, 5th and 95th percentile of the totals.
p = share of the 1,000 control totals >= the exit's total (one-sided). Main comparison: P1-full against R; P1-half, P2, P3 against R-half.
Cells looked at: 4 exits x 2 frames x 2 years = 16 main cells (about 1 would pass p < 0.05 by luck). The other pairing is also written (32 in all).

## Order
PREREG, pictures (H1 2022-03-14..04-04 and 2023-08-28..09-18; H4 strips 1, 4, 5 of dow_ride), then totals.
