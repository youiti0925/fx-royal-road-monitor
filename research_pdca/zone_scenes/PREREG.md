# PREREG zone_scenes (実験 / EXPERIMENT; no study_gate; not the royal-road verification)
観測専用 / READY通知不可 / 売買未使用. Written 2026-12-29 before the finder was run. No results, win rates or outcomes are computed.

## Purpose
Find the moments where the big conditions of the materials hold (independent of the old mechanical build) and draw ONE sample sheet.

## Data
USDJPY M1 (data/ohlc/fxcm_m1), 2022-02-11 .. 2024-01-31. Holdout / old folders are not opened. Only bars closed at or before the H1 close T.
H4 = New York 17:00 days; daily = 07:00 JST days, weekly = Monday..Friday, both built from H1; only COMPLETED days / weeks are used by the finder.

## Direction (CORE K07 K08 K13 K14 K15) - code/dow.py
The rule the owner confirmed on a 4-hour picture (M166 「あってる」): swings = 5 bars each side; the trend stays until a candle BODY CLOSE breaks the last
pullback low / rally high before the extreme. Applying it to weekly, daily and H1 too is an AI assumption (M166 showed H4 only; K16 is open).
This replaces sheet20's "latest HH or LL" rule.
(a) daily and H4 direction agree (up = buys, down = sells) and weekly is not opposite (weekly unknown: allowed, flagged).

## Leg (CORE K31 K32)
Variants, never mixed:
- D  = latest DAILY leg (zigzag 3 x ATR, as sheet20): last confirmed daily low (buys) / high (sells) to the furthest price since.
- H  = latest H4 leg (zigzag 2 x ATR).
- WD / WH = the whole flow (daily / H4): from the point where the current direction started to the furthest price since.
  Added because the owner's records DO decide K32: M164 (start of the flow to the latest end), M167/M168 (B = whole flow is the main one,
  A = last leg recorded separately). D and H (asked for in this task) are the "A" kind.
(b) after the leg's extreme, the pullback reached at least 50% and has not gone beyond 78.6% (deeper than 61.8% is kept and shown).

## Level (CORE K23 K36)
(c) a flipped level or a horizontal band with 3+ touches overlaps [zone - 0.5 H4 ATR, zone + 0.5 H4 ATR], zone = 50..61.8% prices.
Bands = sheet20's rule (2-bar H4 pivots, width 0.25 H4 ATR, touches 4+ bars apart), window 26 weeks of closed H4 bars.
Flipped (buys): 2+ touches as ceiling, then an H4 body close above it by 0.3 H4 ATR or more, coming from inside/below, and no later body close
below it by 0.3 ATR. Sells mirrored. Counts are reported with and without (c).

## Moment (CORE K24 K40)
(d) first H1 bar, later than the first bar that reached 50%, with a body in the trend direction whose close is beyond the previous H1 high (buy) / low (sell),
while (a) and (b) hold. A VISIT starts when an H1 bar reaches the 50% price; it gives at most one scene. After a scene, or after price leaves without one,
the next visit needs price to have left the zone first (buys: a whole H1 bar above the 50% price + 1 H4 ATR; sells mirrored) and then to REACH THE ZONE AGAIN.
A change of direction or of the leg also ends the visit.
(Corrected 2026-12-29 after the first count: the first code did not require the zone to be reached again and listed the same move many times. No outcome
had been computed or looked at. First count: D 35 (31 with c), H 40 (19), WD 50, WH 55.)

## Levels of the trade (CORE K52 K53 K57), fixed at T, not used as filters
entry = open of the next minute (= next M5 open; buys at ask, spread floor 0.4 pip). stop = pullback extreme -/+ 0.1 H4 ATR.
target 1 = near edge of the nearest major opposite level (H4 band 3+ touches with a daily swing inside: 5 weeks, else 26 weeks, else nearest daily swing).
This is also the owner's answer when targets differ (M162 Q7). target 2 = the leg's extreme. Reward/risk and wall distance are printed as facts.

## Sample sheet
The first scene in time of variant D that has (c); if D has none, the first of H. No other choice is made.
