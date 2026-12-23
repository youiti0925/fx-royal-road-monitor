# Image-with-context study: does a reader who sees the larger chart pick the better retest entries?

Fixed on 2026-12-23, before any new image is made and before any outcome of the new sample is computed.
Nothing below may be changed after the first image is rendered. Any deviation is listed in the report under
"Deviations" with its reason.

Status of the evidence: **discovery only**. Aggregate results of detector B on 2022-01..2025-06 are already known
(about +0.05R in 2022-23, about -0.03R in 2024-25H1; the 120 read before gave +0.10R). A pass here proves
nothing about profit; it only decides whether one frozen rule is sent to 2015-21.

## 0. Why this study

Previous test (`research_pdca/imgfilter`, `docs/research/image_filter.md`): the reader separated planted patterns
from fakes (50/50 kept, 41/50 rejected) but on 119 real entries accepted minus rejected was +0.065R
[-0.33, +0.47]; score thirds -0.02 / +0.10 / +0.23R. The image showed only the pattern. The best-scored loser
was a textbook double top sold inside a strong rise.
Hypothesis: the missing information is the context of the royal road: larger trend, larger support/resistance,
room to the next level. This study shows it to the reader and also measures it by plain numbers ("twins"), so we
learn whether the picture adds anything a number does not.

## 1. Rules

- Data: only `data/ohlc/fxcm_m1/` via `w2data.load_m1` (lock closed), cut to `< 2025-07-01` before any use.
  Never open `fxcm_m1_old`, `fxcm_m1_holdout`, 2026 files or the LATE split.
- Write only under `research_pdca/imgcontext/`. wave2 and imgfilter code is imported, never edited. Event pickles
  `wave2/out/cache/ev_{pair}_{tf}_TEST.pkl` are read only (they hold 2022-01..2025-06, causal detection).
- One process, no Pool. Commands split so each returns in about a minute (render per reader block; simulate per pair).
- Seeds: `SEED_SAMPLE=2026122311`, `SEED_BLOCK=2026122312`, `SEED_NAMES=2026122313`, `SEED_DUP=2026122314`,
  `SEED_TIE=2026122315`, `SEED_BOOT=2026122316`.

## 2. Population and sample

Base population = exactly `imgfilter/make_part2.population()`: 5 pairs x (H1, M15, H4), detector B, reversal
families, `events.dedupe` per pair and tf, `t_retest` not None, finite stop and target, signal close in
[2022-01-01, 2025-07-01). Counted from the event files only (no outcome opened):

| step | left |
|---|---|
| base population | 814 |
| minus the 120 already read (match on pair, tf, eid in `imgfilter/key/key_p2.csv`) | 694 |
| minus candidates whose span [first point, decision] overlaps one of those 120 on the same pair, any timeframe | 625 |
| minus candidates with fewer than 60 larger candles of history (section 3) | 608 |

One more exclusion is applied by make.py and counted: stop not beyond the decision bar's close
(`side * (close - stop) <= 0`), because no stop/target can be drawn. Known at the decision, not a result.

608 > 480, so a **fixed-seed sample of 480** is drawn, balanced over time and pair, never by result:
- 6 time blocks as before (2022-01..07, 2022-08..2023-02, 2023-03..09, 2023-10..2024-04, 2024-05..11,
  2024-12..2025-06) x 5 pairs = 30 cells, **16 per cell**.
- In a cell, candidates sorted by (close, tf order H1/M15/H4, eid) are permuted with
  `default_rng([SEED_SAMPLE, block, pair_index])` and taken in order.
  Pass 1: a draw that overlaps (same pair, any tf, span rule above) an item already chosen is set aside.
  Pass 2: if the cell is short, set-aside draws are taken in the same order (overlap accepted; the week-clustered
  interval handles the dependence; the number is reported).
  Pass 3: if still short, the time block's other pairs give one each in turn (pair order, their own seeded order,
  non-overlapping first) until the time block has 80.
- Timeframe (about 75% M15), family, direction, quality are left to chance and reported.
- If fewer than 480 are eligible after the last exclusion, all are used.

make.py reads no price after the decision bar and runs no trade simulation.

## 3. Image (one function, `render.py`)

1800 x 800 px, white, candles green up / red down, two panels side by side (each about 860 px wide), a thin grey
frame around each. No title, no axis, no numbers, no dates, no pair, no timeframe. PNG without text metadata.
Only bars up to and including the decision bar (`t_retest`, the bar whose close decides the E2 entry) are passed to
the drawing function (`b.cut(left, dec + 1)`).

Levels drawn (both panels): P = close of the decision bar; S = B's stop (`e.stop`); `risk = side * (P - S)`;
T = P + side * risk (the 1.0R target, which is the primary outcome). The real fill is the next 1-minute open, so
real risk differs slightly; the picture uses only what is known at the decision.

**Left panel, larger picture.** Bars of the pattern's own timeframe merged in groups of K counted from the right
edge so the last candle ends at the decision bar: K = 16 for M15 (4-hour candles), 24 for H1 (daily), 6 for H4
(daily). Shows the last `m = min(120, (dec + 1) // K)` candles; candidates with m < 60 are excluded (section 2).
Marks: a light blue vertical band over the candles from the pattern's first point to the decision; in the 8 empty
slots at the right: a black arrow starting at P pointing up (buy) or down (sell), a short red line with letter S
at the stop, a short green line with letter T at the target (lines span the last 12% of the panel). No swing marks,
no moving average, no guide lines: the reader judges trend and levels unaided.
Vertical range: low to high of the shown candles, extended to include S and T, plus 5%.

**Right panel, the pattern.** As in the previous test: window from `first_point - clip(round(1.5 * width), 30, 300)`
to the decision bar; at most 120 candles (merged from the right in groups of `ceil(n / 120)`), blue triangles with
letters A, B, C (D, E) outside the proposed points, dashed neckline from the first point to the right edge.
New: 8 empty slots at the right with the same arrow, S line and T line; the red and green lines run across the
right 30% of the panel. Vertical range extended to include S and T, plus 5%.

Checks before reading: (1) three pictures inspected by eye for readability (candle width >= 5 px, marks do not hide
candles, S/T distinguishable on the left panel); (2) all pictures re-rendered from data cut at the decision bar and
compared pixel for pixel; (3) no text chunk in any PNG. Readability fixes are allowed only at this point, before
any reader starts, and are logged.

## 4. Names, reader blocks, duplicates

- 8 reader blocks. Within each time block the 80 items are ordered by (pair, `default_rng([SEED_BLOCK, block])`
  permutation) and dealt round-robin to reader blocks 0..7. Every reader block therefore gets 60 items with the
  same mix: 10 per time block and (apart from fill-ins) 2 per time-block x pair cell. Blocks are comparable by
  construction.
- Duplicates: each reader block gets 5 extra pictures, pixel-identical copies under other names, chosen with
  `SEED_DUP`: 3 copies of items of the same block (same reader twice) and 2 copies of items of the next block
  (b + 1 mod 8; two readers on one picture). Total 24 same-reader and 16 cross-reader pairs.
- Each block's 65 pictures are shuffled with `default_rng([SEED_NAMES, b])`; a same-block copy is placed at least
  20 positions from its original (reshuffle with the next sub-seed until true). Names are `c000.png` .. `c519.png`:
  block b holds `c{65b}` .. `c{65b+64}`. The name carries nothing else.
- `key/key.csv` (never shown to a reader): image, reader_block, pos, is_dup, dup_of, dup_kind, pair, tf, eid,
  level, family, side, time_block, first_part_i, i_decision, t_decision_utc, P, stop, target_1r, e_target, atr,
  width, quality, parts, K_big, n_big, k_agg, n_bars_shown, tie (uniform from `SEED_TIE`), twin_a .. twin_e.
  `key/key.sha256` is written when make.py finishes: the twins are frozen before any answer or outcome exists.
- Scoring uses the original only; a copy's answer is used only for reliability.

## 5. Reader protocol

One fresh session per reader block, given only a folder with its 65 pictures and `RUBRIC.md` (verbatim file in this
directory; the five items a-e, anchors, `total = a + b + c + d + e`, and the extra field `left`). The reader must
open every picture, in name order, with no code and no other file. The full transcript of each session is kept in
`answers/transcript_b{b}.*` and audited (every image opened once, nothing else opened). Output
`answers/b{b}.jsonl`. No re-reading after scoring. score.py recomputes the total from the items; a line with a
missing or invalid item makes that picture "unread" (counted; excluded from every test; more than 10 unread
originals in total = the study is void, not re-run).

**Total formula (fixed): total = a + b + c + d + e, equal weights, 0-100.**
Also fixed now: context = a + b + e (0-60); pattern = c + d (0-40).

## 6. Numeric twins (computed by make.py from exactly the bars drawn; no judgment)

Let s = side (+1 buy, -1 sell), big candles O,H,L,C with index 0..m-1 as drawn in the left panel, `atr_big` = mean
true range of the last 14 big candles, `atr` = `e.atr`, jp = index of the big candle that contains the pattern's
first point. Swing points: big candle j is a swing high if H[j] = max(H[j-5 .. j+5]), a swing low if
L[j] = min(L[j-5 .. j+5]), with 5 <= j and j + 5 <= m - 1 and j < jp. Levels = prices of all swing highs and swing
lows, plus the highest high and the lowest low of candles 0..jp-1.

- twin_a (trend) = s * (SMA20(C)[m-1] - SMA20(C)[m-11]) / atr_big. Higher = larger trend agrees with the trade.
- twin_b (level) = - min over levels of |X - level| / risk, X = highest pattern top (sell) or lowest pattern
  bottom (buy) from `e.tops()`. Higher (closer to 0) = pattern sits at a major level. No level: -99.
- twin_c (shape) = B's own `quality`.
- twin_d (neckline) = s * (c[t_broken] - neck(t_broken)) / atr  minus  max over bars i in (t_broken, t_retest] of
  max(0, -s * (x_i - neck(i))) / atr, with x_i = low (buy) or high (sell). Break strength minus how far the
  return went back through the line.
- twin_e (room) = min over levels with s * (level - P) > 0 of s * (level - P) / risk, capped at 3; none: 3.
- twin_total = mean of the five twins' percentile ranks among the scored items.

## 7. Outcomes (score.py; runs only after all 8 answer files exist and `key/answers.sha256` is written)

Same as before: E2 entry through `sim.simulate` (first 1-minute bar after the signal close, ask/bid open), cost
0.3 pips, deadline 3 x width bars, exits at stop, target, deadline or weekend. **Primary outcome: R after cost at
the 1.0R target.** 1.5R target is descriptive. Signals the simulator skips are dropped and counted.
Thirds are assigned before the simulation is run.

Every table shows, per group: n, win rate (share with R > 0) with Wilson 95% interval, **break-even win rate**
(-mean loss / (mean win - mean loss)), **mean R after cost** with a 95% interval.

Intervals and p-values: bootstrap, 10,000 resamples of **ISO-week clusters (all pairs of one week together)**,
`SEED_BOOT`. Two-sided p = 2 * min(share <= 0, share >= 0), floor 1/10,000.

### 7.1 The ONE primary test

Within each reader block, the scored originals are ranked by total (ties broken by the `tie` column); the bottom
`floor(n/3)` are "low", the top `floor(n/3)` are "high" (20 / 20 / 20 per block; ranking inside the block removes
differences in reader severity). Pooled over blocks:

**D = mean R(high third) - mean R(low third), 1.0R target, after cost. Expected direction: D > 0.**

Verdict words:
- **PASS**: D > 0, the 95% interval of D excludes 0, mean R of the high third > 0, and the reader is RELIABLE (7.3).
- **DIRECTIONAL**: D >= +0.15R but the interval includes 0 (or the reader is not reliable). Means "not shown";
  nothing goes to 2015-21.
- **NO SIGN**: anything else.
- A PASS says "the rule earned a confirmation run", never "it makes money".

### 7.2 Secondary tests (Holm correction over the 15 tests, family level 0.05)

Statistic for each: Spearman rank correlation with R (1.0R), reader scores ranked within reader block, twins
ranked over all; week-cluster bootstrap p. High-minus-low thirds are printed beside each for reading only.

1-5. reader items a, b, c, d, e alone (item a = larger-trend agreement is the one named in the diagnosis)
6-10. twin_a .. twin_e alone
11. reader context (a + b + e)   12. reader pattern (c + d)   13. twin_total
14. picture beyond numbers: coefficient of the reader total (within-block percentile rank) in the regression
    R ~ reader total rank + twin_total rank; positive and significant = the picture adds something.
15. numbers beyond picture: the twin_total coefficient in the same regression.

Only results that survive Holm are called "found". The rest are printed as "not shown" whatever their sign.
Per item, reader and twin are also compared directly (Spearman between them), so we see whether the reader
measured the same thing as the number.

Descriptive only (no test): by timeframe, family, pair, 2022-23 versus 2024-25H1, 1.5R target, all 480 unfiltered,
total >= 60 versus < 60 (the old threshold), and the ten best-scored losers / worst-scored winners with pictures.

### 7.3 Reader reliability (decided before outcomes are opened)

From the 40 duplicate pairs: mean absolute difference of total and of each item, Spearman of total, share of items
equal within 5 points; same-reader (24) and cross-reader (16) shown separately; agreement of `left` with the sign
of the SMA slope of twin_a where |twin_a| is in its top half. Block means and SDs of total are printed.
**RELIABLE = over the 40 pairs, mean absolute difference of total <= 12.5 points and Spearman of total >= 0.5.**
Otherwise the verdict cannot be PASS.

## 8. What this sample can detect

R at a 1.0R target is close to +1 or -1 (SD about 0.9-0.95). With about 158 trades in each outer third the standard
error of D is about 0.10R, about 0.115R after week clustering. So:
- the interval excludes zero only if D is about +0.23R or more (the previous thirds gap was +0.25R, on 40 each);
- a true gap of +0.32R is found 4 times in 5; a true gap of +0.15R is found about 1 time in 4;
- a secondary rank correlation needs about |0.10| unadjusted and about |0.16| after Holm (strictest step);
- the win rate of a third is known to about +/-8 points, so "high third beats break-even" needs about 58% or more
  against a break-even near 48-50%.
It cannot confirm an edge of 0.1R, and a NO SIGN does not prove there is none below about 0.2R.

## 9. The frozen rule that goes to 2015-21 (only after PASS; nothing else may go)

Written into `out/FROZEN_RULE.json` by score.py at the moment of PASS, with no further choice:
- Candidates: detector B (frozen PARAMS), reversal families, deduplicated, neckline-retest (E2) entry, same five
  pairs, H1 / M15 / H4. Same `render.py`, same `RUBRIC.md` byte for byte, same reader model and protocol, blocks
  of 65 with duplicates.
- **Rule: take the trade if total >= T\*.** T\* = the median over the 8 reader blocks of the lowest total inside
  that block's high third, rounded up to a multiple of 5. A number, fixed here, not re-tuned on 2015-21.
- Trade: stop = B's stop, target = 1.0R, cost 0.3 pips, deadline 3 x width.
- Confirmation test (one): mean R after cost of the taken trades > 0 with the lower end of the week-clustered 95%
  interval above 0, and win rate above the break-even win rate. Also reported: taken minus not taken.
- If instead of the reader total a twin survives Holm while test 14 does not (the picture adds nothing), the rule
  sent is the numeric one, because it is cheaper and exact: "take if twin_x >= its upper-third cut value in this
  study" (for twin_total: the five cut values are stored and the rank is computed against this study's values).
  At most one rule is sent: the reader rule if PASS and test 14 survives; else the single best surviving twin;
  else none.

## 10. Files and order of work

```
imgcontext/DESIGN.md, RUBRIC.md      fixed now
render.py                            two-panel drawing function
make.py                              population, exclusions, sample, blocks, duplicates, twins, images, key
                                     (flags --block b to render one block per command)
img/c000.png .. c519.png             read/b0 .. read/b7 = per-reader folders with only its 65 pictures + RUBRIC.md
key/key.csv, key.sha256, sample_log.json
answers/b0.jsonl .. b7.jsonl, transcripts, answers.sha256
score.py                             reliability -> thirds -> simulation (--pair, one per command) -> tables
out/reliability.json, trades.csv, primary.json, secondary.json, REPORT.md, FROZEN_RULE.json (only on PASS)
```

1. make.py (no simulation) -> key + images; leak and readability checks (section 3).
2. Eight blind readers; transcripts audited.
3. score.py: hash answers; reliability; assign thirds; only then simulate; primary; secondary with Holm; report in
   plain words with win rate, break-even win rate and mean R after cost side by side.
