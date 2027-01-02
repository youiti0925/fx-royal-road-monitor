# Stop-loss study (experiment, not a study of record)

USDJPY, entries 2022-02-11..2024-01-31, data to 2024-01-31 only. `study_gate.py` not passed (M230/M243 permission).
Plan: `PLAN.md`. Entry lists match the earlier ones exactly (58/58, 732/732, 137/137).

## Answer
- **Wick-outs are rare.** 1,112 current-stop losers: 43 (3.9%) reached the list target within 2x usual holding time
  (random entries, same distances: 9.5%). Within 5x: about 15%.
- **Place does not matter beyond width.** Current stop vs shuffled widths: no cell of 12 (ladder x year) below p = 0.05.
- **No placement is shown to beat random.** 66 cells (11 placements x 6 ladders): 16 beat the random mean in both
  years; luck gives 15.6 (95% point 30). Above the random 95% point in both years: 0.
- Closest: higher-frame push low/high (`htf`), H1>M5: +1975 / +1455 pips vs random +1032 / -35 (p .13 / .02);
  H4>M15: +2141 / +2183 vs +1274 / -16 (p .16 / .01). But stop 60-140 pips, reward below 2x risk in 73-81% of
  trades (breaks K56), held 10-35 h, and it loses badly on M15>M1 and M5>M1. One of 66; not evidence.
- Code flaw: a short's stop is computed on bid but triggered on ask: 107 of 372 short stop-outs fired while the bid
  high of that minute was still under the stop. Adding the spread (`askfix`, added after seeing) changes little.

## 1. Current stop (`scan.py` `shape_row` / `Lines.run` / `row`)
`stop = stop_ref - 0.5 x ATR14(entry frame, signal bar)` (sell mirrored); touch (wick) triggers it.
stop_ref: inverse H&S = right shoulder low; double bottom = lower of the two bottoms; line = min(pullback low, line).

| ladder | n | stop pips (25/50/75%) | ATR (median) | of pattern height (median) | target / stop (median) |
|---|---:|---|---:|---:|---:|
| H4>M15 | 81 | 17.8 / 24.0 / 32.2 | 2.5 | 0.57 | 3.9 |
| H1>M15 | 29 | 17.5 / 23.8 / 30.7 | 2.0 | 0.45 | 3.1 |
| H1>M5 | 164 | 9.9 / 14.3 / 19.9 | 2.6 | 0.54 | 3.6 |
| M15>M5 | 47 | 7.6 / 13.2 / 16.6 | 1.9 | 0.62 | 2.7 |
| M15>M1 | 701 | 4.4 / 6.4 / 9.5 | 2.9 | 0.58 | 3.5 |
| M5>M1 | 423 | 3.1 / 5.0 / 7.7 | 2.3 | 0.57 | 3.1 |

What it sits behind (counts per ladder): `tables/where.csv`; mostly the right shoulder.

### Material sentences (`docs/doctrine_v7.md`)
- 213 「損切りは『自分の想定した相場の根拠が完全に崩れる位置』に置く」
- 216 ダウ「直近押し安値(または戻り高値)の少し外側」; 217 三尊「右肩の山(または谷)の少し外側」
- 218 トレンドライン「ラインの明確な外側 (ATR×0.5以上の距離)」; 219 水平線「水平線を実体で抜けた位置の外側」
- 220 フィボ「78.6% を実体で抜けた外側」; 222 「rr_minimum: 2.0」
- 224 「抜けた時点で根拠崩壊 = 即損切り。粘らない」; 236 「明確な損切りポイント…が存在するか?」
- 344, 500 the same entry-method list (ダウ / 三尊 / トレンドライン / 水平線; 500 adds RR最低2.0)
- 376 「SLは右肩の山の少し上」; 380 逆三尊 symmetrical; 728 example 「stop: 1.0975(78.6% 外側)」
- related (where others' stops sit, not ours): 312, 520

### Differences
1. Inverse H&S: matches. "少し" = 0.5 ATR is the owner's (M164); which frame's ATR is an AI assumption.
2. Double bottom: no doctrine sentence; lower of two bottoms follows M164 (山・谷).
3. Horizontal line: doctrine says beyond a **body** break of the line; code uses the retest **wick** low (or the
   line) minus 0.5 ATR, triggered by touch.
4. Dow push-low stop (216): never used (no entry is classed as a Dow entry).
5. Trendline (218): no such entries here. 78.6% (220): not used.
6. Short stops ignore the spread (not in the material either way).
7. RR >= 2 (222): matches (entries filtered with this stop).

## 2. Stopped, then target (`tables/wick.csv`)
| ladder | losers | reached target within 2H | 2H after the stop | 5H |
|---|---:|---:|---:|---:|
| H4>M15 | 61 | 4 (7%) | 10% | 21% |
| H1>M15 | 23 | 4 (17%) | 26% | 43% |
| H1>M5 | 124 | 5 (4%) | 6% | 17% |
| M15>M5 | 29 | 3 (10%) | 17% | 24% |
| M15>M1 | 560 | 13 (2%) | 5% | 13% |
| M5>M1 | 315 | 14 (4%) | 8% | 14% |

H (usual holding, minutes): 452, 397, 151, 88, 31, 20. Overshoot of the 43: quartiles 2.1 / 4.7 / 12.2 pips,
90% 25.8; 23 of 43 are 5 pips or less.

## 3. Excursion with no stop, limit 5H (`tables/mae.csv`: pips, ATR, height; 50/75/90/95%)
Eventual list-target winners, adverse pips median / 90%: H4>M15 25 / 52; H1>M15 31 / 67; H1>M5 9 / 38;
M15>M5 7 / 21; M15>M1 5 / 15; M5>M1 2 / 13. The current stop keeps only 17-70% of them (random: about the same,
slightly fewer on the small ladders).

All ladders summed (overlapping moves counted several times; real / random mean pips):
| placement | median stop pips | win y1 / y2 | total y1 | total y2 | random y1 | random y2 |
|---|---:|---|---:|---:|---:|---:|
| cur | 14 | 25 / 21% | +366 | -200 | +1362 | -187 |
| head | 19 | 32 / 28% | +121 | -139 | +1880 | -77 |
| htf | 45 | 51 / 44% | +3315 | +1180 | +3124 | -408 |
| fib786 | 28 | 43 / 39% | +1805 | -100 | +2578 | -297 |
| neck1 | 11 | 19 / 17% | -103 | -253 | +1125 | -207 |
| neck15 | 14 | 24 / 20% | +621 | -520 | +1340 | -198 |
| neck2 | 17 | 27 / 24% | +586 | -248 | +1524 | -161 |
| buf05 | 17 | 28 / 24% | -29 | -749 | +1563 | -158 |
| buf1 | 21 | 31 / 27% | +263 | -1234 | +1753 | -132 |
| close (body break) | 11 | 25 / 22% | -400 | -388 | +1282 | -415 |
| askfix (added later) | 14 | 25 / 21% | +265 | -74 | +1353 | -178 |

(n = 790 year 1, 655 year 2. "median stop pips" is the median over ladder medians.) Per ladder and year with
expectancy, win rate, saved share and random: `tables/alternatives.csv`. `neck*` are ATR-only widths (K54: not the
method). `fib786` falls back to the current stop in 262 of 1,445.

## 4. Pictures (`docs/research/round78/`, seed 85, all 12 opened; `tables/pictures.csv`)
- went1: short, stopped, ran 58 pips further, target hit only by the 2022-12-20 BoJ crash. Luck.
- went2: one spike 9 pips through the stop, then straight to target. A true wick.
- went3: slid 3 pips through, hovered hours, spiked to target.
- went4: ran 32 pips through, later fell to target. Not a wick.
- went5, went6: 3.5 / 4.7 pip dips for two candles, then target. Wicks.
- plain1: price went on about 80 pips past the stop; the stop saved money.
- plain2: held 4 h, then broke down and stayed weak.
- plain3: stopped at once, fell 25 pips more, later spiked but short of the target.
- plain4: stopped in 4 bars, then drifted above the stop for hours.
- plain5: stopped at a wick low after 20 h, bounced to entry, fell again.
- plain6: reversed at once, 20 pips more, later recovered; target far away.
- On every picture the neck / buffer lines sit within a few pips of each other, inside one or two candles' range.

## Limits
Two years, one pair, unapproved entry lists. Ladders overlap. Random entries match side, D+4h, year and distances,
not time of day or news filters. Read: CLAUDE.md, LESSONS.md, owner_decisions M230-M245, the two READMEs, scan.py,
doctrine lines above, CORE.csv stop rows. Not read: the slide transcriptions. No data after 2024-01-31 was used.
`code/` computes outcomes without `study_gate.require()`, so the repo's gate test will flag it (not run, not changed).

Run: `code/build.py` (twice, lists to scratchpad), `gcc -O3 -shared -fPIC code/sim.c`, `levels.py`, `analyze.py`,
`pics.py` (scratchpad path is in `code/lib.py`).
