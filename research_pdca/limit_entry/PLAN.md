# Waiting orders instead of market orders (experiment): plan, written before any outcome was computed

Experiment (M230/M243), not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY, entries 2022-02-11..2024-01-31 (y1 to 2023-01-31, y2 from 2023-02-01), data < 2024-02-01 (`own.load()`).

## Cells (16 = 4 frames x 2 levels x 2 exits). Direction filter and frames
| W | direction filter (all up for a buy, last closed bars) | wave frames | entry frame (order updated at its closes) |
|---|---|---|---|
| base | D, H4, and the wave frame | H4, H1 | M15 |
| M30 | H4, H1, M30 | M30 | M5 |
| M15 | H4, H1, M15 | M15 | M5 |
| M5 | H1, M15, M5 | M5 | M1 |
Mapping = small_same_entry rows B, M, M-noH1, S. M30 is new (put at the M row's step). The order level is updated at
each close of the ENTRY frame (M15 for base; M5 or M1 below), not at M15 closes for the small frames: a 15-minute-old
level would be stale for a 5-minute wave. H4/D drop the Friday-17:00 bucket (clean v2). Sells mirrored.

Wave = clean v2 (protected low after the turn -> highest high since; one pullback = one (end high); used pullbacks
never return; dead if price goes below the start or a wave bar closes beyond 78.6%). Levels L = 50%, 61.8%.

## Orders
- Buy limit at L, live from the entry-frame close that shows it, only while the filter is up and price has not yet
  touched it. Cancelled: new extreme (replaced), wave dead, filter off. After a touch a cancel is final.
- "Visit" = 1m bid low reaches L while the order is live. Overlapping visits of the same side: clean v2 rule (keep the
  first; H4 wins a same-bar tie), applied inside each cell.
- Fill: 1m ASK low <= L - 0.1 pip. Price = L (conservative). Alternative reported: ask open if it opened below L.
- Take profit = sell limit: bid high >= target + 0.1 pip, filled at target. Not counted in the fill minute.
- Stop = stop order: bid low <= stop, filled at stop - 0.5 pip, or the bid open if worse. Stop and target in one minute = stop.
- E1: stop = wave start - (spread + 1 pip), target = wave extreme.
- E2: stop = 78.6% - (spread + 1 pip), target = nearest confirmed (5/5) swing high of the entry frame between wave start
  and the order, above the entry and below the extreme; else the extreme.
- SYM (extra reading, not a cell): stop = E1 stop, target = L + (L - stop).
- Spread = last closed bar's spread (floor 0.4). Open at data end: closed at last price. No swap.

## Market orders on the same visits (same exits, same stop/target-order model)
Entry = first 1m ask open >= signal close + 1 min, plus 0.5 pip. No trade if that price is at/beyond stop or target.
- MKT_touch: signal = close of the entry-frame bar that touched L (no candle condition).
- MKT_signal (the confirmed clean v2 entry): first later bar of the visit, pullback alive, filter up, close > open and
  close > previous close. Also shown without the extra 0.5.

## Random (1000 draws, seed 91); buy limit at a random level, same stop/target places, same fill model
- A: every pullback that got an order (touched or not), live in the same time windows, level uniform between the stop
  and the bid close when the order was first placed (uses nothing later).
- B: the same, only the touched visits (literal "same visits"; knows price reached L).
Compared per trade (random fill counts differ). p = share of draws with mean pips/trade >= real. SYM has A and B too.

## Flag (fixed now)
A cell is flagged only if in BOTH years: total pips > 0, and pips/trade above the mean of random A AND of random B.
Chance: share of random draws meeting the same rule against its own random mean, summed over the 16 cells.
No tuning. Sensitivity (reported, not used to choose): stop slippage 0.5/1.5; fill-through 0.1/0.5/1.0 pip (entry and target).
"Most consistent cell" for the cards = flagged, else highest worse-year pips/trade with >= 20 trades in each year.
