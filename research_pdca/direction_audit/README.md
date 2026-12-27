# direction_audit: how the D / H4 direction is read (recognition only; NO trade outcomes; study_gate not passed)
USDJPY 2022-02-11..2024-01-31. Holdout / old files not opened. scene4 and royal_sma imported unchanged. Nothing owner-approved.
Run: `code/audit.py` (needs `rs_sigs.pkl` from royal_sma in SCENE_TMP). Pictures: `docs/research/round106/`.

## The rule (file:line under research_pdca/)
- Bars: D and H4 cut at New York 17:00; only closed bars (royal_sma/code/common.py:18-22, :40-44).
- Swings: a turn counts only after price reverses 3 x ATR14 (ATR at the extreme) (scene4/code/core.py:64-65).
- V1: last two such highs and lows: both higher = up, both lower = down, else flat (core.py:108). A close beyond the last opposite swing = flat (core.py:110-113). No age limit.
- V2 (the one used): after price closes out of a box, direction = breakout side, replacing V1 (scene4/code/scene.py:47-55, :82-85).
  It ends only after 2 new big swings or a close beyond the FAR edge of the box (scene.py:54).
- Class c buys/sells against D/H4 on purpose (royal_sma/code/common.py:47-53). T2_scene8 is this; its H4 "down" label is what the rule read.
- Label and decision use the same function (royal_sma/code/cards.py:93 and common.py). No label bug, same H4 frame.

## 2022-08-11 10:15 (JST)
H4, last closed bar 10:00, close 132.77. Swings (bar start, JST): high 7/29 22:00 134.594; low 8/2 10:00 130.391; high 8/8 06:00 135.583 (known 8/10 22:00);
low before them 7/29 14:00 132.500. Higher high + lower low = V1 flat. The 7/28 high 137.462 is no longer one of the last two highs.
Box 130.391..134.594 (from 8/3) broke upward on 8/5 -> "up". Price fell back through the top, but the override waits for 130.391.
Daily: highs 5/9 131.347 -> 7/14 139.388, lows 5/24 126.361 -> 8/2 130.391 = up (swings 6..19 daily bars old, size about 4-5 yen).
At this bar R1/R2/R3 read H4 flat (not down) and daily flat/flat/down.

## Counts (every bar close; after warm-up)
R1: close vs 20 and 75 bar averages. R2: last 60 bars, order of high/low + close in outer third. R3: same swing rule at 1.5 x ATR.
| | H4 (2966 bars) | Daily (428 bars) |
|---|---|---|
| system up / down / flat | 48 / 24 / 28 % | 72 / 6 / 23 % |
| R1 up / down / flat | 45 / 19 / 37 | 53 / 16 / 31 |
| R2 | 47 / 18 / 35 | 50 / 18 / 31 |
| R3 | 40 / 29 / 31 | 55 / 19 / 26 |
| system up, R1 / R2 / R3 down | 10 / 4 / 213 | 12 / 15 / 48 |
| system down, R1 / R2 / R3 up | 29 / 33 / 142 | 0 / 0 / 2 |
| system up or down | 2123 | 331 |
| of those, >=2 readings OPPOSITE | 38 (1.8%) | 19 (5.7%) |
| of those, fewer than 2 readings agree | 645 (30%) | 129 (39%) |
| opposite cases: from the override / from swings alone | 12 / 26 | 2 / 17 |
| system flat while 2 readings show one direction | 340 | 83 |
Full 3x3 tables: `tables/confusion.csv`, `tables/summary.csv`.

## Entries (>=2 readings opposite)
| set | evaluable / all | system D or H4 opposite | TRADE SIDE opposite to H4 / D / either |
|---|---|---|---|
| royal_sma P2 x T1 | 43 / 45 | 0 | 0 / 0 / 0 |
| royal_sma P2 x T2 | 50 / 51 | 1 | 2 / 2 / 3 |
| scene4 all enter points (incl. class x = no entry) | 3100 / 3628 | 183 | 692 / 974 / 1245 |
| scene4 class a/b/c | 949 / 959 | 8 | 20 / 17 / 29 |
(Signals before the one-position rule. I count 96 royal_sma P2 T1+T2 signals, not 107. Not evaluable = warm-up.) `tables/entries*.csv`

## Pictures: what a person would call the H4 direction (AI's eye)
sheet1: X1 down (system up). X2 down to sideways (system up). X3 sideways (system down). X4 up, turned from 130 (system down).
sheet2: X5 up, same turn (system down). X6 up (system down). C (8/11) down, or at best sideways (system up).
sheet3: A1 up. A2 up, pausing. A3 up. A4 down.  sheet4: A5 down. A6 up.
X = random from "system opposite >=2" (pool 38 bars), A = random from "agree >=2" (pool 1478); seed 106. Bars cluster: X1/X2 and X4/X5 are the same episodes.

## Cause and smallest correction (description only; nothing implemented)
- The 8/11 case: the box-breakout override keeps "up" after price is back inside the box.
- Most opposite cases: the 3 x ATR swings are slow. Median age of the last confirmed swing there: H4 28.5 bars (max 42), daily 21 bars (max 29).
- Smallest correction: end the override at the first close back inside the box (keep `far` for the push start; add the broken edge for cancelling).
  Recognition only: 8/11 becomes flat; H4 opposite 38 -> 26, but agreeing bars 1478 -> 1253. Daily 19 -> 17, 202 -> 195.
- Removing the box override altogether is worse: H4 opposite 64, daily 42. (`tables/variants.csv`)
- The correction does NOT fix slow swings (X3-X5). Changing the swing size is a separate choice; ask the owner, keep the current form beside it.

## The system sees / does not see (direction)
Sees: 3 x ATR swings on D / H4, a close beyond the last opposite swing, box breakout. Does not see: the latest drop or rise until it is 3 x ATR and
forms a new pair, lower highs older than the last two swings, moving averages, slope.

## Limits / read
R1-R3 are proxies for an eye, not the owner's definition. Read: CLAUDE.md, LESSONS, scene4 and royal_sma README/code (parts), the two round105 cards.
Not read: owner slides/images, owner_messages.txt, CORE.csv this time. No separate checker.
