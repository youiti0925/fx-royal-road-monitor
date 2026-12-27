# dir_label: direction label with the body-close break (K13 + K14). 実験 (study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Rules: PREREG.md (written before results, not changed).
Run in code/: python -B part1.py ; part2.py (needs run_cut2 world caches in the scratchpad) ; pics.py.
**Sees:** swing highs/lows (3 sizes), body-close break on H4 / H1. **Does not see:** daily frame, Fibonacci, lines/shapes (Part 1 and pictures), time of day, news.

## Result (tables/part1.txt, shares.csv, forward.csv, part2.txt, part2.csv)
- "Up precedes rises and down precedes falls more than chance": no for all 18 labels (0/18; single-year passes 3/36, about 1.8 by luck; up-down spread > 0 in 21/36 cells).
- H4 2ATR L1: up 37.7% / down 20.5% / BRK-up 11.2% / BRK-down 7.3% / none 23.4%, 5.5 changes a month.
- Small E1 with L1: year1 16t 4W +28, year2 34t 8W -241. Against: year1 15t 3W -147, year2 28t 9W +300. With does not beat against in both years (E2a, E2: with loses in both years).
- triple_dir with_4: L1 flips at the 14:00 JST H4 close; the sale was 13:35, so the label at entry is still "down".
- Cut-off check: 20 times x 18 labels, 0 mismatches. Wick-only test passes.

## Pictures (docs/research/round138/): dir_atr_1..6 (A), dir_c55_1..6 (B), dir_compare_20230720. Owner has not judged.
AI's eye: agrees A-1, A-5, B-1. Disagrees in the others:
- A-2/B-2 red through the 8/2-8/3 rise (130.4 -> 133.9); A-2 stays green through the 8/11 drop (135 -> 132).
- A-3 red during the 12/5 rise; B-3 says almost nothing (turning down / none) over 4-yen swings.
- A-4/B-4 green through the 4/4-4/6 fall (133 -> 130.6). Compare picture: green through 7/25-7/27 fall.
- A-6 red through the 12/8-12/12 rally (141.6 -> 146.6). B-6 "turning down" through that rally, white in the 12/14 crash.
- B-5 red then "turning up" through the clearest rise (8/7-8/16); "up" only near the top.

## Defects
1. The break is known only at the frame's close (up to 4 h late).
2. From "none" no break can fire (B-3 2022-12-14 stays white during the first 2-yen drop).
3. Level = latest swing, not necessarily the materials' pullback low (A3).
4. A counter-move that does not exceed the last swing keeps the old colour, however large.
5. L1 keeps K13 range by letting mixed swings end a trend; literal K14 (L1k) does not. Owner question.
6. Shown swing marks are later knowledge (the colours are not).
