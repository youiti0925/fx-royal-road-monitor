# zone_turn: place on H4, turn from M15. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01. Rules: PREREG.md (not changed after results). Run (code/): python -B pics.py, then tally.py.
X0 reproduces +767 / +317, PB1 +789 / +166. Cut-off history gives the same ZT signals.
**Sees:** H4 highs/lows (old ceiling, pullback low), M15 highs/lows, bar close, wicks. **Does not see:** slanted/horizontal lines with touches, chart shapes, candle shape, Fibonacci, moving averages, daily or higher frame, news/intervention, time, swap, reward/risk minimum.

## Two years, spread + 0.5 pips, 10,000 units (tables/rows.csv; 36 cells looked at = 4 variants x (2 years x 3 sides + 3 two-year sums))
- ZT-hold: 42 trades, 10W 32L, 23.8%, +73 pips, +7,321 yen. year1 +308, year2 -235. buys +62, sells +12. avg win +227 / loss -69. stop 62 pips. 0.42/week. without top 5: -1,880. p .58.
- ZT-tp: 42, 17W 25L, 40.5%, +56, +5,647. year1 -290, year2 +347. buys -274, sells +331. avg +108 / -71. without top 5: -1,132. p .40.
- X0: 36, 13W 23L, 36.1%, +1,084, +108,420. +767 / +317. buys +1,422, sells -337. p .44.
- PB1: 40, 13W 27L, 32.5%, +955, +95,530. +789 / +166. buys +1,029, sells -74. p .45.
- Buy and hold: +3,207. The two years rose overall, so buys had the tail wind.
- Entry distance, own measure (H4-ATR): ZT 0.94 (from the low since arrival), PB1 2.12, X0 3.12 (from the last known H4 low). Common hindsight measure: ZT 1.67, PB1 2.09, X0 3.10.
- Median distance to exit: ZT stop 62 pips; X0 156, PB1 106 (to the first K14 level; they have no stop).
- Zones formed / reached / entered: 65 / 51 / 42 (year1 31/23/20, year2 34/28/22).
- ZT-hold: 30 of 42 end at the stop, 12 at K14; up to 3 trades open at once. ZT-tp: 24 stop, 17 target, 1 K14.
- Lowest p: .018 (ZT-tp sells year2, 10 trades); about 2 of 36 cells below .05 are expected by chance.

## Pictures (docs/research/round119), AI's eye; owner has not judged
- h4_01: old-ceiling zones are where one would wait; #1 #4 near the turn; #3 bought 0.7 yen above the zone after the bounce.
- h4_02: May sells sit in a range and sell low (#6 #7). The June rise 127->137 has no usable zone at all. #8 good.
- h4_03: Aug-Sep rise 131->145 missed: three zones far below, never reached.
- h4_04: Oct rise missed (zone 143.6-145.3 never reached). #14 bought after the intervention spike, stop 247 pips.
- h4_05 (Dec 22-Jan 23): 3 trades, 3 losses (-92, -68, -76). Misses the 12/20 drop and the mid-January drop. #20 buys in a falling market because H4 turned "up" on one spike.
- h4_06: #21 #22 good places; #23 #24 sell after the fall; #25 stopped just before the turn.
- h4_07: May rise 134->141 missed. #26 stopped just before the turn. #29 good.
- h4_08: #31 whipsaw; #32 entered above its own target; late-Aug dips (8/21, 8/25, 9/1) never reach the zone.
- h4_09: stops hit by spikes (#33, later rose); October and early-November pullbacks missed.
- h4_10: #39 sells near the top of the bounce (good). The January rise 141->146 missed. #42 stopped just before the turn.
- Zooms: m15_first_strip1/5/9 (#1, #18, #33), m15_loss1..3 (#14, #12, #3).

## Verdict
Not better. It gets on nearer (0.9 vs 2.1-3.1 H4-ATR by its own measure; 1.7 vs 2.1-3.1 by the common one), but makes about nothing (+73 / +56 pips against +1,084 / +955) and is not above chance. Without 5 trades it is far negative.

## Defects
1. The place is not really decided beforehand: an H4 high is "known" only after a 2 x ATR fall, so in 38 of 51 arrivals price was already inside the zone on the first M15 bar.
2. Zones are wide (median 2.5 H4-ATR) and the arrival test only looks at the top edge.
3. "First M15 close above the last small high" is weak: 18 of 42 signal closes are already beyond the old ceiling; several are stopped just before the real turn.
4. Strong one-way moves give no zone or one that is never reached (June 2022, Aug-Oct 2022, May 2023, Jan 2024).
5. K56 (RR 2 or better) not applied; K36 "held twice, broken strongly" not checked; K40 candle reversal replaced by a swing break; no lines or shapes.
6. ZT-hold allows overlapping trades (max 3); X0/PB1 are one at a time.
7. Trade numbers are small (20-22 per year); 0.42 a week against the owner target of 1. No separate checker.
