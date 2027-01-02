# Interest rates as a direction rule (experiment). Written before any result of this folder was computed; no tuning after

**experiment**. Separate method (fundamentals), **not the owner's royal road** (owner earlier: 「ファンダメンタルもね」).
Not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY. Results only for 2022-02-11..2024-01-31. y1 = 2022-02-11..2023-01-31, y2 = 2023-02-01..2024-01-31. Both years
were already used by earlier work. No price or rate from 2024-02-01 on.

## Data
- Prices: as `big_trend` (`v2.World`, 1m bid/ask, files cut at 2024-02-01). H1 marks, fills, costs as `big_trend/PLAN.md`:
  change filled at first 1m open >= daily bar end + 1 min, bid/ask, spread floor 0.4 pip, +0.5 pip per position. Fixed 1 lot.
  **Swap / interest carry NOT included** (matters here: long USDJPY earned carry in this period).
- FRED public CSV, no key, 2021-01-01..2024-01-31: DGS10, DGS2 (daily), IRLTLT01JPM156N (Japan 10y, **monthly average**;
  no daily Japan series on FRED). No optional controls (VIX, oil) used.
- **Lag.** A US value dated d is used only at daily closes (NY 17:00) of trading days after d (FRED publishes it the next
  day). The Japan value of month M is used only for yield dates in month M+1 or later (forward fill). Missing days dropped.

## Rules (all read at each daily close; long / short / flat)
- Y1 US 10y above / below the average of its own last 20 observations -> long / short; equal -> flat.
- Y2 the same with US 2y.
- Y3 the same with (US 10y - Japan 10y), Japan monthly forward-filled as above.
- Y4 sign of US 10y minus US 10y 5 observations earlier.
- Y5 price rule (daily close vs SMA20 of daily closes = big_trend R6) and Y1 say the same side -> that side, else flat.
- Y6 mirror control of Y5: price rule and Y1 **disagree** -> the price rule's side, else flat. (The request's wording
  "disagree -> flat" read literally is Y5 again; this reading of "mirror control" is an assumption.)
- Shown only as baselines: price rule alone (P, = R6), always long.

## Measures (per year, per calendar quarter, and both years)
As `big_trend`: time long/short/flat, flips, pips marked on H1 closes (open trade included), pips per month beside the
owner's yardstick 1,100, max drawdown on H1 closes, pips without the best trade.
Controls: always long; the same number of changes at random daily closes (1000 draws, p); the rule delayed one daily bar;
the rule's own position series circularly shifted by random offsets inside the period (1000 draws, p). Seed 1.

## Turns
The 7 turns of `direction_fix/tables/late_flips.csv` (extremes picked with hindsight). For P and Y1..Y5: first daily close
at/after the extreme where the rule **changes into** the new side, searched up to the next turn's extreme. If the rule was
already on that side at the extreme, that is written with the date it got there (not counted as "earlier": it may be luck or
a flip that happened for another reason). Days and price pips from the extreme at the fill. Also how often the rule left the
new side again before the old rule (F0) turned.

## Combination with the known entry place
clean-v2 half-pullback touch (first bar of the visit; detector unchanged, so its own D/H4/wave swing filter still applies),
taken only if the rule (Y5, or P for comparison) is on that side at that time. Stop = wave start - (spread + 1 pip),
target = wave extreme known at the touch; exit only by stop or target (marked at data end if neither). Trade only if
stop < fill < target. Two rows: every touch a new lot; max 1 lot.

## Reading, fixed now
- 6 yield rules (Y6 is a control). Flag = positive and above the random-times mean in both years; with no edge about
  0.25 x 6 = 1.5 flagged at most (rules overlap). Strict flag = p <= .05 (random times) in both years: chance 0.015 rules.
- "Best" = highest smaller-year pips among Y1..Y5 (picked after seeing; say so).
- "Earlier than price" = number of the 7 turns where the yield rule changed into the new side on an earlier date than P,
  both changes after the extreme; already-on-side cases listed separately.
