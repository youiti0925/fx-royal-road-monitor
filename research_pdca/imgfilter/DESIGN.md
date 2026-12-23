# Image filter study: detector B proposes, a blind image reader rejects fakes

Fixed on 2026-12-23, before any image is made or read. Nothing below may be changed after the first image is read.

Goal: find out whether a blind chart reader can remove detector B's false proposals of reversal patterns
(double top / bottom, head and shoulders / inverse) and whether its score says anything about the later result of
neckline-retest entries.

Known starting point (research_pdca/wave2/out): B fires on 69% of random walks and 58-89% of hard negatives;
B retest entries (R1.0 target, all three timeframes) gave about +0.05R in 2022-23 and about -0.03R in 2024-25H1.

## 0. Rules

- Data: only `data/ohlc/fxcm_m1/` through the existing loader (`w2data.load_m1`, lock closed), cut to
  `< 2025-07-01` before use. Never open `fxcm_m1_old`, `fxcm_m1_holdout`, 2026 files, or the LATE split.
- Write only under `research_pdca/imgfilter/`. wave2 code is imported, never edited. `W2_CACHE` is set to
  `imgfilter/cache/` (TEST event pickles may be read from `wave2/out/cache/`, read-only).
- One process. No `multiprocessing.Pool`.
- Detector: `det_geo.detect(b, ws)` with the frozen `PARAMS` (FREEZE.json), levels 0-2, output list "B" only
  (not NEAR, not LOOSE). Reversal families only (`events.REVERSAL`).
- Seeds: `SEED_P1 = 2026122301`, `SEED_P2 = 2026122302`, `SEED_NAMES = 2026122303`, `SEED_BOOT = 2026122304`.

## 1. File layout

```
research_pdca/imgfilter/
  DESIGN.md            this file
  RUBRIC.md            the only text the reader gets (section 5, copied verbatim)
  render.py            one drawing function used by both parts
  make_part1.py        100 synthetic candidates  -> img/, key/
  make_part2.py        120 real candidates       -> img/, key/   (no trade simulation here)
  score.py             runs only after answers exist; simulates Part 2 trades, writes out/
  img/c001.png ... c220.png      both parts mixed, names from one seeded permutation
  key/key.csv          image -> part, class, origin and all identifying fields
  key/answers.sha256   hash of the answers file, written by score.py before it opens any outcome
  answers/answers.jsonl          the reader's output
  out/part1.json, out/part2.json, out/part2_trades.csv, out/REPORT.md
  cache/               event pickles for 2022-23
```

Names: all 220 items are put in one list, permuted with `SEED_NAMES`, and named `c001`..`c220` in that order.
Images are written in name order. PNG files carry no text metadata. Nothing in `img/` or `RUBRIC.md` tells which
part an image belongs to.

`key/key.csv` columns: image, part (1/2), cls (true/false, Part 1 only), origin (pos / random_walk / shuffled /
N1..N6 / real), family, side, gen_seed, noise, W, at_planted_place, pair, tf, level, eid, block, first_part_i,
i_decision, t_decision_utc, stop, target, atr, width, quality, parts (json), k_agg, n_bars_shown.

## 2. Image format (same function for both parts)

- 1200 x 800 px (figsize 12 x 8, dpi 100), white background, candles green up / red down.
- Window: `left = max(0, first_part_i - ctx)` with `ctx = clip(round(1.5 * width), 30, 300)`;
  `right = i_decision` (inclusive). No bar after the decision bar is ever passed to the drawing function
  (the function receives `b.cut(left, right + 1)`, not the full series).
- Large candles: at most 180 candles are drawn. If the window has more than 180 bars, bars are merged in groups
  of `k_agg = ceil(n / 180)` counted from the right edge, so the decision bar closes the last group
  (open = first, high = max, low = min, close = last; a short group at the left edge is dropped).
  Each candle slot is then >= 6 px, body >= 4 px, wick 1.5 px.
- Vertical range: window low to window high plus 5% padding. Three empty slots at the right edge.
- No title, no axis numbers, no dates, no pair, no timeframe, no price scale. Four unlabelled light grey
  horizontal guide lines at 20/40/60/80% of the height.
- B's proposal is marked, without naming the family: a small blue triangle just outside the high/low of each
  proposed turning point with a letter A, B, C (D, E) in time order, and the proposed neckline as a thin black
  dashed line from the first point to the right edge. No stop, no target, no skeleton line across the candles.
- Decision bar: Part 1 = B's neckline-break bar (`t_broken`); Part 2 = B's retest-confirmation bar (`t_retest`),
  the bar on whose close the E2 entry is decided. (The synthetic generator has no retest leg, so Part 1 cannot
  end at a retest. In Part 2 the extra bars between break and retest are at the right; the rubric scores the
  marked structure only.)

## 3. Part 1: known answers (100 images, 50 true + 50 false, every one a B proposal)

Series come from `bench_gen.make` / `bench_gen.make_control` with fresh seeds `SEED_P1 * 1000 + k`,
k = 0, 1, 2, ... (not the seeds of the earlier benchmark). Seeds are tried in order until every quota is full
(cap 20,000 series; the number tried per cell is logged). One image per series. A candidate must be a B event
with `t_forming >= WARM`, a reversal family, and `t_broken` not None.

True (50): `("pos", family, noise, W)`; the candidate is the earliest B event with the key's family that is at
the planted place (`events.same_place` with the key parts and width).
Quota: 4 families x noise (0.5, 1.0, 1.5) = 12 cells x 4 = 48, plus one extra double_top and one extra
head_and_shoulders at noise 1.0. W is drawn from (30, 60, 120) by the series seed (240 is beyond B's width limit).

False (50), label by origin:
- 13 `random_walk`, 13 `shuffled` (shuffled real 2022-23 H1 bar shapes): any qualifying B event.
- 24 hard negatives: 4 each of N1..N6, family rotating over the four reversal families, noise rotating over
  (0.5, 1.0, 1.5), W from (30, 60, 120): any qualifying B event; `at_planted_place` is recorded.
- If a series has several qualifying events, one is picked with the series seed, never by quality.

Decision rule: **keep if score >= 60**, else reject. Same threshold in Part 2. Missing or malformed answer:
counted as an error in Part 1 (true -> rejected, false -> kept).

**Pass gate (all three must hold):**
1. keeps at least 40 of 50 true (>= 80%);
2. rejects at least 35 of 50 false (>= 70%);
3. rejects at least 15 of the 24 hard negatives (>= 62.5%). These share the generator's candle texture with the
   true images, so this line shows the reader is judging shape and not "does it look synthetic".

Also reported, not gating: rejection by origin (random_walk / shuffled / each N type), keep rate by family and
noise, AUC of the score, and the AUC of B's own `quality` number on the same 100. If B's quality separates as
well as the reader, the image adds nothing a number could not give, and that is said in the report.

What Part 1 can show: 40/50 has a 95% interval of about 66-90%, 35/50 about 55-82%. A reader whose score ignores
the class cannot pass (keeping 80% and rejecting 70% at once is impossible without information).
Limit: "false" means "B fired where no pattern was planted". A random walk that satisfies all of B's geometry can
look like a real pattern; if the gate fails, that may be why, and the conclusion is then "an image reader cannot
clean B's proposals", not "the reader was careless". No second attempt, no rubric change, no threshold change.

## 4. Part 2: real candidates (120 images)

Population: for each of the 5 pairs and tf in (H1, M15, H4): B events (as in `trade.events_for`, TRAIN and TEST
runs), reversal families, `events.dedupe` applied per pair and tf, `t_retest` not None, finite stop and target,
E2 signal close time (`b.t[t_retest] + tf seconds`) in [2022-01-01, 2025-07-01). About 800 before dedupe.

Sampling (make_part2.py reads no price after the decision bar and runs no simulation):
- 6 time blocks of 7 months: 2022-01..07, 2022-08..2023-02, 2023-03..09, 2023-10..2024-04, 2024-05..11,
  2024-12..2025-06. Cells = 6 blocks x 5 pairs = 30, **4 per cell = 120**.
- Inside a cell, candidates are permuted with `default_rng([SEED_P2, block, pair_index])` and taken in order.
  A draw is skipped if its span [first part time, decision time] overlaps an already chosen item of the same pair
  (any timeframe). A cell with fewer than 4 is filled from the same block's other pairs in the same seeded order.
- Timeframe, family, direction and quality are left to chance and reported. The result is never looked at.

Outcome (score.py, only after `answers.jsonl` has 220 valid lines and its hash is written): the E2 entry of
`trade.py` simulated with `sim.simulate`, cost 0.3 pips, deadline 3 x width. Primary R = target R1.0; secondary
R1.5. A signal the simulator skips (no fill, beyond stop, after deadline) is dropped and counted.

Reported:
- accepted (score >= 60) versus rejected: n, win rate with Wilson 95% interval, mean R, and the difference of
  mean R with a 95% bootstrap interval (10,000 resamples of pair x ISO-week clusters, `SEED_BOOT`);
- Spearman rank correlation of score with R, same bootstrap interval;
- mean R and win rate by score third; the same three lines for B's `quality` instead of the score;
- descriptive only: 2022-23 versus 2024-25H1, by timeframe, by family.

Verdict words, fixed now:
- SUPPORTED: accepted minus rejected > 0 and its 95% interval excludes 0.
- DIRECTIONAL: difference >= +0.15R and Spearman > 0, interval includes 0. Means "worth a larger test", not more.
- NO SIGN: anything else. If either group has fewer than 20 trades, the group comparison is INCONCLUSIVE and only
  the rank correlation is reported.

What 120 can and cannot prove: R at a 1.0 target is close to +1 or -1, so with about 60 per group the standard
error of the difference is about 0.18R. Only a gap of roughly 0.36R or more can be told from zero; the interval
of the rank correlation is about +/-0.18. The study can show a large effect or the absence of one. It cannot
confirm a modest edge (0.1R), cannot show future profit, and is not a holdout: 2022-25H1 aggregate results of B
are already known. A SUPPORTED or DIRECTIONAL result justifies only a pre-registered larger run (all ~800
candidates, then unseen data).

**Part 2 counts only if Part 1 passes.** If the gate fails, Part 2 numbers are printed under the heading
"NOT VALID - Part 1 failed" and no conclusion about trading is drawn from them.

## 5. Reader protocol and rubric (RUBRIC.md, verbatim)

The reader is a fresh session that is given only `img/` and `RUBRIC.md`. It must not open `key/`, `out/`,
`cache/`, any code or any price file, and must not run code on the images. All 220 images are read once, in name
order, before any key or outcome is opened. One reader, one pass, no re-reads after scoring.

```
You will see 220 candlestick charts, c001.png to c220.png. Time runs left to right; the chart ends at the moment
of decision. A computer has proposed a reversal pattern on each chart: blue triangles lettered A, B, C (double
top or bottom: two extremes with one turn between) or A to E (head and shoulders or inverse: A and E shoulders,
C head, B and D neck points), and a dashed neckline. Many proposals are false. Do not assume any share is real.
Judge only what is drawn. Do not use code or any other file.

Give each item 0, 5, 10, 15 or 20 points (0 = absent or contradicted, 10 = partly, 20 = clear):

1. trend   Prior trend. Before point A there is a clear, sustained move into the pattern (up into a top, down
           into a bottom), longer than the pattern is tall. 0 if price arrived sideways or from the wrong side.
2. equal   Matching extremes. Double: the two extremes (A, C) stop at nearly the same level, each a distinct
           turn, not one wide blob or a staircase. Head and shoulders: C clearly beyond A and E, and A and E at a
           similar level. 0 if one extreme is far from the other or the turns are just noise.
3. neck    Clean neckline. The dashed line sits on real turning points, price stayed on the pattern side of it
           until one decisive break, and the line is near horizontal. 0 if price crossed it back and forth or the
           line cuts through candles.
4. major   Location. The pattern's extreme is the highest high (top) or lowest low (bottom) of the whole chart,
           at the end of the move. 0 if a more extreme point is visible earlier or it sits mid-range.
5. size    Size. The pattern is large against the chart: its height is many times a typical candle and it spans
           a clear share of the width, with visible swings between the marked points. 0 if it is a small wiggle
           that would not be noticed without the marks.

score = sum of the five items (0 to 100).

Output: one JSON object per line, one line per image, in name order, nothing else:
{"image": "c001", "trend": 20, "equal": 10, "neck": 15, "major": 20, "size": 10, "score": 75}
```

score.py recomputes the sum and uses the recomputed value.

## 6. Order of work

1. render.py, make_part1.py, make_part2.py (one process) -> 220 images and key. Check by hand on three images
   that nothing right of the decision bar is drawn and no label leaks.
2. Blind reader produces `answers/answers.jsonl`.
3. score.py: hash answers, Part 1 gate, then Part 2 simulation and tables, REPORT.md.
