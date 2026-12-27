# PREREG zone_turn (実験 / experiment; study gate not passed, nothing owner-approved)
Written before any ZT result was computed or drawn. Nothing below is added or adjusted afterwards.
Question: every entry so far waits until an H4 swing point is "known", so it gets on about 2 ATR after the turn. What if the PLACE is fixed beforehand on H4 and the TURN is taken from M15 when price arrives there?
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 2 = from 2023-02-01.
Marks: wave_marks B (2 x ATR14 reversal, wick high/low). Big = H4, small = M15. A mark is used only from the close of the bar where it became known.

## Rule ZT (long; short is the exact mirror)
1. Flow: the last two known H4 highs rising AND the last two known H4 lows rising ("rising" = more than 0.5 H4-ATR14 above, as dow_ride / pullback_entry). Checked at the H4 close where the zone is fixed.
2. Zone, fixed at the H4 close where a new H4 high becomes known: top = the previous known H4 high (old ceiling), bottom = the last known H4 low (pullback low). If the low is at or above the old ceiling there is no band: no zone (counted). If that H4 close is already below the bottom: no zone.
   The zone ends when an H4 close is below the bottom, or when a new H4 high becomes known (then recompute; the old zone is dropped even if the new one does not qualify). Nothing else ends it. A = H4 ATR14 at the fixing bar.
3. Arrival: the first M15 bar, starting at or after the fixing time, with low <= top + 0.25 A.
4. Turn: the first M15 bar AFTER the arrival bar whose close is above the last known M15 swing high (marks as known at that close). Enter at the next M15 open. One entry per zone.
5. Stop: lowest M15 low from the arrival bar through the signal bar, minus 0.1 A. Fixed. Touch stop on minute data (long: bid low; short: ask high against highest high + 0.1 A); fill at the stop, or at the minute open if it opens beyond it.
   K14 exit: level = zone bottom; at each later H4 close it first moves to a newly known H4 low if higher (never back), then an H4 close below it exits at the next open.
6. Exits side by side on identical entries. ZT-hold = stop or K14. ZT-tp = full exit at the latest H4 high (the one that fixed the zone) by limit (long: bid high; fill at target, or minute open if beyond), else stop or K14. Same minute: stop before target.
   Because entries are identical, no entry is skipped for an open trade: trades can overlap (maximum number open at once is reported).
Costs: ask at least bid + 0.4 pips, plus 0.5 pips per trade. A trade belongs to the year of its entry; open trades are closed at that year's last minute.

## Compared
X0 (dow_ride H4; must reproduce +767 / +317, else stop) and PB1 H4 (+789 / +166), their own code unchanged (one position at a time, no stop).

## Order: PREREG, pictures (10 H4 strips as pullback_entry; 6 M15 zooms), then totals.
Zoom picks: first trade entered in strips 1, 5, 9 (if a strip has none, the next trade after its start); the 3 trades with the lowest ZT-hold pips (next ones if already picked).

## Counting
4 variants x 2 years x (all/buy/sell) = 24 cells, plus 12 two-year sums = 36 cells looked at.
trades, wins (pips>0), losses, win rate, pips, yen (10,000 units, 1 pip = 100 yen), average win/loss,
median stop distance in pips (ZT: entry to stop; X0/PB1 have no stop: entry to the first exit level),
median entry distance in H4-ATR: own measure (ZT: fill minus lowest M15 low since arrival, / A; X0/PB1: as pullback_entry, from the first exit level),
and one common hindsight measure for all (fill minus the H4 low mark of the full-history list at or before the entry bar; report only),
trades per week (owner target: big waves 1 a week), buys and sells separately (the two years rose overall),
pips without the 5 largest trades, zones formed / reached / entered, buy and hold (same window as pullback_entry),
random baseline: 1,000 draws per cell; each trade keeps its side and holding time (M15 bars), start bar drawn uniformly and independently in the year (overlap allowed, no stops);
mean, 95th pct, p = share >= rule. Same method for all four variants. Seed 119.
