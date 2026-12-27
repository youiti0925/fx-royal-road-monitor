# Contraction, multi-day holding, time of day: against random entries (experiment, not the royal-road result)

USDJPY, entries 2022-02-11..2023-01-31 (y1) and 2023-02-01..2024-01-31 (y2). Rules and AI assumptions in `PLAN.md`.
`study_gate.py` not passed. All rows: `tables/edge2_rows.csv`.

## Is there anything here that makes money after costs?
**No, nothing I would trade.** Only one timing row both beats random and is positive in both years: zone touch in Tokyo
(small swing waves), +0.29 pips a trade, +196 pips in y1 and +28 in y2. 0.1 pip of slippage removes most of y1's margin and all
of y2's. Multi-day holding mostly made money (tens to over a hundred pips a trade) but random entries on the same side made about
as much, and USDJPY rose 116 -> 147 in the window: that is the trend, not the entry. Confidence: fairly high that
contraction orders and session timing give nothing worth trading; low for multi-day holding (26-114 overlapping trades,
two years, one pair), so "not shown", not "shown to be absent".

## Numbers
- Tests: 385 eligible (A 192, B 112, C 81), about 4 expected by chance at p<=0.01 (both directions). Passed: 31 better,
  21 worse. 19 of the 31 are only "the order fills more often" (tight orders), not money. Without fill rate: 360 tests,
  12 better, 21 worse, about 4 by chance. Tests overlap heavily.
- **A. After a contraction the next range is smaller than usual, not larger** (15m and 1h: 11 of 12 lists, p_week<=0.01; 4h: no
  difference). Example 1h N=16, 10%: contraction 53 pips, next 16 bars 101, random time 117. The range does widen against the
  contraction itself, but less than at a random time.
- A, two-sided orders: The 54 contraction trade rows (18 lists x 3 targets) mostly lose; 15m is about -1 to -6 pips a
  trade. Triangle orders: M5/M1 "lines" beat random a little but still lose (-0.3 to -0.5 pips). "Outer" triangles = random.
- B: no row differs from random same-side, same-daily-direction entries. The direction filter itself shows only in the
  +-2 ATR test (H4 zone rows and Mondays, against a random side) and is mostly "long in a rising market":
  big-wave main line held 20 days: long +167 pips, short -86.
- **Swap is not included** (multi-day rows).
- C: 3 rows differ from the same session's random entries; see the table.

## Ranked (money rows first, then rows that differ from random)
value vs random: win rate, net R or ATR as named. (y1/y2 difference). pips = mean per trade after real spread.

| row | trades (y1/y2) | value vs random | p_week | pips/trade (y1/y2) | pips a year (y1/y2) | random pips/trade | verdict |
|---|---:|---|---:|---|---|---:|---|
| A contraction 4h N=32 20%, 2x (win col = net R) | 35 (12/23) | 0.471 vs 0.112 (+0.51/+0.28) | 0.044 | +126.57 (+186.31/+95.40) | +2236/+2194 | +48.81 | not proven |
| A same, 1x (net R) | 35 (12/23) | 0.324 vs 0.138 (+0.11/+0.23) | 0.170 | +75.51 (+65.17/+80.91) | +782/+1861 | +51.33 | not proven |
| B H4 zone touch (turn), +-2 daily ATR | 58 (24/34) | 0.759 vs 0.685 (-0.00/+0.13) | 0.245 | +129.06 (+79.03/+164.38) | +1897/+5589 | +93.25 | = random same side |
| B new daily push low/high, +-2 ATR | 26 (14/12) | 0.731 vs 0.629 (+0.07/+0.14) | 0.165 | +135.66 (+153.34/+115.03) | +2147/+1380 | +69.19 | not proven |
| B same, hold 5 days (ATR) | 26 (14/12) | 0.527 vs 0.109 (+0.34/+0.52) | 0.041 | +65.74 (+80.34/+48.70) | +1125/+584 | +12.35 | not proven |
| B big-wave main line, hold 5 days (ATR) | 114 (51/63) | 0.411 vs 0.172 (+0.24/+0.25) | 0.212 | +47.66 (+92.21/+11.60) | +4703/+730 | +13.41 | not proven |
| B same, hold 20 days (ATR) | 114 (51/63) | 0.729 vs 1.049 (-0.18/-0.31) | 0.548 | +65.05 (+237.38/-74.45) | +12106/-4690 | +93.84 | year 2 loses |
| B reference: every Monday, 20 days | 96 (50/46) | 0.919 vs 0.919 (+0.04/+0.01) | 0.951 | +87.55 (+171.31/-3.50) | +8566/-161 | +91.28 | = random same side |
| C zone touch (swing), Tokyo, +-2 ATR | 774 (358/416) | 0.531 vs 0.467 (+0.07/+0.06) | 0.000 | +0.29 (+0.55/+0.07) | +196/+28 | -0.30 | differs, ~0 money |
| C same, +-3 ATR | 774 (358/416) | 0.539 vs 0.489 (+0.07/+0.03) | 0.008 | +0.64 (+1.84/-0.40) | +659/-166 | -0.14 | year 2 loses |
| C zone touch (turn), NY, +-1 ATR | 571 (254/317) | 0.489 vs 0.423 (+0.06/+0.07) | 0.002 | -0.05 (-0.16/+0.05) | -41/+15 | -0.43 | differs, loses |
| A triangle lines 5m+1m, 2x (net R) | 7827 (3938/3889) | -0.080 vs -0.143 (+0.06/+0.06) | 0.008 | -0.27 (+0.05/-0.59) | +214/-2312 | -0.52 | differs, loses |
| A triangle lines 5m+1m, sym | 7827 (3938/3889) | 0.451 vs 0.429 (+0.03/+0.01) | 0.000 | -0.47 (-0.28/-0.66) | -1089/-2568 | -0.65 | differs, loses |
| A contraction 15m N=32 10%, 1x (net R) | 434 (219/215) | -0.142 vs 0.004 (-0.20/-0.09) | 0.001 | -6.44 (-7.84/-5.01) | -1718/-1076 | +0.90 | worse than random |

The largest row (4h contraction, N=32) is 35 trades, one of 54 contraction trade rows, p 0.04: what chance gives.

## Limits
- One pair, two years, both used before for experiments. Nothing is confirmed on unseen data.
- Random times are not matched on volatility. For contractions the random window is wider, so compare win / R, not pips.
- 10 and 20 day holdings overlap more than a week: p_week is too small there.
- Triangles depend on the entry frame only, so rows are per frame (PLAN.md, "Changed after the first run"). The 15m ones
  rebuilt on data cut at 2024-01-31 match `deck_wave/tables/both_scenes_big.csv` (403 of 403, triggers within rounding).
- Zone visits and main-line lists come from saved `deck_wave` output (built on data to 2025-05 with past-only code).
- Stop-order fills have no slippage; both orders hit in one minute is counted as a loss.
- Read: CLAUDE.md, LESSONS.md, owner_decisions M212-M244 (parts), edge_vs_random, deck_wave code. Not read: CORE.csv, slides.
  No charts were looked at.

## Run
`python code/run.py <deck_wave intermediate dir> <scratch dir>` then `python code/readme.py`.
