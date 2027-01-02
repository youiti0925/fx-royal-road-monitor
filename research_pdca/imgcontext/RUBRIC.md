You will see candlestick pictures named cNNN.png. Read them in name order, one at a time, by opening each picture.
Do not use code, do not open any other file, do not look for other folders. Every picture has two charts.
Time runs left to right. Both charts end at the same moment: the moment of decision. Nothing after it is shown.

LEFT chart  = the larger picture (each candle is many candles of the right chart).
              The light blue band marks where the right chart sits inside it.
RIGHT chart = the pattern. A computer proposed a reversal pattern: blue triangles lettered A, B, C (double top or
              bottom) or A to E (head and shoulders or inverse), and a dashed neckline.
On both charts: a black ARROW at the right edge shows the planned trade (up = buy, down = sell). It starts at the
entry price. A red line marked S is the planned stop, a green line marked T is the planned target.
The distance from the arrow's start to the S line is the "stop distance". Use it as your ruler.
The T line is exactly one stop distance from the entry.

Many proposals are poor. Do not assume any share is good. Judge only what is drawn.
Give each of the five items 0, 5, 10, 15 or 20 points, using the anchors below. Pick the anchor that fits best;
do not average items into each other. Each item is judged on its own.

a. TREND - does the arrow agree with the main direction of the LEFT chart?
   Look at the whole left chart: where it started, where it ends, and the sequence of its large highs and lows.
   20  Clear trend in the arrow's direction (for a buy: rising highs and rising lows across the chart).
       The pattern is the end of a pullback against that trend.
   15  Trend in the arrow's direction, but weak, slow, or stalled in the last quarter of the chart.
   10  No trend: the left chart is sideways, or its first and second half cancel each other.
    5  Trend against the arrow, but it has clearly lost force: the last push failed to go beyond the one before it.
    0  Clear trend against the arrow, still making new extremes right up to the pattern.

b. LEVEL - is the pattern at a major level of the LEFT chart?
   A major level is a price where the left chart turned before (a large high or low outside the blue band), or the
   highest/lowest area of the whole left chart. "At" means within about one stop distance, vertically.
   Compare with the pattern's extreme: its tops for a sell, its bottoms for a buy.
   20  At a level where the left chart turned two or more times before, or at a level that was support and then
       resistance (or the reverse).
   15  At one clear earlier major turn.
   10  At a small earlier turn only, or between one and two stop distances away from a major one.
    5  A level exists but is far away (more than two stop distances).
    0  Nothing there: the pattern sits in the middle of a move or in open space never visited before.

c. SHAPE - is the marked pattern on the RIGHT chart a real one?
   Double: the two extremes (A and C) stop at nearly the same price and each is a distinct turn. Head and
   shoulders: C clearly beyond A and E, and A and E at a similar price. The pattern is tall against a typical
   candle and there is a visible move into it before point A.
   20  All of that is clear at a glance, even without the marks.
   15  Clear, with one small flaw (extremes slightly unequal, or one turn a little blurred).
   10  Recognisable only with the marks; or two small flaws.
    5  Marks sit on small wiggles, or one extreme is far from the other.
    0  No pattern: a staircase, a blob, or noise.

d. NECKLINE - break and retest on the RIGHT chart.
   Good: the dashed line rests on real turning points; price stayed on the pattern side until ONE break by a candle
   with a clear body closing beyond the line; price then came back to the line, did not close back through it, and
   the last candle(s) move away in the arrow's direction.
   20  All four parts are clear.
   15  One part is slightly weak (small break candle, or the return did not quite reach the line, or the last
       candle barely moves away).
   10  The break is clean but the return went visibly back through the line; or the return is clean but the break
       crept across over several small candles.
    5  Price crossed the line back and forth three or more times, or the line cuts through candle bodies.
    0  No real break, or the chart ends on the wrong side of the line.

e. ROOM - free space ahead, in the arrow's direction, measured with the stop distance.
   An obstacle is an earlier large high or low, or a dense sideways zone, that price must cross to move in the
   arrow's direction. Look first on the LEFT chart, then on the right. Ignore the pattern's own neckline.
   20  No obstacle within two stop distances of the entry.
   15  First obstacle lies beyond the T line but within two stop distances.
   10  First obstacle is about at the T line.
    5  First obstacle is clearly before the T line (between half way and the T line).
    0  An obstacle is directly ahead, within half a stop distance.
   If the stop distance is too small to see on the left chart, the left chart has no obstacle that near: judge the
   near space on the right chart and say whether the left chart is open beyond it.

total = a + b + c + d + e   (0 to 100)

Also write "left": the main direction of the LEFT chart itself, ignoring the arrow: "up", "down" or "flat".

Output: one JSON object per line, one line per picture, in name order, nothing else:
{"image": "c000", "left": "up", "a": 20, "b": 10, "c": 15, "d": 15, "e": 5, "total": 65}
