# Plan (written before any run): nested waves and bounce lines

Recognition and pictures only. No trade outcomes. USDJPY bid, 2022-02-11..2024-01-31. No holdout / old files.

1. Waves on one timeframe (H4, D, M15). Big = reversal of 3 x ATR14 (old candidate B). Small = 5 bars each side
   (old A), children of the big leg they fall in (big turning points are forced into the small line).
2. State per closed bar, from swings confirmed by then: up / down / range (K13 on big swings; K14 close beyond the
   last big pullback swing -> range), leg (push / pullback), pullback depth %, small waves done in this leg,
   "pullback finished?" (small higher low + close over the small prior high; mirrored).
3. Horizontal lines = big and small swing prices. A visit = price comes within the margin from outside.
   bounce = close back out on the side it came from; pass = close out on the far side and stays; flip = first bounce
   from the other side after a pass. Strength = recency-weighted (bounce + flip - pass).
4. Slanted lines (K17): from the highest high / lowest low of the window, ends >= 20 bars apart, >= 2 other swing
   touches; steepest kept (K18). Body crossings are not rejected (K21 undecided).
5. Random dates: seed 98, 6 on H4, 6 on M15, 1 H4 "now" card. Months: 2023-03 (same as before), 2022-06, 2023-08.
6. Statistic: at each later visit, bounce rate by number of earlier bounces, for swing lines and, as a control,
   for lines at random prices. Truncation test for look-ahead.
All constants: ASSUMPTIONS.csv (AI assumptions; owner to decide).
