# Session / level methods of other traders on USDJPY: results

**EXPERIMENT on other people's methods. Separate from the owner's royal road. `study_gate.py` not passed, assumptions not
approved by the owner, pictures not approved.** Entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules and assumptions:
`PLAN.md` (written first, unchanged after results). y1 / y2, strict bid/ask + 0.5 pip. Yardstick 1,100 pips a month.

**No method shows dependable money after costs.** Two of 14 cells are flagged (S2x2, S4); no edge could give up to 3.5.

| cell | trades/day | win % | break-even % | pips | pips/month | per trade | worst | max DD | without best 5 | random mean | p | trend filter pips |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 Tokyo range, London | .90/.95 | 52/50 | 43/52 | +1605/-531 | +138/-44 | 7.1/-2.2 | -224/-145 | 550/1213 | 536/-1190 | 295/0 | .07/.74 | 1078/-183 |
| S1b stop at middle | .90/.95 | 47/43 | 38/43 | +1586/-11 | +136/-1 | 7.0/-0.1 | -129/-145 | 458/774 | 586/-670 | 379/-21 | .06/.49 | 1186/140 |
| S2 box, target 1 width | 1.12/1.26 | 54/47 | 47/48 | +1450/-212 | +124/-18 | 5.1/-0.7 | -189/-116 | 538/984 | 846/-717 | -247/-284 | .01/.47 | 1000/-3 |
| **S2 box, target 2 widths** | 1.12/1.26 | 51/44 | 42/44 | +2109/+142 | +181/+12 | 7.4/0.4 | -189/-116 | 548/855 | 1304/-464 | 89/-144 | .01/.37 | 1488/246 |
| S3 box 9-11:30, TP30 | .97/.98 | 48/35 | 41/42 | +704/-779 | +60/-65 | 2.9/-3.1 | -21/-21 | 247/880 | 556/-927 | -87/-347 | .02/.89 | 605/-350 |
| S3 TP50 | .97/.98 | 39/31 | 33/33 | +971/-237 | +83/-20 | 4.0/-1.0 | -21/-21 | 258/628 | 724/-485 | 68/-300 | .03/.45 | 1032/63 |
| **S4 9:54 candle** | .95/.96 | 43/42 | 43/39 | +97/+582 | +8/+48 | 0.4/2.4 | -100/-59 | 751/805 | -487/+22 | -234/-240 | .29/.07 | 489/899 |
| S5 band walk M5 | 14.8/15.2 | 52/51 | 66/66 | -4899/-4561 | -420/-380 | -1.3/-1.2 | -77/-40 | 4923/4561 | -5042/-4673 | -3848/-4372 | .98/.68 | -2185/-2122 |
| S5 M15 | 4.6/4.9 | 57/57 | 67/67 | -1746/-1589 | -150/-133 | -1.5/-1.3 | -34/-40 | 1767/1652 | -1890/-1707 | -1642/-1495 | .60/.57 | -708/-814 |
| S6 squeeze M5 | 6.7/6.5 | 25/24 | 34/34 | -2846/-2889 | -244/-241 | -1.7/-1.7 | -31/-59 | 2941/3014 | -3247/-3320 | -2425/-2598 | .78/.77 | -1234/-1145 |
| S6 M15 | 2.6/2.6 | 30/27 | 35/36 | -1010/-1636 | -87/-136 | -1.5/-2.5 | -80/-63 | 1138/1636 | -1596/-2166 | -1139/-1520 | .40/.62 | -379/-417 |
| S7 follow level break 10/20 | .94/1.00 | 30/36 | 35/35 | -359/+72 | -31/+6 | -1.5/0.3 | -12/-11 | 562/271 | -457/-26 | -250/-312 | .71/.05 | -64/210 |
| S7b same, 5/2 | .94/1.00 | 54/62 | 79/79 | -437/-303 | -37/-25 | -1.8/-1.2 | -12/-11 | 440/311 | -444/-310 | -305/-323 | 1.0/.35 | -269/-154 |
| S7r fade the break | .63/.74 | 20/19 | 22/26 | -223/-655 | -19/-55 | -1.4/-3.5 | -87/-117 | 746/756 | -977/-1045 | 42/-205 | .65/.86 | 388/164 |

## The two flagged cells
| pips y1/y2 | +0.0 | +0.5 | +1.0 | buys (+0.5) | sells (+0.5) |
|---|---|---|---|---|---|
| S2x2 | 2251/303 | 2109/142 | 1967/-19 | 1169/425 | 939/-283 |
| S4 | 217/704 | 97/582 | -24/459 | 223/612 | -127/-30 |

- S2x2 is nearly all year 1 (yen trend). 64% of trades end on time, not on stop or target. Median stop 57/45 pips.
- S4: only the buys made money. Year 1 is +8 a month with 751 drawdown.
- Quarters: both lose in some (S2x2 2022Q3, 2023Q2; S4 2022Q4-2023Q2, 2024Q1). All cells: `tables/quarters.csv`.
- Trend filter column is a subset of taken trades, not compared with random and not a flag (S1b and S3t50 turn + in both).

## Cause of failure
Gross = result before spread and extra cost (approximate: spread at entry added back). Median spread 0.5 pip.
- S5, S6: **cost**. Gross about 0 per trade (-0.2..0.0; S6M15 y2 -1.05), and 2.6-15 trades a day each pay spread + 0.5.
- S7, S7b: **cost** and no direction (gross -0.4..+1.6; S7b needs 79% wins with a 2-pip target, got 54-62).
- S7r: **direction/stop**: wins 19-20% against 22-26% needed; no better than random; few very large stops.
- S1, S1b, S2x1, S3: **direction** in year 2 (near or below zero before cost; sells lose in y2). Year 1 gains do not repeat.
  S1/S1b/S2 are mostly time exits; S3 uses a fixed 20-pip stop and lost on it in y2.

## Not done / limits
- S8 skipped (momentum and "opposite to previous day" undefined). S2's London-hour box and M09's trendline not coded.
- Two already-used years, one pair. No independent check; no truncation test. Walker = `own.Walk` on 300 trades.
- Sources read as written pages through a summarising tool; no video watched. S1 uses the source's London 08-17 local
  (16-01 JST summer, 17-02 winter), not 16-24 JST.
- Max DD on closed trades. Random entries match year, side and JST hour.

## Files
`code/sm.py <scratch>` (tables), `code/cards.py <scratch>`; `tables/main.csv` (costs, sides), `random.csv`, `quarters.csv`,
`trades_*.csv` (S5M5, S6M5 written to scratch only). Cards (seed 92): `docs/research/round89/S2x2_sheet.png`,
`S2x2_after_sheet.png`, `S4_sheet.png`, `S4_after_sheet.png` (+ singles).
