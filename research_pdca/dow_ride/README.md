# dow_ride: ride while the pullback lows keep rising. 実験 (EXPERIMENT), study_gate not passed, nothing owner-approved
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01. Rules: PREREG.md. Run (code/): python -B pics.py, then tally.py.
**Sees:** bar close, B-size highs/lows (wicks), the last pullback low/high. **Does not see:** lines, shapes, box/range, higher frames, size of the move, news, time, swap. No stop, no target.
Pictures: docs/research/round115/h1_wave.png, h1_box.png, h4_01..10.png. Numbers: tables/rows.csv.
(pips in pictures are not cut at the year boundary; tables are. H4 rides cannot start before bar 76, early Mar 2022, as sma_ride2.)

## Results, two years added (spread + 0.5 pips; 10,000 units)
- H1: 164 rides, 51W 113L, 31.1%, -1,575 pips, -157,530 yen (year1 -1,321, year2 -254). About 1.6 rides/week (target for small waves: several a day).
- H4: 36 rides, 13W 23L, 36.1%, +1,084 pips, +108,420 yen (+767, +317). 0.33-0.38 rides/week (target for big waves: 1).
- Same period: sma A0 H1 +2,223, H4 -487; buy and hold +3,129. Random (matched) p: H1 0.89 / 0.64, H4 0.37 / 0.53.
- Buys/sells: H1 +310 / -1,885; H4 +1,422 / -337. The two years rose overall, so buys carry that rise.

## Pictures, AI's eye (owner has not judged)
- H1 wave window: much fewer rides; 3/22-3/30 stays on the whole rise (+337). Thrown off 3/18 (the rise then continued, lost -43 on the flip), on late 3/22.
- H1 box window: bad. 5 rides, gets on at the end of each swing; the 9/1-9/5 rise (about 340 pips) has no ride.
- 01: right. One ride 3/4-4/27, +1,142.
- 02: short at the turn loses -264; short 5/13-5/30 ok. Rides NOTHING on 127.5->137 in June (lows 'equal' within 0.5 ATR, then one lower low).
- 03: 7/22 short and 8/17 long sit well; 8/5 long -162 gets off late. 8/17 on late-ish.
- 04: October long gives back 152->146.5; short 10/28 on at the bottom (-239); November short ok.
- 05: worst. Six rides, all losses, mostly on after the move and off at the other end; the January fall to 127 is not ridden short.
- 06: March short and April long good; 2/24 long gets off late (-54); 2/10 short wrong (-180).
- 07: choppy; three small shorts against the rise; 5/15-5/24 rise ridden only from 5/24; on late 6/16.
- 08: poor. July fall 145->137 not ridden short; short entered at the low (-313); 8/1-8/11 rise mostly missed; thrown off 8/25 at the low.
- 09: flat market: buys at the top, sells at the bottom.
- 10: right. Short through the December fall (+746), long January (+537).

## Defects
1. Entry needs a close over the old high and exit needs a close under the old low: in swings not much larger than 2 ATR it enters near the end and leaves near the other end (05, 09, H1 box).
2. The level moves up to a low that has not yet led to a new high (D5); a person might keep the older 押し安値 (H1 3/18, H4 8/25).
3. 'Equal within 0.5 ATR' blocks entry in a clear rise (June 2022).
4. A body close after a one-bar spike still ends the ride (intervention/BOJ days), far below the level.
5. 'without_top10' in rows.csv is 0 or meaningless where a cell has 10 rides or fewer. 16-20 rides per H4 year is too few to judge.
