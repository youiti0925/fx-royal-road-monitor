# Why the 2025-07.. confirmation failed (experiment; descriptive only; `study_gate.py` not passed)

No new entry, exit, filter or parameter was evaluated. Periods: dev 2022-02..2024-01, pass 2024-02..2025-06,
fail 2025-07..2026-12. Run in `code/`: `describe.py`, `pictures.py`. Pictures: `docs/research/round91/`.

## 1. The market
| | dev | pass | fail |
|---|---|---|---|
| half-pullback visits: wave end reached before wave start | 53.3% (n184) | 47.4% (n97) | **35.1% (n94)** |
| same, no-skill share from the distances | 50.1 | 52.1 | 50.0 |
| buy / sell visits reaching | 55.9 / 45.8 | 46.5 / 48.1 | 40.0 / 28.2 |
| quarters under 50% | 3 of 8 | - (2025Q1 38, Q2 42) | 6 of 6 |
| daily close crossings of its 20-day average, per 20 days | 1.34 | 1.95 | 2.85 |
| quarter trend efficiency, mean (partial 2024Q1 left out) | .113 | .110 | .063 |
| average daily range, pips | 138 | 147 | 110 |
| days moving with the 20-day side | 57.7% | 50.4% | 49.3% |
| v2 waves per day H4 / H1 | .24 / .86 | .26 / .83 | .21 / .94 |

The number of waves did not fall; what fell is how often a half pullback continued. Per quarter: `tables/quarters_market.csv`.
2023Q1 (31.8%) and 2023Q3 (28.6%) in dev were as bad, so such quarters were already in the data.

## 2. The trades (A X2, 60: 21 target, 39 stop, -1767)
- Buy 36, 41.7% win, -263. Sell 24, 25.0%, -1504. H4 13, -658. H1 47, -1109. (dev: 59.0%; sell 25 trades 44%, +479.)
- Average win 60 / loss 78 pips: break-even 56% (dev 85 / 81: 49%).
- 20 of 24 shorts entered after the low of that daily down leg was already in (known only in hindsight): -1605.
  The other 4: +101. Daily "down" seen 2025-03-06, 1022 pips below the top; low 04-22; stayed "down" to 10-07.
- Not only the swing rule: the 17 shorts where the 20-day rule also said sell lost -1120, and B
  (20-day direction) lost -1328 on shorts.
- Worst 10: -1622 of gross loss -3034 (gross win +1267). 8 of the 10 are shorts.
- Lists: `tables/losing_shorts.csv`, `trades_A_X2_context.csv`, `worst10.csv`, `breakdown.csv` (month, frame, B).

## 3. Data holes
- 2025 weeks 29-30 and 2026 weeks 18-31 return **404 at the source**. Weeks on both sides return 200.
  Nothing was downloaded into `fxcm_m1_gapfill/`; the local files are not missing anything the source has.
  (Warm-up holes 2024 w51-53 and 2025 w1-2 are also 404.)
- 80 weekdays in the two holes (10 + 70); 82 missing weekdays in the fail period with holidays.
- Trades: 1 open across a hole (-124), 1 with a wave built across one (+276), 6 with a hole in the 20 daily bars
  before (+99). Union 7 trades, -24. The other 53: -1742. The holes do not explain the loss on the trades made.
  What would have happened in the 14 missing weeks cannot be known from this source.

## 4. The earlier pass
- **It was a different shape.** `confirm_2024` tested own.py with exit X0 (near target). A (clean v2, X2/X1), B and C
  were never run on 2024-02..2025-06 by that study.
- It was thin: 84.0% win against 82.6% from distances alone; random mean -554; a blind rebuild gave +102, not +544.
- Its last two quarters already looked like the fail period (reach 38 / 42%, 20-day-side days 45 / 36%).
- Early-bar random: the entry did not beat it in dev; in the fail period A X2 did (-1767 vs -1875, p .019), both losing.

## Cause by cause
1. Market: continuation after a half pullback dropped 53% -> 35% (dev -> fail). Largest visible change.
2. Rule: direction from daily swings turns very late, so shorts were sold after the low. Known before
   (`direction_fix`: 311-842 pips). The 20-day rule was also whipsawed.
3. Data: not the cause of the loss on the trades made.
4. Earlier pass: it says nothing about A/B/C; weak evidence even for X0.

**Cannot be decided:** whether the dev edge was fitting luck or a market state that ended; whether the X0 shape would
pass on 2025-07+; why continuation fell. Binomial p-values (33/94 vs 50%: .003; 21/60 vs 58%: .0003) assume
independent trades, which they are not.
