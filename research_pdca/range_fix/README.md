# range_fix: what is a range (箱)? recognition and pictures only; no trade outcomes; study_gate not passed
USDJPY bid 2022-02-11..2024-01-31. Holdout / old files not opened. scene4 / royal_sma untouched (imported read-only).
Nothing is owner-approved. No separate checker. The recogniser sees: turns, ceiling, floor, closes.
It does not see: slope inside the tolerance, lines, news, or whether a person would call it one block.
Run (code/): `run.py` (10 s), `case.py` (needs rs_*.pkl in SCENE_TMP), `pics.py`. Pictures: `docs/research/round107/`.

## 1. The old box (scene4)
- Made (`scene4/code/scene.py:56-67`, `DEEP=0.8` line 5): take the LAST ONE big leg in the current direction; if price gives back
  80% of it and every close since its end stayed between its two ends, those two ends become a box.
- Ends at the first close beyond an end (`scene.py:46-51`); direction = that side (`:52-55`, `:82-85`).
- Drawn from the START of that leg (`:64-65`, `draw.py:80-83`), although it is known only when the give-back happens.
- Why trends and Vs: one leg + most of it back IS a V. No second turn is ever asked for. The leg may be a long rising
  staircase (no 3 ATR pullback inside). Example: 2023-06-16..07-12 is drawn over 4 weeks but was known only from 07-11.

## 2. What the sources say (none defines the shape)
- owner_10steps line 40: 「レンジ」 (one item under 「ダウ理論で相場構造を見る」). CORE K13: range from HH/HL/LH/LL on each frame.
- LEDGER L0140, OLD APP TEXT, not the owner: 「もみ合い (HH/HL と LH/LL が混在)。方向性が確定していません。」
- Owner (second-hand, LEDGER L0167; also CORE K22): 「斜めの線引ければどこがレンジでどこがサポートかもわかるのに」
- Owner M301/M303: 「レンジもわからないのにどうやっては入れるの？」「レンジというか線引いてそこから跳ね返るかとかの話ね」
- Higher-frame range (CORE K11, doctrine_v7 L208 「上位足がレンジ → トレード見送り」, L264 「d1がレンジで h4が一方向」なら進む);
  owner_decisions Q3: follow H4.
- CORE K45 / doctrine L155, L476 / masterclass_technical p12, p14: 「RSIの逆張りが真価を発揮するのは、明確なボックス・レンジ相場のみ。」
- doctrine L532: 「買い勢力が減って売りと一致 = レートが横ばい = 水平線が生まれる原点。」
- sma_1h reading (a different method, do not mix): 「75 SMA が横ばい、ローソク足と 20・75 が絡み合い交錯」; 「20 SMA 付近で小さなレンジ(もみ合い)」.
- Design report (drive PDF): 「今の値位置はレンジ上端か中腹か」.
- M313: the owner was asked whether 2023-03-01..08 is one sideways block; the question was not understood. No answer.
- Not defined anywhere: number of turns, flatness, height, end rule -> ASSUMPTIONS.csv. Rules: RULES.csv.

## 3. Counts (`tables/counts.csv`; share of bars: known = after the system knew / drawn = the whole rectangle)
| | boxes D / H4 | H4 known / drawn % | H4 median bars known / drawn | D known / drawn % |
|---|---|---|---|---|
| old | 3 / 22 | 12.7 / 33.2 | 11.5 / 38 | 8.1 / 33.5 |
| new 2+2 (main) | 2 / 22 | 9.6 / 38.3 | 7 / 39.5 | 2.6 / 8.9 |
| new 2+1 | 8 / 42 | 25.5 / 64.4 | 12 / 36 | 24.8 / 64.8 |
| 2+2, tol 0.5 ATR | 1 / 6 | 1.7 / 8.2 | 6.5 / 33.5 | 0.8 / 3.9 |
| 2+2, tol 25% height | 3 / 24 | 21.8 / 56.2 | 23.5 / 74 | 10 / 39 |
| 2+2, height 2 ATR | 2 / 23 | 9.3 / 35.4 | 7 / 31 | 2.6 / 8.9 |
| 2+2, end needs next bar | 2 / 21 | 14.2 / 42 | 13 / 62 | 3.3 / 9.6 |
- The result swings widely with the tolerance (6 to 24 H4 boxes). The owner's eye has to fix it.
- 2+1 lets Vs and double tops in by construction. Not recommended.
- Old boxes under the 2+2 test (`tables/old_boxes.csv`): 2 of 25 pass. Fail: V 10 (H4 9, D 1), trend 1 (H4),
  other = edges not flat / too few edge turns 12 (H4 10, D 2). "V / trend / other" = 2 / 1 / 3+ legs of half the box height.
  Under 2+1: 14 of 25 pass.
- Cut test (main, D and H4, 3 cut points): identical boxes. The copied direction code reproduces scene4 bar for bar.

## 4. Eye check (AI's eye, not the owner's). Samples: seed 107, pooled D+H4 (`tables/picture_sample.csv`)
Old: 1 V; 2 V; 3 V (then sideways); 4 range, sagging; 5 unclear (wide down-up-down); 6 range; 7 inverted V (rise, fall);
8 V; 9 V; 10 V; 11 V; 12 range. -> range 3 of 12, unclear 1, V 8.
(Old 6: the test says fail, the eye says range; the new recogniser does box it, from an earlier left edge = new 8.)
New: 1 unclear (rising, with a pause); 2 range; 3 unclear (range after a spike; floor set by the spike, box too tall);
4 range, sagging; 5 range; 6 unclear (saucer: down and back up); 7 range (small pause in a rise); 8 range; 9 range;
10 inverted V; 11 range (wide swings); 12 range. -> honestly a range: 8 of 12; unclear 3; V 1.
Still missed on the strips (seen by eye): H4 about 2022-04-29..05-11 (129-131.5), 2022-07-15..07-21 (137.5-139),
2023-04-17..04-27 (133-135), 2023-10-16..10-26 (narrow, under 3 ATR); daily sideways spells in 2023 (e.g. Feb-May 130-137).
Late: a box is known only at the green line, often after half or more of it. Daily finds only 2 boxes in two years.

## 5. Downstream if main replaced old (`tables/direction_changes.csv`; NOT implemented, no outcomes)
- Direction differs: daily 103 of 508 bars, H4 685 of 3040 (bars include warm-up).
- H4 bars whose class pair changes: 750 of 3040. a-buy 916 -> 619, a-sell 41 -> 22, b-buy 228 -> 314, b-sell 139 -> 210,
  neither 1716 -> 1875.
- Daily flat 97 -> 126 bars; of the new 126, 113 are flat from mixed highs/lows (V1), not from a box. So class (b)
  "daily range" is mostly NOT a box; this fix does not change that definition (A9).
- 2022-08-11 10:15 (JST): old D up / H4 up -> buy (class a). Main: H4 flat (the V of 7/29-8/5 is no longer a box, so no
  "breakout up") -> royal_sma's own qualify() drops the buy (`tables/case_20220811_entry.csv`; class c also not met).
  Same for every 2+2 row. Under 2+1 the buy stays, as class b (D flat, H4 up).
