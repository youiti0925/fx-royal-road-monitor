# Blind chart-reading test

Images: q001.png ... q060.png in this directory. Each is a candlestick chart of 120 bars, bar index 0 (left) to 119 (right).
Price axis on the right; major gridlines every 10 bars, minor ticks every 2 bars.

## Rules for the test-taker
- Open only this file and the q*.png images. Do NOT open key.json, generate.py, score.py, or any other file.
- Answer from the image alone. Do not run code on the images (no pixel analysis) or on any price data.
- Answer all 60 images independently. Do not assume any class is equally or evenly represented.

## Output
One JSON object per line, one line per image (JSON Lines), nothing else:

{"image": "q001", "pattern": "double_top", "prior_trend": "up", "points": [{"bar": 50, "price": 1.0850}, {"bar": 66, "price": 1.0800}, {"bar": 82, "price": 1.0848}], "neckline": 1.0800, "highest_high_bar": 50, "highest_high_price": 1.0850, "lowest_low_bar": 3, "lowest_low_price": 1.0700, "last_close_above_first": true, "swing_count": 9, "confidence": 0.7}

(The numbers above are an illustration of the format only.)

| field | meaning |
|---|---|
| pattern | exactly one of: double_top, double_bottom, head_and_shoulders, inverse_head_and_shoulders, triangle, trend_up, trend_down, none |
| prior_trend | up / down / flat: direction of the market before the pattern began (for trend or none: direction of the earlier part of the chart) |
| points | the 3-5 key turning points that define what you see (bar index and price of the high or low), in time order. Double top/bottom: the two extremes and the middle one. Head and shoulders: both shoulders, head, both neck points. Triangle or trend: the latest 5 swing points that define it. |
| neckline | the neckline or key level price (double/H&S: neckline; triangle: the line being broken, at the break; trend: the last swing level broken) |
| highest_high_bar, highest_high_price | bar with the highest high of the whole chart |
| lowest_low_bar, lowest_low_price | bar with the lowest low of the whole chart |
| last_close_above_first | true if the last candle closes above the first candle's close |
| swing_count | number of completed (confirmed) swing turning points in the chart, counting a turn only if price then reversed by at least 2 times the typical recent bar range (14-bar ATR); the still-unconfirmed last extreme is not counted |
| confidence | 0 to 1, confidence in "pattern" |

## Scoring
python score.py answers.jsonl
