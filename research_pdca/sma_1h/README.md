# sma_1h — the owner's 1H SMA deck, counted as an EXPERIMENT (not a verification)

scripts/study_gate.py has NOT passed. No picture is owner-approved. USDJPY, entries 2022-02-11..2024-01-31 (used many times before).

## Numbers
- 82 cells (38 rows of the 15-slide deck + 3 rows of the second material, x 2 years). 1:1 kept everywhere; no stop/target search.
- Win rate 25.4% to 61.9%. 0 cells reach the deck's 78%. Win rate above the row's break-even in 29 cells. Pips positive: 25 cells in year 1, 4 in year 2.
- Against random entries: p<0.05 in 5 of 82 (chance: about 4), p<0.01 in 0; all 5 in year 1. Same-width random: 1 of 76. Nothing is distinguishable from chance.
- Positive in both years: only cluster break with stop S2, filter on (+272 / +40 pips; with early exit +252 / +33). Year 2 is close to zero; with 82 cells this is not a finding.

## Basic rule, middle reading (1万通貨)
- S1 Y1: 142回 78勝64敗 54.9% +389pips +38,863円(最悪 -139、最大の下げ 1136、週2.8回)
- S1 Y2: 158回 80勝78敗 50.6% -1,448pips -144,795円(最悪 -273、最大の下げ 2044、週3.0回)
- S1 + early exit: Y1 50勝92敗 35.2% +46pips / Y2 63勝95敗 39.9% -231pips
- S2: Y1 75勝67敗 52.8% -74pips / Y2 76勝82敗 48.1% -562pips
- S3: Y1 71勝71敗 50.0% -452pips / Y2 78勝80敗 49.4% -224pips
- cluster break, S1: Y1 39勝25敗 60.9% +433pips / Y2 35勝35敗 50.0% -216pips
- every row in this layout: tables/all_rows.md (CSV: tables/rows.csv, tables/rows_ai_fx.csv)

## Second material (ai_fx): 4H, 10/10 pips
- 20/75 SMA cross: Y1 17回 7勝10敗 41.2% -38pips -3,850円 / Y2 19回 6勝13敗 31.6% -79pips -7,950円 (break-even 52.5%)
- 20 EMA + daily D1: Y1 6勝5敗 54.5% +4pips / Y2 6勝6敗 50.0% -6pips
- 20 EMA + daily D2: Y1 4勝4敗 50.0% -4pips / Y2 4勝4敗 50.0% -4pips
- 8 to 19 trades a year: too few to tell anything. Its own 2024 result (58%) was not reproduced (2024-02 onward not touched).

## Pictures (docs/research/round102/)
- entry_1..8.png: random (seed 102) from the middle reading, cut at the entry bar. stop_1..4.png: flat 75 SMA.
- ai_fx_entry_1..4.png: random 4H crosses.
- Against slides 7/8 (AI's eye, not the owner's): 1, 2, 6 look similar. 3, 4, 7, 8 have price going sideways around the 20 SMA; 8 looks like the slide 9 STOP picture. Trigger candles are mostly smaller than the big ones on slides 7/8.

## What the method sees / does not see
- Sees: slope of the 75 SMA over 24 bars, a touch of the 20 SMA zone, one candle's colour and body size, close vs 20 SMA (cluster: a 6-candle box).
- Does not see: sideways price while the 75 SMA still slopes ("tangled" on slide 9 is only covered by the slope), horizontal lines, wave shape / Elliott 3rd wave (slide 13), higher timeframes, news, time of day.

## Sensitive to assumptions
- "Broke above": the pre-pullback high gives Y1 +1,371 / Y2 -1,466 pips (middle: +389 / -1,448).
- Stop place: Y1 from +389 (S1) to -452 (S3).
- Early exit: win rate about 50% -> about 35-45%; beats no early exit in 15 of 24 pairs.
- Flat filter: better than no filter in 13 of 24 pairs.
- Candle size: any candle -574 / -804; body >= 1.5 ATR only 29 / 41 trades, -137 / -1,457.
- Basic rule with S1: year 2 is negative under every one-at-a-time reading.
- 20 above 75 (slide 9 GO) conflicts with slides 5 and 7, where price and the 20 SMA are below the 75 SMA just before entry.

## Result is bad: cause and next step
- Cause: not established. Observed: year 2 win rate is about 50% at 1:1, not above random entries in the same direction; sideways scenes pass the filter.
- Next step: the owner's answers to the pictures below, then one recount of this same method. No change of method, no stop/target tuning.

## Only the owner can decide (3 pictures)
1. entry_8.png:「75は上向きでも、値段が横に行ったり来たりしています。これは入る場面ですか?」
2. entry_3.png:「この小さめの陽線は『明確な陽線』ですか?」
3. entry_2.png:「損切りはこの位置(押しの安値の少し下)でいいですか?」

## Read / not read
SOURCES.md. Read: both materials' pictures (15 + 12) and READINGs. Not read: the original videos; CORE.csv (a different method).

## Limits
- Fill is the next bar's open (v2.py waits one more minute). Overlapping positions all counted. Limit orders (slide 6 自動指値), stagnation condition, one-position-only: not computed.
- One week of 2023 (07-01..07-09) has no bars.
- Recheck: 150 random trades (rows without early exit, filter on) re-walked from raw minutes, 0 mismatches. Early exit, random draws and ai_fx trades were not independently rechecked. No separate reviewer has checked the code against the slides.

## Run (in code/)
python -B pics.py; python -B count.py; python -B count_ai.py pics; python -B count_ai.py; python -B summary.py
