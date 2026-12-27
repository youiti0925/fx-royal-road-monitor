# zone_turn_diag — 実験・後から分けただけ (description of the 42 ZT-hold trades; no new rule)
USDJPY 2022-02-11..2024-01-31. Run: `python -B code/diag.py`, then `python -B code/pic.py`.
Sees: the existing trades, H4 marks A/B, daily marks B, zones. Does not see: lines, shapes, candles, news, time of day.
Each split is only 42 trades; no p-values, no rule drawn. Big legs are hindsight (marks A), so "available pips" is not an achievable target.

Files: tables/trades_with_columns.csv, tables/splits.csv, tables/big_legs.csv, ../../docs/research/round120/big_moves.png

Definitions
- daily state: last closed daily bar; marks_not_yet = fewer than 2 highs and 2 lows (before 2022-04-28).
- pos60: (entry - low) / (high - low) of the last 60 closed daily bars; too_early if fewer than 60.
- H4 swings in state: confirmations since the H4 state began, counted when the zone was fixed (1 = just flipped).
- inside at creation: H4 close that fixed the zone was already at or below the top edge (above, for sells).
- arrival to entry: clock hours, weekends included.
- big leg: consecutive marks A, at least 4 x H4 ATR (ATR at leg start). The unfinished last leg (after 2024-01-28) is not counted.
- captured: price move of same-direction trades while open inside the leg, overlapping trades counted once. Not the trade's P/L.
- why missed (first that applies): arrived zone without entry = reached_no_m15_turn; arrived zone already entered = zone_used_before_leg;
  zone alive but no arrival = zone_never_reached; no zone and H4 state opposite on >50% of bars = state_opposite; else no_zone.

Seen
- Daily with 13 (3W10L, +85), against 10 (1W9L, -156), none 15 (4W11L, -677), marks not yet 4 (2W2L, +823).
- H4 swings 1: 11 trades -227; 2: 12, +947; 3+: 19, -647. "Just flipped" is not the worst group.
- #19, #20 are daily-against and swing 1; that group is 6 trades, 1W, +80 (includes #10, +329).
- 107 big legs, 43,218 pips; captured 6,967. 23 legs had a trade open (22 captured > 0). Missed 84: no zone 49 (18,724), state opposite 24 (8,919),
  never reached 7 (3,659), zone used 3 (1,080), no M15 turn 1 (204).
