# royal_sma: royal road decides WHERE and WHICH WAY, the 20 SMA rebound decides WHEN (experiment, not verified)
study_gate has NOT passed; nothing is owner-approved. USDJPY 2022-02-11..2024-01-31 (used many times): nothing here confirms anything.
Rules: PREREG.md (written before outcomes), RULES.csv, ASSUMPTIONS.csv. Every row: tables/all_rows.md (rows.csv, trades_*.csv). 1回 = one trade; 1 pip = 100 yen.

## Numbers
- 156 cells, 130 with trades. Pips positive 53, win rate above break-even 53.
- Against random: p<0.05 in 16 (chance about 6), p<0.01 in 5 (about 1), but also p>0.95 in 19 (about 6). Both tails are too full, so these p values are not reliable
  (real trades come in bunches, random draws are independent). Year 1: 2 cells p<0.05; year 2: 14.
- p<0.05 in BOTH years: 1 cell, and it is scene4's own trigger, not the moving average:
  small P3 T0 X1: Y1 78回 41勝37敗 52.6% +143pips +14,290円 / Y2 114回 58勝56敗 50.9% +37pips. Together about +1 pip a trade after costs.
- Line required, big: MA timing almost never happens. Signals in 2 years: H1 7, M15 1, M5 3 (without the line, entries taken at 1:1: 34, 101, 246).

## The asked combination (line + 20 SMA rebound, small waves, 1:1)
- H1: Y1 10回 7勝3敗 +174pips +17,415円 / Y2 18回 8勝10敗 -415pips
- M15: Y1 10回 1勝9敗 -281pips -28,100円 / Y2 31回 19勝12敗 +235pips
- M5: Y1 14回 8勝6敗 +21pips +2,115円 / Y2 21回 13勝8敗 -176pips
- Too few (0.2..0.6 a week) and the sign flips between years.

## Baselines beside it
- scene4 trigger, small, line, 1:1: Y1 275回 139勝136敗 -5pips / Y2 433回 209勝224敗 -193pips (1.1 and 1.7 a day; the most of any row).
- scene4 trigger, big, line, next-line target: Y1 26回 11勝15敗 +243pips / Y2 59回 29勝30敗 +26pips (0.5 and 1.1 a week).
- Direction only + H1 rebound (no line), 1:1: Y1 12回 8勝4敗 +46pips / Y2 22回 8勝14敗 -619pips.
- Targets: big about 1 a week is reached only by some rows; small "several a day" by no row.

## Pictures (docs/research/round105/): T1_scene1..8, T2_scene1..8, T1_sheet1..2, T2_sheet1..2
Seed 105, from all qualifying triggers, cut at the entry bar; no outcomes. T2 has 1 big + 7 small (only 1 big signal exists; PREREG said 4 + 4).
AI's eye on "with the flow, at a line, rebounding off the average" (tables/card_review.csv): yes 4 (T1-2, T1-3, T1-6, T2-7), partly 10, no 2 (T2-2, T2-8).
Common faults: price going sideways around the 20 SMA with a small candle; a line that price has crossed many times; T1-1 and T1-7 are the same bar.

## What the system sees / does not see
Sees D/H4 wave direction, V2 waves and box, lines with bounce history, the 50% zone, a 20 SMA pullback and one candle. Does not see news, patterns, candle names, K50 other questions, 3 grounds, K56, daily wall, sideways chop around the 20 SMA.
The royal-road filters left out here are not dropped from the system; dropping any needs the owner (LESSONS 8).

## Where an assumption decides the result
- "At a line" (Q02): with it, H1 big signals fall from 52 to 7, M5 from 350 to 3.
- Next-line target (Q07): often very close (9..24 pips against stops of 20..90), so the break-even win rate reaches 75..90%.
- Stop place (Q06): big P2 T0 X3 Y1 is -706 pips with S1 and -1134 with the line stop; small P3 T0 X1 +143 and +93.
- 75 SMA conditions (Q01): removed here; other readings were not computed.

## Only the owner can decide (one picture each)
1. T1_scene3.png:「線(143.54)より60pips上で陽線が確定しました。これは「線の所」で入る場面ですか?」
2. T2_scene2.png:「システムはこの4時間足を「上」と読んでいます。上ですか?」
3. T1_scene5.png:「利確はどれですか。紫(次の線、5pips先)、緑(1:1)、それ以外?」

## Fixed during the run (no rule changed)
- Sell stops had the wrong sign in count.py: fixed before any result was read.
- Year 2 rows were empty (year filter bug): fixed after year 1 had been seen.
- Flip line touches were stamped before the flip was known (look-ahead): fixed; no signal, picture or number changed.
Check: 300 sampled trades re-walked from raw minutes, 0 mismatches (same author; random draws and signal code not independently checked; no separate reviewer).

## Read / not read
SOURCES.md. Not read: owner slide images and READING.md this round, full owner_messages.txt, other CORE rows.

## Run (in code/; SCENE_TMP = scratch)
python -B scenes.py D H1; python -B scenes.py H4 M15; python -B -c "from common import *; pickle.dump((signals_t123(touch_index()),signals_t0()),open(SCRATCH/'rs_sigs.pkl','wb'))";
python -B cards.py; python -B count.py big; python -B count.py small; python -B table.py
