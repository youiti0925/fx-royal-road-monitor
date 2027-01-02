# Other traders' rules on USDJPY: results

**EXPERIMENT on other people's rules. A separate method from the owner's royal road. `study_gate.py` not passed, pictures
not approved.** Entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules and assumptions: `PLAN.md` (written first).
y1 / y2, +0.5 pip extra cost on top of bid/ask. Yardstick: about 1,100 pips a month.

| rule | trades/day (week) | win % / break-even % | pips y1/y2 | pips/month | per trade | worst | max DD | random mean | p |
|---|---|---|---|---|---|---|---|---|---|
| T1a H1 200 SMA | 0.11/0.13 (0.5/0.6) | 30/20, 44/16 | +751/+1866 | +64/+156 | +28/+58 | -290/-107 | 490/373 | +495/+66 | .36/.001 |
| T1b H4 200 SMA | 0.02/0.03 (0.1) | 0/-, 25/41 | -290/-451 | -25/-38 | -72/-56 | -126/-437 | 290/713 | +168/-25 | .99/.76 |
| T1c H1 200 EMA | 0.13/0.12 (0.6) | 25/17, 26/14 | +820/+732 | +70/+61 | +26/+24 | -299/-97 | 594/208 | +502/+107 | .36/.11 |
| T2 envelope fade | 12.8/7.9 (64/39) | 32/62, 30/63 | -4414/-3121 | -378/-260 | -1.4/-1.6 | -12/-12 | 4415/3121 | -3640/-2292 | 1.0/1.0 |
| T3 EMA pullback | 17.5/17.4 (87/85) | 18/30, 19/31 | -5109/-4855 | -438/-405 | -1.2/-1.1 | -38/-51 | 5115/4855 | -5358/-5390 | .27/.09 |
| T4 15 pips, his hours | 0.49/0.39 (2.5/1.9) | 45/55, 54/53 | -455/+5 | -39/0 | -3.7/0.0 | -21 | 455/325 | +15/-139 | .96/.24 |
| T4 15 pips, all hours | 0.90/0.65 | 46/56, 52/51 | -876/+7 | -75/+1 | -3.8/0.0 | -21 | 880/445 | -17/-205 | .99/.22 |
| T4 25 pips, his hours | 0.22/0.16 | 31/42, 46/40 | -296/+128 | -25/+11 | -5.4/+3.1 | -21 | 368/162 | +99/-55 | .96/.13 |
| T4 25 pips, all hours | 0.43/0.31 | 33/45, 42/38 | -596/+166 | -51/+14 | -5.4/+2.1 | -21 | 673/276 | +128/-104 | .99/.14 |

All three costs: `tables/main.csv`, `tables/random.csv`. Max DD is on closed trades.

## Flags
9 cells x 2 years. Flag = positive and above random mean in both years; no edge would give at most about 2.3 such cells.
**Flagged 2: T1a, T1c**, which are nearly one rule (45 of 59 T1a entries have a T1c entry within 24h). Above the 95th
percentile: only T1a in y2. y1 is not distinguishable from random (p 0.36).

## T1 caveats (`tables/t1_checks.txt`, computed after results)
- Without the best 3 trades: T1a -205/+793, T1c -292/-47.
- Stop/target from the entry: median about 36-42 / 122-200 pips; hold median 0.2-0.7 days, max 19 days.
- Long/short pips: T1a y1 +532/+219, y2 +657/+1209. At most 2 open at once.
- Symmetric (stop = target = own stop): win 59/59% vs random 52/48 (p .27/.12); T1c 47/55 vs 51/50. Not shown.
- Median best/worst move in 4h: T1a 36/31 and 21/22 vs random 17/19 and 15/19. Bigger swings both ways, not a clear direction.
- Cards A1, A2, A5 are at US rate decision / CPI times (from my memory, not checked against a calendar).

## Cause of failure
- T2: cost and direction. 1:1 at 2-4 pips with 0.4-0.5 pip spread + 0.5 needs 62% wins; got 30-32%. Still negative at +0.0
  (-0.86/-1.05 per trade) and worse than random entries (win 32 vs 36, 30 vs 36). Zone detail: `tables/t2_zones.csv`.
- T3: cost. About -0.6 per trade even at +0.0, the same as random; the signal adds nothing measurable. 17 trades a day.
- T4: direction in y1 (worse than random; fading in a strong trend year). y2 about zero at 15 pips, small plus at 25 pips
  with only 41 trades. Fixed 20-pip stop. The trigger is mine; Jun's entry is judgment.
- T1b: 4 and 8 trades, too few.

## T5 take profit 2 pips before 00/50 (clean_v2 entries, change only)
| exit | pips change y1/y2 | win % before -> after | trades with a moved target |
|---|---|---|---|
| X2 | -627/-841 | 58->85, 60->77 | 47/52 of 52/70 |
| X1 | -446/-443 | 58->85, 60->77 | 47/52 of 52/70 |

It cuts the winners short. Do not add it.

## Not done / limits
- T2 news skip skipped (repo calendar starts 2024-03). "2 ticks" for outer zones, key-level breaks, speeches, Aug/Dec not coded.
- Envelope-to-pips mapping and the T1 stop/target are not the traders' statements. Sources read through a summarising fetch tool.
- No truncation (look-ahead) test and no independent check. Walker = `own.Walk` on 300 random trades.
- H4 200 average needs warm-up: T1b starts a little after 2022-02-11. One pair, two years already used.
- Cards (seed 90, before-entry only): `docs/research/round84/T1a_sheet.png` (A1-A6), `T1c_sheet.png` (B1-B6).
- Run in `code/`: `rules.py <scratch>`, `checks.py <scratch>`, `cards.py <scratch>`.
