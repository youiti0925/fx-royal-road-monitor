# scene3: wave fix V2 and full-reading cards (observation only; no outcomes; study_gate not passed)

Code: `code/scene.py` (V1|V2|share|test), `code/waves_pics.py`, `code/cards.py`. Run order: scene.py V1, V2, then cards.py
(`SCENE_TMP` = scratch folder). Pictures: `docs/research/round99/`. Truncation test (H4>M15, H1>M5, 2 cuts): 0 differences.

## Waves V1 / V2 (share of bars up / down / range, %)
D 55/7/22 -> 60/5/19; H4 39/21/37 -> 47/23/28; H1 36/19/45 -> 44/24/32; M15 33/22/44 -> 39/24/37 (rest unknown).
K13 alone is already inside V1; it keeps 2023-03-01..08 as "up". V2 adds the 80% box (AI assumption).
- 2023-03 H4: better - 3/1-3/7 is one box. But it leaves the box upward on 3/7 and a second box follows (3/7-3/10); by eye it is one block.
- 2023-08 H4: the short "down" 8/24-25 mostly becomes a box. 2022-06 and early August: V2 says "up" where V1 said "range".
- Daily: WRONG - one box covers the rise and the fall from mid-2022 to January 2023.
- V2 has less range than V1, because after a box the exit side is held (S06).

## Scene counts, V2 "enter here" per week (year 1 / year 2). Owner target: big about 1 a week, small several a day
- D waves 0.26 / 0.59; H4 1.97 / 2.88; big merged 2.17 / 3.41.
- H1 9.2 / 10.1; M15 30.5 / 30.5; small merged 36 / 37 (about 7 a day).
- V1: D 0.34 / 0.50; H4 1.81 / 2.72; big 2.11 / 3.20; H1 8.2 / 8.5; M15 29 / 28; small 35 / 34.
- No filter is applied (candle sign, grounds, reward 2x, daily wall). The counts are upper numbers, not a system.
- Most of these entries NEVER REACHED THE LINE, only the edge of the 0.5 ATR zone: V2 D 42 of 44, H4 207 of 250,
  H1 784 of 993, M15 2147 of 3140. Full table: `tables/scene_counts_V*.csv`.
- "passed" is rare compared with "bounced" because of the same loose rule. Do not read it as line quality.

## Cards (seed 99, from V2 "enter here" points only; passed scenes are not in the draw). Visible only
- 00 (last bar, H4): no entry; daily up, H4 down. Reading is consistent with the chart.
- 01: sell; price stops 22 pips under the line while still rising. Weak.
- 02: D line; 73 pips short of the line. Wrong as "returned to the line". Box covers a whole rise and fall. Reward 1.3x.
- 03: D line, head-and-shoulders drawn; 71 pips short of the line. The slanted line is far off.
- 04: buy, engulfing candle; 12 pips short; 50-61.8% and a flipped line are there.
- 05: sell against daily and H4 "up" at a rising line from below, after a weekend gap; 14 pips short; 2 grounds.
- 06: buy, role flip; target only 8 pips and already passed inside the 3 bars shown (reward 0.5x); spikes near 21:00.
- 07: buy above a line that stopped price several times; 8 pips short; V1 does not give it.
- 08: buy on an almost bodiless candle right after a big down candle; a long wick reaches near the line. Weak.
- 09: sell at the line; the 3 bars shown go back up through it (close to the stop). Daily is up.
- 10: sell from a broken line while D, H4, H1 all say up; 1 ground only.

## Found while building
The copied line-history counter lost slow crossings (no × / ◇). Fixed here (S02). The owner saw line pictures (round98)
made with the old counter: some lines there may have more passes than drawn. Cards were redrawn after this fix (same seed).

## Sees / does not see
Sees (drawn): big and small waves, box, direction D/H4/wave frame, horizontal and slanted lines with history, double
top/bottom, head-and-shoulders, flag, flat-top/bottom triangle (lower frame, only near an entry), Fibonacci, round
numbers, candle names, SMA 20/75, cycle (meaning unconfirmed), count of grounds, stop and target.
Does not see: news and officials' words, wedge, symmetrical triangle, channel, RSI/MACD/Bollinger, pattern on the wave
frame, orders, inside bar, spread. None of the extra items changes which entries exist: only wave -> line -> reaction does.

## AI assumptions
All in `ASSUMPTIONS.csv`; none is approved. The one that visibly breaks the reading is S08 (touch width).

## Read / not read
Read: CLAUDE.md, LESSONS (incl. 8), wave_line2 (all), round98 two pictures, CORE K13-K57 (parts), owner_decisions
M162, M164, M208-M217, M257-M313, deck_wave scan/filters/data. Not read: owner slides and images, full
owner_messages.txt. Data: USDJPY to 2024-01-31; holdout / old files not opened.
