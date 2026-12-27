# Plan: entries against random entries (written before computing)

Experiment (M230, M243). Not the royal-road result; `study_gate.py` not passed. USDJPY, entries 2022-02-11..2024-01-31.
1-minute data is read up to 2024-01-31 only. No exit optimisation, no new entry rule is chosen from this.

## Stick (independent of the exit)
- Entry frame = lower frame of the ladder. ATR14 (Wilder, bid) of the signal bar. Fill = next 1-min open (ask long, bid short).
- Symmetric test k = 1,2,3: target and stop at fill +- k*ATR, judged on the exit side (bid long, ask short).
  Same minute both = loss. Unresolved by 2024-01-31 = dropped. No time limit. Value = win 1 / loss 0.
  A no-edge entry wins 50% minus spread/(2k ATR).
- Time-neutral: side * (close N entry bars later - signal close) / ATR, N = 12, 48, 192. No cost.
- Baseline: for every entry, 1000 random entry-frame bars matched on side, on "daily and 4h both agree with side"
  (true/false), on UTC hour, on half-year (Feb-Jul / Aug-Jan of each window year). diff = list mean - baseline mean.
  p = two-sided share of the 1000 draws at least as far from the draw mean (min 0.001).
- Extra column p_week: the same difference tested with entries clustered by week (normal approx.), because entries bunch.
- A scene is counted once: earliest entry per (side, pullback low `opp`) inside the row. Lists without `opp`
  (zone visits, section D): per (side, time).
- "Has an edge" (per row and measure): n >= 10 in each year, diff same sign in both years, pooled p <= 0.01.
  Positive = edge, negative = worse than random. Six measures per row; primary = sym k=2 and move 48.
  Number of tests and number expected by chance (1%) are reported.

## Rows (exactly these)
A. Lists. Each: per ladder (H4>M15, H1>M15, H1>M5, M15>M5, M15>M1, M5>M1), big (two M15 ladders) and small (four).
   - original pattern entries; original line entries (line_htf); flags (cont_pull); continuation (cont);
     entry-frame line (line_ltf); triangle near; triangle long2 (both sides); slant first
   - each as: main line (daily and 4h agree), raw (before the direction filter), against (raw minus main line)
   - triangle near group B; long2 group B and C; slant first group B and C (their own "against" lists)
B. Rules on main-line lists (original+slant+near+long2, pooled; big and small separately). For every rule: rows
   "yes", "no", and "yes minus no". Rules: K27 signs 3 / 2 / <=1 (breaks only); every reading in asmaterial.py
   (K53, K10, K17, K28, K42, K43, K27, K30, K49, K50); every reading in core_rows.py; K30 grounds A, B, C alone and
   2+, 3; k30why variants of A and C; K53 depth buckets (last wave and big wave: <=50, 50-61.8, 61.8-78.6, >78.6);
   neck tilt buckets (<=.25, .25-.5, .5-1, >1; shoulders only); shape height >= 10/20/30% of pullback (patterns only);
   break vs return.
C. Zone first (zone 50-61.8, margin 0, dead_on wave, pattern inside zone), waves push / turn / swing separately,
   per ladder, big, small: visit only (entry at first touch); zone+pattern (no entry gates); zone+pattern+gates;
   zone+pattern+flip line; zone+pattern+flip+gates.
D. Reference entries, frames M15, M5, M1:
   1 trend side only: every 4h bar close where daily and 4h agree, that side. Baseline NOT matched on "agree" and
     side drawn at random (unconditional).
   2 first touch of the entry frame's 20-bar average while daily+4h+1h agree (previous bar did not touch).
   3 first close per day beyond the prior New York day's high (low) in the daily+4h direction.
   4 (M5 only) after a 5m bar touches the 1h 20-bar average (last closed 1h bars), first 5m bar closing in the
     daily+4h direction (body and higher/lower close) on the trend side of that average; one per touch.

## Added after the first run (diagnostic only, not part of the edge count)
`sym{k}_nocost` = the symmetric win value plus spread/(2k ATR) of each entry and each random bar. It removes the win-rate
difference that comes only from entering when ATR is large relative to the spread.
