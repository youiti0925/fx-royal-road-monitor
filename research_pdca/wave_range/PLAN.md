# Plan (written before any run): show wave shape and range recognition

Observation only. No trade outcomes. USDJPY bid, 2022-02-11..2024-01-31. No holdout / old files.
1. Swings on D, H4, H1, three candidates (A = 5 bars each side, B = reversal of 3 x ATR14, C = 10 bars each side and
   5 x ATR14). Highs and lows alternate (of two in a row the more extreme stays).
2. State per closed bar, from swings confirmed by then (K13): up = latest high > previous and latest low > previous;
   down = both lower; otherwise range. K14: a close beyond the last pullback low / rally high ends the trend at once
   (-> range) until a new swing. Before 2 highs + 2 lows: unknown.
   Side count only (tables): the other reading of K13 vs K14 = keep the trend until that close.
3. Range box: outer edges of the last two swing highs / lows, from the bar it was known to the first close outside
   (or the swings turning to a trend).
4. Wave: up = last low before the latest high -> that high (down mirrored).
5. Compare with the 134 current entries (time, side, H1/H4 only; no result columns are read).
6. Pictures: daily 2 years and H4 2022-06 / 2023-03 / 2023-08 (months fixed before looking), per candidate, plus
   an A/B/C sheet. Truncation test for look-ahead.
All constants: ASSUMPTIONS.csv (owner to decide).
