# Wave shape / range recognition (observation only; no trade outcomes; study_gate not passed)

Run: `code/run.py` (counts, comparison, truncation test: 0 differences), `code/pics.py` (pictures in
`docs/research/round96/`). Rules: `PLAN.md`, constants: `ASSUMPTIONS.csv`. Tables: `tables/`.
The current system has no range state. It was not changed; this is recognition only.

Read: CORE K10-K21, owner_decisions (M162-M202 parts), RULE.md, doctrine lines 208/264/396, own.py detector.
Not read: the owner's slides and images again, the full owner_messages.txt.

## Counts (year 1 / year 2)
Share of bars in "range" (the rest up / down / unknown):
| | A | B | C |
|---|---|---|---|
| daily | 41 / 48% | 2 / 43% | 13 / 51% (unknown 87% in year 1) |
| H4 | 49 / 47% | 46 / 29% | 35 / 39% |
| H1 | 48 / 47% | 40 / 49% | 45 / 42% |

H4 under the other reading (trend kept until the pullback swing is broken): A 34/35, B 25/21, C 18/30%.

Range boxes per year; median length (bars) and height (pips):
| | A | B | C |
|---|---|---|---|
| daily | 7 / 7; 8.5; 1070 | 1 / 3; 12; 1860 | 2 / 2; 29; 2470 |
| H4 | 41 / 56; 7; 312 | 20 / 18; 15; 516 | 13 / 16; 17; 855 |
| H1 | 197 / 186; 8; 144 | 72 / 92; 17; 254 | 62 / 69; 19; 393 |

Delay: a trend state becomes known a median 5 (A), 5-8 (B), 10 (C) bars after the swing that causes it (a break of
the pullback swing is immediate). From the first swing of a box to the box being known, H4: 37 / 66 / 160 bars.

Waves (last HL to latest HH, or mirrored), H4: A 128 waves, median 12 bars, 274 pips; B 68, 22, 430; C 48, 65, 629.

## The current 134 entries (dates and sides only; H1 wave 111, H4 wave 23)
| on the entry's own wave timeframe | A | B | C |
|---|---|---|---|
| (a) range | 54 | 46 | 50 |
| (b) same wave seen | 27 | 19 | 5 |
| (c) not seen: another wave, same side | 46 | 61 | 72 |
| (c) not seen: opposite trend / unknown | 5 / 2 | 4 / 4 | 2 / 5 |
| daily range | 51 | 44 | 52 |
| H4 range | 52 | 44 | 37 |
| daily or H4 range | 79 | 78 | 78 |
| daily range while H4 is one-way, same side as the entry | 26 | 30 | 38 |
| inside a drawn box (wave timeframe) | 31 | 24 | 27 |

"Same wave" = bar overlap >= 0.5 (assumption W10).

## What the pictures show (visible only; no candidate is clean)
A. Right: daily 2022-05..08 and 2023-03 sideways are grey. Wrong: short colour slivers; grey while price rises
steadily (H4 2023-08-08..15); many boxes of a few bars; boxes are much taller than the candles in them.
B. Right: H4 2023-03 reads up, range, down. Wrong: H4 2022-06 grey during the rise 6/2-6/15; daily stays "up" through
the fall from 151.9 (Oct 2022) until Jan 2023 (no daily bounce of 3 bars' size).
C. Wrong: H4 2023-03 "up" while price falls 138 to 130; daily 2023-04..05 "down" while rising; daily unknown until
Dec 2022.
All: "range" here means "not a neat HH+HL or LH+LL", including the wait after a break, so it is wider than the boxes
and wider than what an eye may call a range.

## For the owner
1. A / B / C: `compare_ABC_h4_202303.png`.
2. Lower high while the low still holds: range at once, or trend continues (K13 vs K14)?
   `compare_range_rule_h4_202209.png`. The three fixed months hardly differ (0 / 0 / 1 bars).
3. K11 (daily range, H4 one-way) is NOT open: the owner answered "follow the 4-hour direction" (M164,
   owner_decisions.md). Only worth re-confirming now that "range" is drawn; 26-38 of the 134 entries are this case.
Already on record: M166 approved H4 5-bar swings with "trend until the break" on one picture, and 10-bar was dropped.
That picture had no range state. A is the same swing size but forces highs and lows to alternate (W05).

## Limits
- No January 2022 warm-up (W11), unlike the current system, so early states are unknown.
- A swing replaced by a more extreme one of the same type is not drawn, though the band used it at the time.
- `tests/test_study_gate.py::test_no_new_outcome_script_without_require` flags these 3 scripts by wording
  ("pips", "outcome"); it already flags 318 other files here. No trade outcome is computed. Not edited or worked around.
