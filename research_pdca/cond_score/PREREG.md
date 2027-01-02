# cond_score (EXPERIMENT / 実験): do candidates with more ○ do better?
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. Written before any condition was joined to any result (owner M372). Nothing below is searched or changed after the join.

Candidates: the 269 of eye_test2 (R3x E2 signals in the wave direction, all depths, each taken alone).

## Common
- Decision time T = close of the signal M5 bar. Only bars with end <= T. Bid bars built from M1. P = close of the last M5 bar.
- Sells are computed on the mirrored series (price -> -price), so every text below is written for a buy.
- D / H4 bars roll at New York 17:00. ATR = Wilder 14 on that timeframe, last closed bar.
- Swing high (low): bar whose high (low) is above (below) the 2 bars before and not below (above) the 2 bars after; known only when the 2 later bars closed. (K16: size not given -> AI assumption.)
- Not enough history or no object found: ×, except where said.

## Conditions (○=1, ×=0)
1 daily direction: last D close > 20-day average of D closes AND last two D swing highs rising AND last two D swing lows rising. (K07 K08 K13)
2 daily depth: H = highest high of the last 40 closed D bars, L = lowest low of those bars up to H's bar. depth = (H-P)/(H-L). ○ if 38.2% <= depth <= 78.6%. 2b (not in the score): 50% <= depth <= 61.8%. (K31 K32)
3 not in the middle of an H4 range: R = high-low of the last 60 closed H4 bars (10 trading days). "range" if R < 3 x D ATR. × if range AND P in the middle third. (K11 K25)
4 flip: a D or H4 swing high, dated before the D bar of H (condition 2) and within the last 60 D bars, later closed above by a bar of its own timeframe, lies within 0.5 x H4 ATR of either bottom of the pattern. (K36 K37)
5 H4 trendline break: s2 = the most recent H4 swing high that has an earlier swing high s1 at least 20 bars before it and higher (s1 = the nearest such). Line through s1, s2. ○ if the first H4 close above the line after s2 is within the last 12 closed H4 bars. (K17 K22)
6 pattern size: neckline - lower bottom >= 1.0 x H1 ATR AND the two bottoms >= 12 M5 bars apart. (K34)
7 neckline break (body >= 0.3 ATR, next bar continuing): true for every E2 signal by construction; reported, not scored. (K28)
8 reward/risk: stop = the signal's stop (lower bottom - 0.5 x M5 ATR). target = the lowest D or H4 swing high (within the last 60 D bars) above P. ○ if (target-P) >= 2 x (P-stop). No swing high above: ×. (K53 K56 K57)
9 no wall: no D swing high (last 60 D bars) in (P, P + 1 x D ATR]. (K10 says ATR x3; 1 x D ATR was fixed by the task.)
10 no spike (STAND-IN for the news window K03; no 2022-23 calendar in the repo): × if any of the last 6 closed M5 bars (breakout bar included) has range >= 4 x the median range of the 288 M5 bars before those 6.
11 H1 close > its 20 AND 75 bar simple averages. (K44 K46)
12 H1 MACD(12,26,9) histogram > 0. (K44 K46)
13 H1 RSI(14, Wilder) <= 70 (sell side: >= 30 by mirroring). (K45 K46)

Score = number of ○ among 1,2,3,4,5,6,8,9,10,11,12,13 (12 conditions).

## Outcomes
- A (mechanical): the RC+N result of eye_test2.
- B (method's stop / target): entry = next M1 open (ask for buy), stop and target of condition 8, first touch on M1 to the end of the 10th New York trading date after the entry date (or end of that data year); both in one bar = stop; gap through stop = the open; timeout = close; minus 0.5 pips (repo convention, spread floored as in the worlds). No target: stop or timeout only.
- yen = pips x 100 (10,000 units).

## Tests
- Score bands, fixed now: 0-4, 5-6, 7-8, 9+. Top = 9+, bottom = 0-4.
- Per band and per condition (○ vs ×): trades, wins (pips>0), losses, win rate, net, yen, average win, average loss, year 1 / year 2. Trades per week = trades / (weekdays/5). Owner target: big wave about once a week (M200, M202).
- p: mean pips(top) - mean pips(bottom), score labels shuffled within year, 10,000 draws, one-sided. Spearman(score, pips) over 269, p by the same shuffle. A and B.
- Sanity: 2022-07-06 09:15 and 2022-10-13 21:40 (JST) against the hand sheets; 2022-05-31 09:00 is expected not to be a candidate. Printed as it comes.
- Cut-off check: 20 random candidates (seed 20261229) recomputed from data with every row from T on removed.
- Sample charts: 2 from 9+ and 2 from 0-4, seed 20261229, not chosen by result.
