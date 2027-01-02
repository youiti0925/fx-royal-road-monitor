# sma_where: 「実験」, DESCRIPTION ONLY. Did the entry come after the move had ended?

study_gate.py not passed, not called. USDJPY 2022-02-11..2024-01-31 (used many times). No threshold, filter or rule chosen. Definitions: PREREG.md, ASSUMPTIONS.csv (all AI assumptions, owner to decide). Trades unchanged; sma_1h totals reproduced exactly. No separate checker.

Sees: H1 high/low/close up to the signal bar, SMA75, ATR14, 5-bar fractal swings. Does not see: horizontal lines, wave order, higher timeframes, news.

## Verdict (rule fixed in PREREG)
The impression is NOT supported by any of a-e in both years and both readings. b (depth) comes closest: 3 of 4 cells.

"ended side" vs "other side": trades, win rate, mean pips. Order: old Y1 | old Y2 | G1a Y1 | G1a Y2.
- a, long since the extreme vs short: 53t 52.8% +6.0 / 41t 56.1% +5.4 | 39t 48.7% -4.8 / 67t 53.7% -7.8 | 15t 53.3% -2.1 / 11t 36.4% -20.9 | 9t 33.3% -25.9 / 13t 61.5% -1.8
- b, deep vs shallow: 58t 36.2% -15.6 / 37t 78.4% +33.9 | 42t 47.6% -6.1 / 63t 55.6% -11.1 | 16t 37.5% -27.5 / 6t 66.7% +3.9 | 8t 50.0% -10.0 / 18t 72.2% +18.2
- c, LH+LL vs HH+HL: 26t 53.8% +9.9 / 61t 50.8% -2.2 | 23t 65.2% +14.8 / 93t 49.5% -12.6 (both years reversed) | G1a has NO LH+LL trade in either year
- d, close beyond SMA75 yes vs no: 28t 39.3% -12.2 / 114t 58.8% +6.4 | 32t 62.5% +10.0 / 126t 47.6% -14.0 (reversed) | G1a: 1t yes / 0t yes (cannot be tested)
- e, old slope vs young: 51t 58.8% +3.1 / 39t 56.4% +10.1 | 48t 45.8% -23.1 / 61t 55.7% +2.1 | 18t 55.6% +5.3 / 12t 50.0% -7.2 | 6t 16.7% -81.3 / 13t 69.2% +24.8

## Per bucket, both years (old: 300t, G1a: 71t). Per year: tables/buckets.csv
Format: trades, wins-losses, win rate, pips. Yen at 10,000 units = pips x 100 (exact values in buckets.csv).
- a old (cuts 8, 23 bars): low 108, 59-49, 54.6%, -305 | mid 100, 52-48, 52.0%, -885 | high 92, 47-45, 51.1%, +131
- a G1a (cuts 2, 11.67): low 24, 12-12, 50.0%, -253 | mid 23, 15-8, 65.2%, +336 | high 24, 11-13, 45.8%, -265
- b old (cuts 1.09, 2.04 ATR): low 100, 64-36, 64.0%, +557 | mid 100, 53-47, 53.0%, -452 | high 100, 41-59, 41.0%, -1,164
- b G1a (cuts 0.79, 1.46): low 24, 17-7, 70.8%, +352 | mid 23, 11-12, 47.8%, -12 | high 24, 10-14, 41.7%, -521
- c old: HH+HL 154, 77-77, 50.0%, -1,307 | mixed 97, 52-45, 53.6%, -350 | LH+LL 49, 29-20, 59.2%, +598
- c G1a: HH+HL 51, 28-23, 54.9%, -76 | mixed 20, 10-10, 50.0%, -106 | LH+LL 0
- d old: no 240, 127-113, 52.9%, -1,037 | yes 60, 31-29, 51.7%, -23
- d G1a: no 70, 38-32, 54.3%, -43 | yes 1, 0-1, -139
- e old (cuts 40.67, 77 bars): low 100, 56-44, 56.0%, +525 | mid 101, 50-51, 49.5%, -630 | high 99, 52-47, 52.5%, -954
- e G1a (cuts 41, 89): low 25, 15-10, 60.0%, +236 | mid 22, 12-10, 54.5%, -26 | high 24, 11-13, 45.8%, -392

## Permutation (tables/permutation.csv)
5 descriptors x 2 readings x 3 periods x 2 statistics = 60 p values: about 3 under 0.05 are expected by chance.
Under 0.05: b old Y1 (win 0.000, pips 0.000), b old both (win 0.004; pips 0.19), e G1a Y2 (pips 0.016; 6 trades in "high"). b old Y2: 0.71 / 0.93, so Y1 does not repeat.

## The 8 pictures that started this (tables/eight_pictures.csv)
The sheet has 5 losers (kept 2-6), 3 wins.
- kept 2, 4: flagged by a high, b high, c LH+LL. Matches the eye.
- kept 5: b high, d yes, c mixed. Partly.
- kept 3, 6: a mid, b mid, d no; c HH+HL (3) / mixed (6). The descriptors do not catch what the eye saw.

## Pictures (docs/research/round112/; old, c only, seed 112)
against_1..6 (LH+LL), with_1..6 (HH+HL), sheet_against.png, sheet_with.png. AI's eye:
- Marks sit on visible highs and lows in all 12.
- against_1..6: the earlier move looks finished or stalled in 6 of 6. 2 of the 6 still won.
- with_1, with_2: bought after the top, price already flat or falling, yet HH+HL, because the last CONFIRMED swings are older. c misses a fresh top.
- with_4 (tops differ by about 1 pip) and against_6 (lows nearly equal): a person would say "flat"; the code has no tolerance.

## Defects
- "old" trades overlap and cluster, so shuffling single trades makes p too small.
- Hypothesis came from 8 pictures of the same data; totals were already known. Not an independent test.
- c: 5-bar lag, no tolerance, highs and lows need not alternate. a, b depend on the 75-bar window (assumed).
- e uses the one-bar change of SMA75, which flips on small noise; 5 old trades enter with it against the trade.
- Terciles differ between the two readings. Small buckets in G1a (6-18 per year).
- Stop width differs between buckets and was not looked at; pips are not risk-adjusted.

## Run
python -B code/where.py ; python -B code/pics.py
