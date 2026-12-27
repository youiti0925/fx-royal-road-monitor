# SMC (スマートマネー) — experiment, NOT a verification (`study_gate.py` not passed; owner approved nothing)

**Result: 0 of 161 cell-years with trades beat random entries at p ≤ 0.05 (about 8 expected by luck alone). No edge was found in this reading.**
- Cell-years with ≥20 trades: 48. Pips > 0: 10. p ≤ 0.05: 0 (about 2 expected by luck).
- Cells with ≥20 trades in BOTH years: 18. Positive in both: 1 — a **weak**-zone row (H1>M5, T-a: 25 trades 12W13L +48.9 pips p 0.17; 24 trades 12W12L +246.2 pips p 0.26). Opposite to the deck's claim; not evidence.
- Target a: win 49% / 52% (year 1 / 2). Target b: 26% / 26%. Both lose in total (cells summed; they share trades).
- What the program looks at: swings (3 bars), BOS/CHoCH, box + gap, two-touch lines and hunts, higher-frame direction. What it does not look at: news, time of day, lines/shapes from the owner's other material, anything the video may show beyond the 12 pages.
- Frequency against the owner's targets (big ≈1/week, small several/day): D pairs at most 0.43/week; H4>M15 up to 0.6/week; H1>M5 up to 2.4/week = 0.5/day. **The small-wave target is not met.**

## Headline rows (10,000 units, 1 pip = 100 yen; all rows: `tables/results.md`)
**Full sniper, page-8 order, H1>M5, with CHoCH, target a**
- Y1: 42 trades, 20W 22L, 47.6% (needs 69.8%), −85.6 pips, −8,560 yen, worst −27.7, max DD 106, 0.83/week, 0.17/day. p 0.39
- Y2: 34 trades, 21W 13L, 61.8% (needs 69.2%), −26.2 pips, −2,620 yen, worst −16.7, max DD 54, 0.65/week, 0.13/day. p 0.47

**Same, target b**
- Y1: 59, 11W 48L, 18.6% (needs 21.1%), −180.8 pips, −18,080 yen, worst −27.7, max DD 294, 1.16/week. p 0.62
- Y2: 67, 12W 55L, 17.9% (needs 24.1%), −431.3 pips, −43,130 yen, worst −104.6, max DD 431, 1.28/week. p 0.83

**Full sniper, page-9 order (higher-frame box), H4>M15, with CHoCH** — very few trades
- target a: Y1 3W 0L +51.7 pips (p 0.31); Y2 4W 2L +108.6 pips (p 0.23). 0.06–0.12/week.
- target b: Y1 1W 3L −230.4 pips; Y2 4W 5L +130.2 pips.

**Box return only, H1>M5, no CHoCH, target b**
- Y1: 93, 27W 66L, 29.0%, +265.3 pips, +26,530 yen, max DD 518, p 0.075. Y2: 127, 28W 99L, 22.0%, −1,095.3 pips, −109,530 yen, max DD 1,139, p 0.89.

## The deck's claims measured directly (no direction filter, no costs)
- **Strong holds, weak breaks (page 5): not seen.** First return to the box, equal distance up/down: strong held 263/540 = 48.7%, weak 98/203 = 48.3% (`tables/zone_hold.csv`; H4 weak 13/44, small sample).
- **Stop hunt then reversal (page 2): not seen.** Moves 2×ATR away from the line first: after a hunt 47.3% (5,507), plain touch 47.3% (2,988), plain break 48.5%; random lines 49.4–50.4%. Same at 4×ATR (`tables/grab_claim.csv`).

## Pictures (`docs/research/round104/`): `scene_1..8.png` (random, seed 104), `weak_1..4.png`
Do they look like pages 5–8? **The parts and their order yes; the look only partly.**
- Box and FVG sit one on top of the other. They do not overlap as page 8 draws them: by page 6 + page 7, one candle's box top IS the gap's bottom.
- Many hunts are a few pips of noise in a flat range (scene_1, 4, 6), not the sharp break of page 2/8.
- The page-8 scenes are not required to be at the higher-frame box; picture ① only gives the direction.
- Target a is already passed at entry in 5 of 8 scenes. Target b is sometimes very far (scene_6: 156 pips against an 8-pip stop).
- Weak levels match page 5's shape, but some are already taken by the time the program knows them (weak_3): a swing needs 3 later bars.

## Where an assumption decides the result (`ASSUMPTIONS.csv`)
- Target (not in the deck): win rate ~50% (a) or ~26% (b).
- Order (p8 picture or p9 steps): H4>M15 full sniper has 5–14 trades a year in p9, 7–23 in p8, with different signs in places.
- "Overlap": another candle's gap over the box gives only 1–22 trades a year.
- Frame pair: daily has 0–3 box trades a year.
- Momentum size, swing size, line tolerance, hunt depth: **one value each was run; their effect is unknown.** They were not tuned.
- Page 7's "FVG alone when price does not reach the box" was not implemented.

## Only the owner can decide (one picture each)
1. scene_3: 四角とFVGは重ならず、上下に並びます。「すき間を通って四角まで戻ったら入る」でいいですか?
2. scene_6: この数 pips の抜けは「ストップ狩り」ですか? 違うなら、どれくらい抜けたら狩りですか?
3. scene_4: 利確はどちらですか — a(抜いた山谷、近い・もう超えていることが多い)か b(向こうの箱、遠い・勝率 2〜3 割)? 耐えられる勝率は何%ですか?
4. scene_5: ストップ狩りは、上の足の四角の中で起きないとだめですか(9 ページ)、どこでもいいですか(8 ページの絵)?

## Read / not read
- Read: all 12 page pictures and `smc/READING.md`; `ai_fx/READING.md` (not its pictures); CLAUDE.md, LESSONS.md.
- Not seen: the original video. CORE.csv not used. Pages 11–12 invitation not followed.

## Checks and limits
- Years used many times before; data < 2024-02-01 only. Daily structure starts almost cold (data begins 2022-01-02).
- Data cut at 3 dates: entries, stops, targets before the cut unchanged (`code/truncate_check.py`, 0 differences).
- Two fixes after the first outcome run (a look-ahead in the weak list; exact-touch ties), written at the end of PREREG.md.
- Not checked by a second person.

Run: `code/count.py`, `pictures.py`, `run.py`, `claims.py`, `summ.py`, `lines_md.py`.
