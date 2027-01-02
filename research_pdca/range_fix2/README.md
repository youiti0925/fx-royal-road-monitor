# range_fix2: recogniser E (range by crossing / balance / no drift / repeated edges). Recognition and pictures only; no trade outcomes; study_gate not passed
USDJPY bid 2022-02-11..2024-01-31; holdout/old files not opened. range_fix / scene4 untouched (imported read-only). No separate checker.
Sees: closes, highs, lows, ATR14, small turns. Does not see: slope inside the block, order of the swings, lines, news.
Run (code/): ref.py, run.py, pics.py, verdicts.py. Pictures: docs/research/round109/ (e_h4_01..06, e_d_01, c_h4_1..2).

## Reference: the designer's eye on 12 boxes (not the owner's) — tables/reference12.csv, separation.csv
- No single measure separates the 5 range from the 4 not boxes. Middle crossings do not separate at all.
- Combined (ASSUMPTIONS.csv), on the whole block in hindsight: 5/5 range pass, 4/4 not fail. IN-SAMPLE (thresholds chosen on these 12).
- Unclear: ref4 passes, ref6 fails (leg), ref11 fails (time balance).

## Start of a block
At each bar: earliest small turn (5 bars each side) since the last box ended (max 150 bars back) whose stretch to now passes every
test. No single "decisive leg" is detected; a leg coming in is excluded only if it makes a test fail (it sometimes does not: box 10, 24).

## Result: E run bar by bar does NOT keep the separation — tables/counts.csv, boxes.csv, reference_match.csv
- H4: E 36 boxes, 71% of bars inside (28% after "known"), median 49.5 bars. E-early 41, 65% (26%), 36 bars.
- Daily: E 6 boxes, 56% (10%), median 46.5. E-early 7, 54% (10%), 42.
- Late (share of box life already over when known, median): H4 E 69%, E-early 65%; D 81% / 89%. Shorter minimum barely helps.
- Reference (IoU >= 0.5): range 2,5,8,9,12 all reproduced. NOT: 7 also reproduced (wrong); 3 and 10 are inside larger
  boxes (shaded, not the same box); 1 (daily) not shaded. Unclear: 4, 11 reproduced; 6 only by E-early.
- Designer-AI's eye on every E box (tables/verdicts.csv): H4 range 10 / unclear 11 / not 15 (of 36); D range 1 / unclear 2 / not 3.
- Of the 18 "not": 12 fail the tests when the whole box is measured afterwards (passed only early, never re-checked);
  6 pass even then (V and hill shapes have no first-half/second-half drift; leg limit 0.50 is loose).

## Stretches named as missed (H4) — tables/missed_stretches.csv (covered = drawn; known = after the system knew)
- 04-29..05-11: no. As one block 76% of closes in the upper half. Box 4 covers 56% (I call it not); known 0%.
- 07-15..07-21: stretch passes; drawn inside box 8 (not: one hill) but known 0% of it -> not caught in time.
- 2023-04-17..04-27: yes, box 22 (range), known from 04-24 (42% of the stretch).
- 10-16..10-26: no. Edge and leg fail (one wick sets the floor). Box 30 (not) covers 58%, known 0%.
- 2022-05-10..05-31 (127-131): no as one block (drift -0.40). Box 5 (unclear) 53%, known 16%.
- 2022-12-20..2023-01-17 (130-134): stretch passes (but 15 ATR tall); E splits it into 14/15/16 (all unclear), 90%, known 24%.
  (The dates of the last two stretches are my reading of the task's "127–131" and "130–134".)

## Not done / open
Thresholds were not retuned after seeing the pictures. Not tried: re-checking the tests while a box is open, comparing thirds
instead of halves, tighter leg limit. Those would be fitted on the same two years. Owner has seen none of this.
