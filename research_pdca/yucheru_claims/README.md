# ユーちぇる claims on USDJPY (experiment; another trader's method, not the owner's royal road)

2022-02-11..2024-01-31; y1 to 2023-01-31. Definitions: `PLAN.md` (written first). Bid/ask + 0.5 pip, no swap.
No video of his was watched. `study_gate.py` not passed, picture not approved. Owner's yardstick: 1,100 pips a month.

**29 cells, 6 flagged (beyond random mean in both years), about 7 expected with no edge. Strict (p<=.05 both years): 0.**

| item | y1 / y2 (random mean; p) | reading |
|---|---|---|
| C1 follow news 1d | +393 (33; .17) / +1175 (-71; .001) | flag |
| C1 follow 3d | +445 (85; .26) / +650 (-85; .07) | flag |
| C1 follow 5d | +1261 (254; .09) / +555 (-135; .12) | flag |
| C1 fade after full retrace 1d/3d/5d | -339,-2429,-1886 / +1027,+181,-443 | no |
| C2 news bias held | +1043 (179; .07) / +597 (-54; .04); 69 a month, DD 809 | flag; price rule +3626/+1496 (217 a month, DD 858), always long 131 a month |
| C3 50% of large candle, bounce 20 / 40 | 66%/45%, 69%/55% (random 44-47%) | 40 flagged, y2 p .30 |
| C4 weekly pivot bounce 20 / 40 | 41-48% (random 43-50%); -372..-694 pips | no |
| C5 stocks down -> short USDJPY next day | S&P -1%: -218 / +285; Nikkei -1%: -838 / -203 | no; yen up only 26-50% of days at -1% |
| C6 real yield 20-day | +1016 / -56; 41 a month, DD 2766 | no |
| C7 month end / start, London fix | signs flip between years | no |
| C8 US holiday range | 119 vs 142 (.15) / 70 vs 120 (.002) pips | flag (smaller range); no-follow-through not seen |
| C9 assembled, target 100 | +1291 / -66; 52 a month, DD 641, 0.59 trades a week | y2 below random |
| C9 target 200 | +1910 / -184; 73 a month, DD 644, 0.43 a week | y2 below random |

## Weak points
- C1 follow: 1d total +1568 over 2 years, 66 a month, closed-trade DD 283, win 45% (3d 33%, 5d 27%). Without the best trade
  y1 is -49 (1d) and -74 (3d). The 3 cells share the same 60 entries. CPI/jobs/FOMC split: `tables/results.csv` (not flagged).
- C2: without its best trade each year is negative (-136 / -63). Calendar quarters positive 5 of 7 full quarters.
- Added after the plan: a level with no random twin is dropped (C4); DD and without-best for C1 are computed on closed trades.
- "Surprise" is replaced by the sign of the first 30 minutes; no forecast data.
- C3 y2 has only 20 touches.
- FXCM data has no prices 2023-07-01..07-08; the 2023-07-07 jobs report is missing.
- C4 reactions with no random twin (far levels) were dropped (4 cases over the 4 cells/years).
- One pair, years already used by earlier work, no independent check.

## Not tested
Data surprise vs forecast (no forecast feed); DXY and DXY pivot+trendline break (no data, no trendline rule); long-period
Fibonacci (no swing rule given); patterns (no definition); Fed Watch, IMM, options, intervention (not fetched); UK holidays
(not asked); "uncertainty -> stay out" (not codeable); adding/partial exits (no sizes given).

Tables: `tables/results.csv`, `flags.csv`, `detail.csv` (trades, quarters), `events.csv`, `run.log`.
Run: `code/claims.py`, `code/picture.py`. Picture: `docs/research/round90/news_follow.png`.
