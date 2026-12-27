# Where can more entries come from? (plan, written before any outcome of these variants was computed)

Experiment (M230/M243), not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. y1 to 2023-01-31, y2 from 2023-02-01.
Base = clean v2 (`../clean_v2/PLAN.md`), exits X0 and X1 only. These two years already chose the base (not unseen).

## Variants, each alone
D1 direction: H4 + wave frame up (daily ignored). For H4 waves this is H4 only.
D2 direction: daily + wave frame up (H4 ignored). For H4 waves this equals base.
D3 direction: wave frame only.
D4 ("daily not against"): SKIPPED. `own.direction` has only up / down / none-yet; after the first flip it is never
   unknown, and the daily first flip (2022-02-10 22:00 UTC) is before the first day of the window. D4 = base.
Z1 touch at 38.2% of the wave. Z2 touch at 61.8%. (Dead rules unchanged.)
W1 add M30 waves (UTC clock), M15 entry. W2 add H2 waves (New York 17:00 boundaries, nested in H4).
   Each new frame needs wave frame + H4 + daily up. Same-bar tie: larger frame wins (H4, H2, H1, M30).
   The overlap rule (one visit at a time per side, across all frames) is unchanged.
R1 after any exit, the next qualifying trigger bar of the same visit (closing after that exit) may enter; max 3
   entries per visit. Done per exit type. The visit still dies by the same rules.
T1 entry frame M5 instead of M15 (touch, trigger, death check, random bars on M5). Exits unchanged: M15 swing highs
   for X1, M15 ATR (last closed bar) for X0.
T2 trigger = two consecutive M15 bars each closing above open and above the previous close, both after the touch bar;
   enter on the close of the second.
11 variants are tested (D1 D2 D3 Z1 Z2 W1 W2 R1 T1 T2, and D4 skipped = 10 computed).

## Reading
Per exit and year: n, per week, win %, pips, pips/trade, worst, max drawdown pips, total R, pips without best 5,
in-visit random (mean, p = share of 1000 draws >= real) for pips and R. Random bar: same visit, not the touch bar,
direction agreeing, price valid, same year; for a re-entry, only bars after the previous real exit.
FLAG (variant, exit): in BOTH years pips > 0, pips above the random mean, and pips/trade >= half of base's pips/trade
in that year on that exit (the half is my assumption for "does not collapse").
Chance: each random draw treated as a fake result of each variant, same flag test; expected number of flags.

## Combined version (rule fixed now, membership written below before its result)
Take flagged variants (on X0 or X1) that also have more entries than base in both years. Within a group that cannot
be stacked (D1/D2/D3; Z1/Z2) take the one with the most entries. W1 and W2 may both be added. T1 and T2 exclude
each other (most entries). One combined run, nothing else.

## Combined version (added after the single results, before the combined result was computed)
Singles flagged: D1 (X1), D2 (X0, X1), Z1 (X0), W1 (X0), W2 (X1), R1 (X1), T1 (X1), T2 (X0, X1).
By the rule above: **D1 + Z1 + W1 + W2 + T1**.
Left out: D2 (D1 has more entries), T2 (fewer entries than base), R1 (same first entries as base; on X1, where it is
flagged, it adds 0 trades in y1; on X0, where it adds trades, y1 pips/trade 8.14 is just under half of base 8.15).
