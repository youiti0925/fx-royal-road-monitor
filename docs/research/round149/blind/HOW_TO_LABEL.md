# How to label (実験 / experiment) — 観測専用 / READY通知不可 / 売買未使用

Pictures: cand_001.png … cand_269.png. Each one is a single candidate entry, seen at the moment of the decision ("今" = now, red line). Nothing after that moment is drawn.

## The three panels
1. Top: 4-hour candles, about 8 weeks (a few pictures have less). Days back from now.
2. Middle: 1-hour candles, 2 weeks. Days back from now.
3. Bottom: 5-minute candles, the last 10 hours. The two points of the shape are circled (1, 2), the neckline is drawn (首の線), and the arrow gives the candidate side: 買い = buy, 売り = sell.

Prices are anonymised: the current price is always 100.00, and there are no dates. Some pictures are mirrored (flipped upside down); this changes nothing in how you read them. Grid lines: 0.5 apart on the 4-hour and 1-hour panels, 0.1 apart on the 5-minute panel. The last 4-hour or 1-hour candle may be unfinished. White = up candle, dark = down candle.

## What to do
The side is given. Your job is only to say **take** or **pass**, applying the method step by step.
- **pass** is the normal answer when the method's steps do not line up.
- For **take**, also give a stop and a target as picture prices read off the grid. Buy: stop < 100 < target. Sell: target < 100 < stop.

## Answer file (CSV)
    id,decision,stop,target,grounds,reason
    cand_001,pass,,,1,short reason
    cand_002,take,99.62,101.40,3,short reason   (made-up example)
- id: file name without .png
- decision: take or pass
- stop, target: only for take
- grounds: whole number 0-3 = how many of these line up: (1) the zone, (2) the quality of the pattern, (3) a flipped level (old resistance now support, or the reverse)
- reason: one short line (put it in quotes if it has a comma)

## Rules
- One row for every picture, in file-name order. Judge each picture by itself: do not compare pictures, do not go back and change earlier answers.
- Do not open any file outside this folder.
