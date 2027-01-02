# How to label (実験 / experiment)

Open only the files in this folder. Do not open any file outside it.

## What a picture shows
- One currency chart at one moment. The red line 「今」 is now; nothing after it is drawn.
- Upper panel: 4-hour candles, about 8 weeks (the newest one may still be forming). Lower panel: 1-hour candles, about 2 weeks.
- White candle = close at or above open; dark = close below open.
- X axis: trading days back from now. There are no dates.
- Y axis: price in chart units. The latest close is 100.00. Thin grid lines every 0.5.
- Pictures are anonymised and some are mirrored (upside down in price). Read only what is drawn; do not try to
  work out the market or the period.

## Your answer
One CSV file, one row per picture, header exactly:

    id,decision,stop,target,reason

- id: the file name without .png (blind_001).
- decision: buy, sell or wait. "wait" is a full answer when nothing is clear; leave stop and target empty.
- stop: the level where your reading is proven wrong. Buy: below 100.00. Sell: above 100.00.
- target: the next place you would expect price to reach. Buy: above 100.00. Sell: below 100.00.
- Read levels off the grid to 0.05 units.
- reason: short free text, in double quotes if it has a comma.

Entry is taken at the market right after 「今」. A trade is closed at the stop, at the target, or after 10 trading days.
Look at every picture itself; do not decide by a program or a rule computed from pixels.
