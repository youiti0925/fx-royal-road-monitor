# sma_1h — the owner's 1H SMA deck, counted as an EXPERIMENT (not a verification)

scripts/study_gate.py has NOT passed. No picture is owner-approved. USDJPY, entries 2022-02-11..2024-01-31 (used many times before).

## Numbers
- Before reading F (below): 82 cells (38 rows of the 15-slide deck + 3 rows of the second material, x 2 years). 1:1 kept everywhere; no stop/target search.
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

## Reading F (added after the owner asked why entry_8 is a buy; PREREG addendum, rows in tables/rows_f.csv)
Deck, buy side:
- p.4「上向き: ロング(買い)のみ」(only the 75 SMA direction). p.5「価格が20 SMAに接触、または一時的に割り込むポイント。」: its drawing has price and the 20 SMA under the 75 SMA at the dip; the marked bullish candle is still under the 75 SMA.
- p.7「寄り付き: 価格が下落し、20 SMA(青線)に深く接触。」: lows go under the 75 SMA, the 20 SMA dips to / slightly under it, then the big candle.
- p.8 sell: 20 SMA stays under the 75 SMA; price rallies through the 20 SMA up to the 75 SMA; big bearish candle.
- p.9 GO「ローソク足、20 SMA、75 SMAが規則正しく並んでいる」; STOP「ローソク足と20 SMA、75 SMAが複雑に絡み合い交錯している」.
Conflict: p.9 wants candles, 20 and 75 in order; p.5 and p.7 buy right after price fell under the 75 SMA and the 20 SMA went under (p.5) / down to (p.7) it.

F = old signals with 20 above 75, 20 not falling (3 bars), pullback lows above the 75 SMA, not tangled (<=2 side changes in 36 bars). Removes 118 of 300 (20 below 75: 32, 20 falling: 83, low through 75: 69; overlapping).
entry_8 is removed (20 under 75, low through 75); by the 3-bar test its 20 SMA was NOT falling.

Basic, S1 (S2, S3, early exit, cluster: tables/rows_f.csv):
- old Y1: 142回 78勝64敗 54.9% +389pips +38,863円 週2.8回 最悪-139 (でたらめ平均+212, p=0.44)
- F Y1: 88回 54勝34敗 61.4% +711pips +71,053円 週1.7回 最悪-137 (でたらめ平均+281, p=0.24)
- removed Y1: 54回 24勝30敗 44.4% -322pips
- old Y2: 158回 80勝78敗 50.6% -1,448pips -144,795円 週3.0回 最悪-273 (でたらめ平均-697, p=0.82)
- F Y2: 94回 49勝45敗 52.1% -879pips -87,885円 週1.8回 最悪-273 (でたらめ平均-257, p=0.91)
- removed Y2: 64回 31勝33敗 48.4% -569pips
F loses money in year 2 with this stop; it is not better than random entries under the same conditions. In F's 24 cells, p<0.05 in 2 (chance: about 1), both cluster S2 year 1.
Pictures f_entry_1..8.png (seed 1022), AI's eye: none looks like p.7/p.8 in full (deep dip, then a very big candle). Closest: 4. Partly: 2 (big candle, but after a flat stretch) and 8 (trend, but tiny candle). 1, 3, 5, 6, 7 are flat around the 20 SMA with small candles.

## Reading G (closer to the drawings of slides 5/7/8; PREREG addendum; all rows tables/rows_g.csv)
Read from the pictures: 19 closes above the 20 SMA before the dip; trigger 16 (slide 7) and 18 (slide 5) bars after that run; trigger body 5.0x (slide 7) and 2.3x (slide 5) the median of the 20 candles before.
G = 75 rising, that trend leg, dip to the 20 SMA, one clear candle (k=2.3; 1.5 and 5.0 beside it) that starts at the lines and closes above both SMAs, not tangled.
Hand check of the drawings: slides 7 and 8 pass; slide 5 does NOT (its marked candle closes under the 75 SMA). Stricter k=5.0 is exactly slide 7's value.
- G S1 Y1: 57回 30勝27敗 52.6% -644pips -64,357円 週1.1回 最悪-215 (でたらめ平均-16, p=0.89)
- G S1 Y2: 50回 30勝20敗 60.0% +292pips +29,155円 週1.0回 最悪-273 (でたらめ平均-122, p=0.18)
- G S2 Y1: 57回 35勝22敗 61.4% +84pips / Y2: 50回 25勝25敗 50.0% -221pips
- G S1 early exit Y1: 24勝33敗 +226pips / Y2: 19勝31敗 +114pips (p=0.19, 0.10)
- k=1.5 S1: Y1 -1,092 / Y2 +297pips. k=5.0 S1: 9回 -686 / 15回 -111pips.
- No G cell (24) has p<0.05.
Pictures g_entry_1..8.png (seed 1023), AI's eye: trend leg + dip + rebound candle in 5 (1, 4, 5, 7, 8); 2, 3, 6 are flat at the top. None has slide 7's deep dip to the 75 SMA with a very big candle.

## Why G (S1) lost in year 1 — description only, no rule added
- Y1 / Y2: avg win 63.4 / 61.6, avg loss -94.2 / -77.9 pips; median stop 63.5 / 68.7; losses over 100 pips 10 (-1,504) / 4 (-624); without the 5 largest losses +241 / +1,007 (without the 5 largest wins -1,294 / -239).
- Four sells of one episode (2022-12-02..05) lost -711 pips, more than the whole year's -644.
- 27 Y1 losers (by eye): 9 stopped then reached the target within 48 bars; 8 late sells after a big fall; 5 bought with a sharp fall or lower high already on screen; 4 turned down after entry; 1 sideways.
- Losers' stops were wider than winners' in Y1 (93.7 vs 63.9 mean) but not in Y2 (67.9 vs 62.1). No before-entry difference found that holds in both years.
- Cards: docs/research/round102/g_loss_*.png, g_win_*.png (sheets g_loss_sheet1..5, g_win_sheet1..2); per card: tables/g_cards_y1.csv; code/loss.py, code/notes.py.

## Readings G1 / G2 (post-hoc, written after seeing the G losers; PREREG addendum; tables/rows_g12.csv)
- Slide 8 measured: the rally shoots THROUGH the 20 SMA up to the 75 SMA (18 bars), though the text says 「接触」. Trigger body 2.8x the median body; S1 on the drawing would be 3.9 median bodies from entry (G median 10.1; the four Dec 2-5 sells 14 to 25).
- The code counts a touch at any depth or speed (buy form low <= SMA20 + 0.25 ATR).
- G1 (one position at a time): S1 Y1 36回 19勝17敗 -89pips / Y2 35回 19勝16敗 -93pips (G: -644 / +292).
- G2a (+ pullback as drawn): Y1 11回 6勝5敗 -82pips / Y2 3回 2勝1敗 +100pips. No sells at all. Too few to judge.
- No G1/G2 all-trade cell (32) has p<0.05.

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
- 20 above 75 (slide 9 GO) vs slides 5 and 7: see Reading F.

## Result is bad: cause and next step
- Cause: not established. Observed: year 2 win rate is about 50% at 1:1, not above random entries in the same direction; sideways scenes pass the filter.
- Next step: the owner's answers to the pictures below, then one recount of this same method. No change of method, no stop/target tuning.

## Only the owner can decide (pictures)
1. slide 5:「この印の陽線は75の線(赤)の下で終わっています。ここで買いますか?(Gは買いません)」
2. g_entry_3.png:「上で横ばいになった後の陽線です。これは入る場面ですか?」
3. entry_2.png:「損切りはこの位置(押しの安値の少し下)でいいですか?」

## Read / not read
SOURCES.md. Read: both materials' pictures (15 + 12) and READINGs. Not read: the original videos; CORE.csv (a different method).

## Limits
- Fill is the next bar's open (v2.py waits one more minute). Overlapping positions all counted. Limit orders (slide 6 自動指値), stagnation condition, one-position-only: not computed.
- One week of 2023 (07-01..07-09) has no bars.
- Recheck: 150 random trades (rows without early exit, filter on) re-walked from raw minutes, 0 mismatches. Early exit, random draws and ai_fx trades were not independently rechecked. No separate reviewer has checked the code against the slides.

## Run (in code/)
python -B pics.py; python -B count.py; python -B count_ai.py pics; python -B count_ai.py; python -B summary.py; python -B f.py pics; python -B f.py count; python -B g.py pics; python -B g.py count; python -B loss.py; python -B notes.py; python -B g12.py pics; python -B g12.py count
