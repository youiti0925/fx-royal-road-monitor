# scene4: fixes F1-F6 to the scene3 reading (recognition and pictures only; no trade outcomes; study_gate not passed)

Data: USDJPY bid 2022-02-11..2024-01-31. Holdout / old files not opened. Nothing is owner-approved.
Run order (in code/, `SCENE_TMP`=scratch): `run.py {old,new} {D,H4,H1,M15}` (M15 takes a few minutes), `counts.py`,
`lines_fix.py`, `waves_pics.py`, `cards.py`, `trunc.py` (cut test H4>M15 and H1>M5: 0 differences).
Pictures: `docs/research/round101/`. Tables: `tables/`. "before" = scene3 rule.

## F1 touch (enter points; D / H4 / H1 / M15 waves)
- before: 44 / 250 / 993 / 3140, of which never reached the line 42 / 207 / 784 / 2147 (median short 60 / 18 / 8 / 3 pips).
- after:  30 / 193 / 746 / 2659, not exactly reached 13 / 99 / 383 / 1426 (median short 5 / 4 / 2 / 2 pips, all within 0.5 ATR of the reaction frame).
- of the after enter points, those that exactly reached: 17 / 94 / 363 / 1233 (a subset count, not a re-run with zero width).
- NOT fixed: the line history (bounce / pass marks) still counts with the wave-frame width.

## F2 classes, after F1 (D / H4 / H1 / M15)
- a 4/61/156/424, b 0/25/53/191, c 1/4/10/30, no entry 25/103/527/2014 (daily or H4 opposite: 18/81/360/1306).
- Card-05 type (sell against daily and H4 up with no fresh turn) is now "no entry".
- c includes entries against both D and H4 on a 15m/1h turn. No source says that is allowed.

## F3 history counter (round98 lines_h4_1, same three dates): `lines_h4_1_old_vs_fixed.png`
- 2023-03-17: no drawn line changes.
- 2023-08-11: 142.93 passes 3 -> 4. Others unchanged.
- 2022-06-08: 130.21 bounce 2 / pass 4 / flip 1 -> 1 / 5 / 2 and leaves the top 3; 130.24 (1/5/2) enters. Others unchanged.
- The old picture was reproduced exactly (asserted). Other round98 sheets not redrawn.

## F4 waves (pictures `waves_*_v123.png`; detection still V2; V3 not adopted)
- Daily: V3 is better: it keeps the Aug 2022..Jan 2023 rise and fall as two legs (V2 puts them in one box).
  All three are wrong in Nov-Dec 2022: V1/V3 say "up" into January while price falls 152 -> 130; V2 says "up", then "range".
- H4 2023-03: V3 boxes 3/1-3/7 as a whole (V2 starts mid-way); both still show two stacked boxes where the eye sees one block.
- H4 2022-06: V2 = V3; both better than V1 ("range" during a clear rise).
- H4 2023-08: V2 and V3 close; V3's box starts 8/18 and holds the whole sideways piece; V1 flips to "down"/"range".
- Share up/down/range D: V1 55/7/22, V2 60/5/19, V3 65/5/14. H4: V1 39/21/37, V2 47/23/28, V3 51/22/25.

## F5 per week, big / small (103 weeks, both years pooled). Owner target: big about 1, small several a DAY
| filter | before | after F1 |
|---|---|---|
| all enter points | 2.80 / 36.6 | 2.14 / 30.4 |
| class a/b/c | 1.26 / 9.1 | 0.91 / 7.6 |
| >=2 of 3 grounds | 0.49 / 8.6 | 0.48 / 7.3 |
| 3 of 3 | 0.01 / 0.14 | 0 / 0.11 |
| K56 (reward >= 2x) | 1.25 / 19.4 | 1.52 / 19.3 |
| K50 five questions | 0.58 / 3.5 | 0.33 / 2.8 |
| no major daily wall | 1.79 / 33.4 | 1.39 / 27.9 |
| with all | 0.05 / 0.39 | 0.07 / 0.43 |
| with all, 3 of 3 | 0 / 0.03 | 0 / 0.03 |
- Other readings (after F1): wall = any higher-frame swing -> with all 0.03 / 0.09; K56 with a reaction-ATR stop -> 0.07 / 0.52.
- With all filters neither target is met (big 7 in two years; small about 0.4 a week).
- Weak spots of the grounds: "flipped line" is yes for most entries (M15 2219/2659; any old flip in 300 bars counts), so it
  separates little; shapes are rare (114 of 3628); 3 of 3 almost never happens. K50 question 5 (named candle) removes about half.
- Full tables: `tables/f5_counts.csv`, `f2_f5_by_frame.csv`, `entries_new.csv`.

## F6 timing candidates (owner has not chosen), share of enter points where each fires within touch..+16 bars
- D: A 13%, B 3%, C 80%. H4: A 10, B 11, C 83. H1: A 8, B 11, C 82. M15: A 16, B 11, C 78.
- Most first firings come AFTER the current entry bar (e.g. H4: C 151 of 160). `tables/f6_timing.csv`.

## Cards
`card_00_now.png` (no entry: daily up, H4 down) and `card_01..12` (seed 101; 4 a-big, 4 a-small, 2 b, 2 c, drawn from enter
points of that class, NOT filtered by grounds / K56 / wall). The lower picture ends at the entry bar.
Only card 05 passes "with all". List: `tables/cards.csv`.

## The system sees / does not see
Sees: big/small waves, box, D/H4/wave direction, structure break, horizontal and slanted lines with history, double top/bottom,
head-and-shoulders, flag, flat triangle (only near an entry), Fibonacci, round numbers, candle names, SMA 20/75, cycle
(shown only), three grounds, stop/target, major daily level ahead, timing A/B/C (shown only).
Does not see: news and officials' words, rates / currency strength (K01), wedge, symmetrical triangle, channel, inside bar,
RSI/Bollinger, patterns on the wave frame, ATR-size test of the confirming candle (K42), orders, spread.

## Read / not read
Read: CLAUDE.md, LESSONS (incl. 8), CORE K08 K10 K11 K13 K14 K19 K24 K31 K40-K45 K50 K51 K56 K57, owner_decisions M162-M164,
M210-M213, M257-M258, M313, M316 (extracts), msa_timing report (top part) and code, scene3, round98/99 pictures named in the task.
Not read: owner slides and images, full owner_messages.txt, other CORE rows.
