# Big trend as a position (experiment). Written before any result of this folder was computed; no tuning after

Experiment (M230/M243). Not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY. Results only for 2022-02-11..2024-01-31; data read < 2024-02-01 (`own.load()`, files 2022..2024 cut at Feb).
y1 = 2022-02-11..2023-01-31, y2 = 2023-02-01..2024-01-31. Both years were already used by earlier work.

## Bars and fills
- H4 / D: New York 17:00 boundaries, Friday-17:00 one-minute bucket dropped (clean v2 frames).
- A rule is read at each closed bar of its frame. Change filled at the first 1m open >= bar end + 1 min.
  Long opens at ask, closes at bid; short the reverse; spread floor 0.4 pip (`own.Walk`). +0.5 pip per position opened.
  Swap NOT included. Fixed 1 lot. At 2022-02-11 00:00 the state of the last closed bar is taken. All closed at data end.

## Rules (9; R1-R3, R7 are the owner's direction rule, R4-R6 are standard ones)
- R1 owner daily: `own.direction()`, swings 5/5 (up until the last push low is closed through; mirrored for down).
- R2 the same on H4. R3 R1 and R2 agree, else flat (read at every H4 close).
- R7D, R7H4: R1 and R2 with swings 3/3.
- R4 daily close > SMA200 of daily closes = long, < = short. Only bars from the 2022 file exist inside the allowed data
  (older files are forbidden), so it is flat until 200 daily bars exist.
- R5-20, R5-60: sign of daily close minus the close 20 / 60 bars earlier. R6 daily close above / below SMA20.
- Before a rule has enough bars it is flat.

## Measures, per year and per calendar quarter
- Equity marked on H1 bar closes (liquidation side). Year/quarter pips = change of equity inside it, open trade included.
- Time long/short/flat = share of H1 marks. Flips = changes of position. Max drawdown from those marks. Longest time under
  water = calendar days from a peak until equity is back (or the period ends). Trade = holding cut at period edges; worst
  trade, and pips minus the best trade.
- (a) always long. (b) random times: same start position, same order of positions, same number of changes, at random
  closed bars of the rule's frame inside the year, 1000 draws, seed 1: mean, 95th pct, p = share >= real.
  (b2) second control: the rule's own position series circularly shifted inside the year (keeps long/short time), 1000 draws.
  (c) the rule delayed by one bar of its frame.
- Turn lateness: for each change into long (short): fill price minus the lowest (highest) price since the rule last left
  long (short) = pips already gone; then the pips of the holding until the next change = pips kept. First holding excluded.

## Combination with the known entry place
- Touch = clean v2 visit (`v2.World.visits(V2)`, its own D/H4/wave filter unchanged), first bar of the visit, no candle rule.
  Overlaps per side by the old rule (H4 wins a tie).
- Buy a touch only if the direction rule is long at that bar's close (sell mirrored). Stop = wave start - (spread + 1 pip).
  Exit only by the stop or when the rule leaves that side. Every touch is a new 1 lot (all open lots counted).
  Second row: only when no lot is already open (max 1 lot). Fill at/beyond the stop = no trade. Compared with holding.

## Reading, fixed now
- "Right most reliably": positive in both years, above random mean (b) in both, and the count of positive quarters.
- Flag = positive and above (b) mean in both years. With no edge about 0.25 x 9 = 2.3 rules would be flagged at most
  (rules overlap, so not independent). Strict flag = p <= .05 both years (chance 0.02 rules).
- "Best standard rule" for the picture = the R4-R6 row with the highest smaller-year pips.
- Owner's yardstick (M260) 1,100 pips a month is written beside every monthly number.
