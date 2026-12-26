You will see 220 candlestick charts, p1_000.png to p1_099.png and p2_000.png to p2_119.png. Read them in name
order. Time runs left to right; the chart ends at the moment
of decision. A computer has proposed a reversal pattern on each chart: blue triangles lettered A, B, C (double
top or bottom: two extremes with one turn between) or A to E (head and shoulders or inverse: A and E shoulders,
C head, B and D neck points), and a dashed neckline. Many proposals are false. Do not assume any share is real.
Judge only what is drawn. Do not use code or any other file.

Give each item 0, 5, 10, 15 or 20 points (0 = absent or contradicted, 10 = partly, 20 = clear):

1. trend   Prior trend. Before point A there is a clear, sustained move into the pattern (up into a top, down
           into a bottom), longer than the pattern is tall. 0 if price arrived sideways or from the wrong side.
2. equal   Matching extremes. Double: the two extremes (A, C) stop at nearly the same level, each a distinct
           turn, not one wide blob or a staircase. Head and shoulders: C clearly beyond A and E, and A and E at a
           similar level. 0 if one extreme is far from the other or the turns are just noise.
3. neck    Clean neckline. The dashed line sits on real turning points, price stayed on the pattern side of it
           until one decisive break, and the line is near horizontal. 0 if price crossed it back and forth or the
           line cuts through candles.
4. major   Location. The pattern's extreme is the highest high (top) or lowest low (bottom) of the whole chart,
           at the end of the move. 0 if a more extreme point is visible earlier or it sits mid-range.
5. size    Size. The pattern is large against the chart: its height is many times a typical candle and it spans
           a clear share of the width, with visible swings between the marked points. 0 if it is a small wiggle
           that would not be noticed without the marks.

score = sum of the five items (0 to 100).

Output: one JSON object per line, one line per image, in name order, nothing else:
{"image": "p1_000", "trend": 20, "equal": 10, "neck": 15, "major": 20, "size": 10, "score": 75}
