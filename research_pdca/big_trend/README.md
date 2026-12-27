# Big trend as a position (experiment; `study_gate.py` not passed, pictures not approved)

USDJPY 2022-02-11..2024-01-31. y1 to 2023-01-31, y2 from 2023-02-01. Definitions: `PLAN.md` (written first).
Fixed 1 lot, bid/ask, +0.5 pip per position, **swap excluded**. Owner's yardstick: 1,100 pips a month.

| rule | pips y1 / y2 | a month (2 yr) | max DD y1/y2 | flips y1/y2 | p vs random times | p vs shift | delayed 1 bar | without best trade |
|---|---|---|---|---|---|---|---|---|
| always long | +1405 / +1689 | 131 | 2415/1120 | 0/0 | - | - | same | 0 / 0 |
| R1 owner daily | +2551 / -546 | 85 | 1197/1550 | 3/4 | .24/.53 | .19/.84 | 2196/-404 | 1467/-841 |
| R2 owner H4 | +2229 / -60 | 92 | 858/1847 | 19/21 | .10/.46 | .11/.58 | 1691/-484 | 900/-833 |
| R3 D and H4 | +2390 / -302 | 88 | 520/1445 | 22/25 | .17/.62 | .11/.78 | 2239/-534 | 1061/-1076 |
| R4 200-day | -1674 / -474 | -91 | 2742/1329 | 4/7 | .93/.53 | .89/.77 | -1164/-1225 | -1831/-889 |
| R5 20-day change | +3579 / +255 | 162 | 785/1177 | 13/15 | .02/.35 | .07/.51 | 3264/914 | 2025/-397 |
| R5 60-day change | +2319 / -374 | 82 | 1386/1870 | 2/20 | .26/.54 | .25/.76 | 2540/-29 | 850/-1938 |
| R6 20-day average | +3626 / +1496 | 217 | 858/838 | 17/17 | .01/.08 | .10/.21 | 3862/798 | 1922/746 |
| R7 daily 3/3 | +1903 / -1367 | 23 | 1197/2549 | 5/9 | .27/.81 | .19/.84 | 1135/-698 | 682/-1873 |
| R7 H4 3/3 | +1281 / +862 | 91 | 1615/1176 | 21/34 | .20/.22 | .20/.30 | 655/611 | -47/324 |

- **Flags** (positive and above random mean in both years): R5-20, R6, R7-H4 = 3 of 9; chance about 2.3.
  Strict (p <= .05 both years): none. R6 is the best, picked after seeing 9 rules; its p against the shift control is .10/.21.
- R4: only 2022+ data is allowed, so it is flat until 2022-10-07. Not a fair test of a 200-day rule. R5-60 starts 2022-03-28.
- Position time, trades, worst trade, longest time under water: `tables/years.csv`.

## Quarters (pips)
| | 22Q1* | 22Q2 | 22Q3 | 22Q4 | 23Q1 | 23Q2 | 23Q3 | 23Q4 | 24Q1* |
|---|---|---|---|---|---|---|---|---|---|
| market open->close | +569 | +1405 | +892 | -1360 | +163 | +1093 | +725 | -861 | +602 |
| always long | 568 | 1405 | 892 | -1362 | 163 | 1155 | 504 | -834 | 602 |
| R1 | 568 | 383 | 892 | 602 | -613 | 1155 | -1019 | 631 | -594 |
| R2 | 478 | 865 | 22 | 1324 | -711 | 642 | -779 | 122 | 205 |
| R6 | 178 | 710 | 1099 | 1533 | 228 | 692 | 414 | 119 | 149 |

*partial (from 02-11; January only). Positive full quarters of 8: R6 8; always long, R1, R2, R3, R5 6; R7-H4 5; R7-D 4; R4 1.
Quarters beating always long, of 8: R6 4, R4 1, others 2.

**Does the 2022 yen fall explain it?** For buy-and-hold, largely: 2022Q2+Q3 = +2297 of +3094. For the rules, not wholly: the
other six full quarters give R6 +3164, R5-20 +2843, R7-H4 +1735, R1 +1324, R3 +1196, R2 +1076, always long +194.
The owner-rule losses are in 2023Q1 and Q3 (turns detected late, then reversed).

## How late a turn is seen (median pips; `tables/lateness.csv`)
"Gone" = from the extreme to the flip; "kept" = the holding until the next flip.

| rule | gone y1/y2 | kept y1/y2 | holdings that made money y1/y2 |
|---|---|---|---|
| R1 (n 2/4) | 817/745 | +750/+206 | 100%/75% |
| R2 (n 18/21) | 320/195 | +15/-99 | 50%/29% |
| R6 (n 16/17) | 126/273 | -57/-9 | 31%/47% |
| R7-H4 (n 20/34) | 307/175 | -107/-37 | 45%/38% |

Trend rules win on a few long holdings; the typical holding loses or is near zero.

## With the known entry place (clean v2 half-pullback touch, no candle rule; `tables/combo.csv`)
The v2 touch itself already requires D, H4 and wave frame to agree, so R1-R3 accept every touch (55/77).

Every touch = a new lot, exit on stop or rule flip:

| rule | per week | pips y1/y2 | max DD y1/y2 | most lots at once | hold from flip y1/y2 |
|---|---|---|---|---|---|
| R1 | 1.1/1.5 | +5582/-4149 | 6989/12718 | 11/21 | +2551/-546 |
| R2 = R3 | 1.1/1.5 | +6650/+1995 | 3559/5850 | 11/18 | R2 +2229/-60 |
| R6 | 1.1/1.3 | +7975/-1149 | 3767/5234 | 9/15 | +3626/+1496 |
| R7-H4 | 1.1/1.3 | +6172/-52 | 3651/3411 | 11/11 | +1281/+862 |

Max 1 lot: R1 +2089/+1 (DD 1233/1187), R2 +1630/+191 (880/945), R6 +2767/+305 (765/707), 0.2-0.5 trades a week.
The big "every touch" totals come from stacking up to 21 lots, not from a better place. At the same size (1 lot) the
touch gives about the same or less than holding from the flip in y1, and near zero in y2.

## Limits
One pair, two years already used; nothing confirmed on unseen data. Swap excluded. No independent check.
Truncation test on the direction state (swings 3 and 5, daily and H4): no look-ahead; walker and v2 detector reused.
Run in `code/`: `trend.py`, `pictures.py`. Pictures: `docs/research/round85/` (colour = position at that day's close).
