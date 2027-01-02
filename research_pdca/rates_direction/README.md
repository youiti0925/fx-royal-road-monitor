# Interest rates as a direction rule (experiment; a separate method, not the owner's royal road)

USDJPY 2022-02-11..2024-01-31, prices and rates < 2024-02-01. y1 to 2023-01-31, y2 from 2023-02-01. Rules written first:
`PLAN.md`. `study_gate.py` not passed, picture not approved. Fixed 1 lot, bid/ask, +0.5 pip, **swap excluded**.
Yardstick: 1,100 pips a month. US yields used from the next trading day; Japan 10y is monthly only (used the next month).

| rule | pips y1 / y2 | a month (2 yr) | max DD y1/y2 (2 yr) | flips y1/y2 | p random times y1/y2/both | p shift both | delayed 1 day, 2 yr | without best trade, 2 yr |
|---|---|---|---|---|---|---|---|---|
| always long | 1405 / 1689 | 131 | 2415/1120 (2415) | 0/0 | - | - | 3094 | 0 |
| P price only (20-day avg) | 3626 / 1496 | 217 | 858/838 (858) | 17/17 | .02/.10/.008 | .050 | 4659 | 3661 |
| Y1 US 10y | 2600 / 125 | 115 | 1550/1311 (1781) | 18/31 | .07/.41/.07 | .13 | 3182 | 1411 |
| Y2 US 2y | 2134 / -2339 | -9 | 1860/2698 (3689) | 26/34 | .08/.94/.45 | .60 | 2223 | -1586 |
| Y3 US-Japan 10y gap | 3044 / -824 | 94 | 1550/1705 (1705) | 21/52 | .03/.64/.10 | .14 | 963 | 906 |
| Y4 5-day change of US 10y | 565 / -1665 | -47 | 2076/2318 (3326) | 43/59 | .17/.82/.53 | .65 | 2641 | -2002 |
| Y5 price AND Y1 | 3155 / 814 | 168 | 898/697 (898) | 25/44 | .005/.20/.009 | .046 | 3959 | 2756 |
| Y6 price, Y1 disagrees (control) | 391 / 480 | 37 | 547/512 (547) | 27/43 | .60/.38/.30 | .14 | 399 | 69 |

- 6 yield rules. Flags (positive and above random mean both years): Y1, Y5 = 2; chance about 1.5. Strict: none.
- Y5 = 168 a month, 15% of 1,100. Less than price alone (217) with about the same drawdown.
- Time long/short/flat, flips, pips, per month, DD, without-best, delayed, p, shift p for every rule, year and quarter:
  `tables/results.csv` (2022Q1 and 2024Q1 are partial). Positive full quarters of 8: P 8, Y5 8, always long 6, Y3 5,
  Y6 5, Y1/Y2/Y4 4. Quarters beating always long: P 4, Y3 4, Y2/Y4/Y5/Y6 3, Y1 2.

## Earlier at the big turns? No (7 turns, extremes picked with hindsight; `tables/turns.csv`)
Date each rule changed into the new side (days after the extreme). "on" = already on that side at the extreme, not counted.

| turn | extreme | P price | Y1 | Y2 | Y3 | Y4 | Y5 |
|---|---|---|---|---|---|---|---|
| 1 sell | 22-05-09 | 05-12 (3) | 05-13 (4) | 05-13 (4) | 05-13 (4) | 05-12 (3) | 05-19 (10) |
| 2 buy | 22-05-24 | 06-01 (8) | 06-02 (9) | 05-24 (0) | 06-02 (9) | 06-02 (9) | 06-02 (9) |
| 3 sell | 22-10-21 | 10-26 (5) | 11-11 (21) | 10-28 (7) | 11-11 (21) | 10-27 (6) | 11-11 (21) |
| 4 buy | 23-01-16 | 02-03 (18) | 01-31 (15) | 01-31 (15) | 02-07 (22) | 01-23 (7) | 02-06 (21) |
| 5 sell | 23-06-30 | 07-10 (10) | on | 07-13 (13) | on | on | none |
| 6 buy | 23-07-14 | 07-21 (7) | on | 07-21 (7) | on | 07-21 (7) | 07-21 (7) |
| 7 sell | 23-11-13 | 11-17 (4) | on | 11-14 (1) | on | on | 11-17 (4) |

Earlier / same / later than price: Y1 1/0/3 (3 on), Y2 3/1/3, Y3 0/0/4 (3 on), Y4 1/2/2 (2 on).
"on" in turns 5 and 6 did not last (the yield rule switched again within days); see `already_since` in the table.

## With the known entry (clean v2 half-pullback touch; chart stop and target; `tables/combo.csv`)

| filter, sizing | trades a week | pips y1/y2 | 2 yr (a month) | max DD 2 yr | win | without best |
|---|---|---|---|---|---|---|
| Y5, every touch (max 2 lots) | 0.92 | 1250 / 687 | 1938 (82) | 855 | 57% | 1611 |
| P, every touch (max 2 lots) | 1.16 | 1415 / 415 | 1830 (77) | 896 | 55% | 1481 |
| Y5, max 1 lot | 0.85 | 1261 / 767 | 2028 (86) | 844 | 59% | 1701 |
| P, max 1 lot | 1.06 | 1426 / 439 | 1865 (79) | 896 | 56% | 1517 |

Y5 drops about a fifth of the trades for +100 to +160 pips. Not tested against dropping trades at random.
Owner's count target for the big wave is 1 a week; Y5 gives 0.85-0.92.

## Picture
`docs/research/round88/rates_y5.png` (daily price coloured by the Y5 position, US 10-year underneath).

## Unproven / limits
- That rates add anything to price. Y5's p (.009 random, .046 shift) is about the same as price alone (.008, .050).
- y2 is weak for every yield rule. One pair, two years already used; P (20-day) was itself picked after seeing 9 rules.
- Swap/carry excluded. Only levels vs a 20-day average and a 5-day change were tried; no rate expectations or news.
- Y6: the request's words read literally equal Y5; built as "price side only when Y1 disagrees" (assumption).
- No independent check; no separate truncation test (yields are asserted to be dated before the bar's trading date).
  Today's FRED values were used, not the values as first published.

Run: `code/rates.py` (log `tables/run.log`), `code/picture.py`.
