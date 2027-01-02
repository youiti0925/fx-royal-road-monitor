# Nested waves and bounce lines (observation only; no trade outcomes; study_gate not passed)

Run: `code/run.py` (counts, statistic, truncation test: 0 differences on D / H4 / M15, 4 cut points each),
`code/pics.py` (pictures in `docs/research/round98/`). Rules: `PLAN.md`; constants: `ASSUMPTIONS.csv` (all AI assumptions).

Sees: USDJPY swings, structure, pullback depth, horizontal and slanted line history. Does not see: Fibonacci, patterns,
candle signs, round numbers, higher-timeframe agreement. Nothing in the live system was changed.

## Main finding on lines
"Bounced many times" did not mean "more likely to bounce next time", and swing lines were no better than lines at
random prices (share of later visits that bounced; earlier bounces 0-1 / 2 / 3+):
- H4 swing lines: 53 / 51 / 45% (131 / 118 / 308 visits). Random lines: 51 / 49 / 46%.
- M15 swing lines: 56 / 53 / 47% (1482 / 1613 / 5520). Random lines: 61 / 52 / 48%.
- 3+ group by year, H4 swing: 42 / 47%; M15 swing: 47 / 47%.
This is for this bounce definition and margin only (K19 open). It is not proof that no line matters.

The first version counted every return to the line (one line reached 52 bounces) and gave about 70-80% for everything,
random lines included. A "new visit" rule (V18) was added after seeing those counts. Both versions are in
`tables/next_visit_bounce.csv` (rearm 0 = first, 2 = current); neither shows an advantage for more bounces.

## Counts
Share of bars up / down / range / unknown (level-1 swings): D 55/7/22/16, H4 39/21/37/2, M15 33/22/44/0%.
Confirmation delay, median bars (max): big D 4 (18), H4 6 (37), M15 5 (85); small 5.
Lines near price at sampled times (usually 6 per time), by plain bounce count 0-1 / 2 / 3-4 / 5+:
H4 114 / 119 / 176 / 132; M15 139 / 166 / 316 / 365.
By weighted strength <=0 / 0-1 / 1-2 / >2: H4 178 / 185 / 105 / 73; M15 289 / 321 / 242 / 134.

## Change made while building
The first nested version still dropped the 2023-03-10 bounce inside the big fall (two small highs in a row kept only the
higher). The low between is now also a small turn (V19). Previous picture: `waves_h4_202303_before_gapfill.png`.
Line numbers before this change: `tables/next_visit_bounce_before_gapfill.csv` (same conclusion).

## What is visible in the pictures
`waves_h4_202303`: right - the big fall from 3/8 and the 3/10 bounce inside it now both show. Wrong - three small
zigzags in 3/1-3/8 are drawn as "big", the same rank as the big fall.
`waves_h4_202206`: wrong - grey "range" while price rises 6/2-6/15 (known late).
`waves_h4_202308`: wrong - short legs get "big up / big down" because the name compares only with the leg before.
`waves_daily`: right - the main rises and the fall from Oct 2022 read as one leg each. Wrong - "up" stays on through
most of that fall, until Jan 2023; many short legs near Jan 2023 and Dec 2023 are called big.
`lines_h4_*`: several lines turn price at their dots; others are crossed repeatedly (scene 3 line 3; the slanted line
there). Dots can sit before the swing that created the line (history is looked up backwards, not ahead).
`lines_m15_*`: scene 1 falling slanted line: 1 bounce, 9 passes. Scene 5 rising slanted line starts on one long wick.
Scene 6 "3rd strongest" has 0 bounces (nothing better nearby).
`now_card`: the reading is consistent with its chart. The random date is in a push, so no pullback depth for now, and
the only line below is 158 pips away with 1 bounce; no line above.
Yellow wave names are hindsight labels; the bottom band and the card are what was known at the time.

## Questions for the owner
1. 2023-03 picture: is the zigzag of 3/1-3/8 "big waves", or one sideways part inside a bigger wave?
2. Line pictures: point to one line you would use and one you would not. What differs? (Count alone did not work.)

## Read / not read
Read: CLAUDE.md, LESSONS (incl. 8), wave_range README / code / assumptions / compare picture, royal_repair README
(sections 1-6), round95 card_2 and card_4, CORE K13-K24, owner_decisions lines on waves / lines / touches.
Not read: the owner's slides and images, full owner_messages.txt. No 2024-02+ data; holdout / old files not opened.
