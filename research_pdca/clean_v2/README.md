# Clean v2 of the confirmed entry (experiment; `study_gate.py` not passed, pictures not approved)

USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01. Rules: `PLAN.md` (written first).
Run in `code/`: `v2.py` (main), `checks.py`, `why.py`, `cards.py`. With all steps off the code equals `own.py`
(207 visits, 56 + 78 entries). Truncation test at 2 cut dates: 0 differences.

## (a) v2 vs old, y1 / y2 (1m delay, +0.5 pip)
| exit | ver | n | /week | win % | pips | worst | maxDD | R | w/o best 5 | random pips (p) |
|---|---|---|---|---|---|---|---|---|---|---|
| X0 | old | 56/78 | 1.10/1.50 | 89/91 | 766/811 | -30/-84 | 30/84 | 4.8/9.7 | 505/526 | 99 (.000) / -382 (.000) |
| X0 | v2 | 51/69 | 1.01/1.32 | 92/91 | 831/668 | -14/-84 | 14/84 | 4.9/6.0 | 545/383 | 187 (.000) / -419 (.000) |
| X1 | old | 56/78 | | 59/59 | 1136/665 | -126/-128 | 324/416 | 6.7/1.0 | 290/12 | 554 (.000) / 302 (.019) |
| X1 | v2 | 52/70 | 1.03/1.34 | 58/60 | 963/593 | -126/-128 | 324/477 | 2.5/4.1 | 117/-59 | 384 (.000) / 329 (.068) |
| X2 | old | 56/78 | | 59/59 | 1428/1111 | -155/-318 | 567/704 | 5.1/3.1 | 69/-64 | 901 (.004) / 877 (.147) |
| X2 | v2 | 52/70 | 1.03/1.34 | 58/60 | 1149/920 | -203/-318 | 567/809 | 0.5/5.0 | -210/-255 | 565 (.003) / 883 (.435) |

R against random (p, y1/y2): v2 X0 .242/.001, X1 .023/.073, X2 .141/.401.
v2 H4-wave entries only: 19/23 (0.37/0.45 per week); the rest are H1.

## (b) Ablation (`tables/ablation.csv`, pips y1/y2; old: X0 766/811, X1 1136/665)
Each step alone on old (changes only):
| step | X0 | X1 | (X2) |
|---|---|---|---|
| S1 lines | 0/-22 | 0/-73 | 0/-89 |
| S4 dead below start | +56/-88 | -140/+3 | -242/-63 |
| S8 H4 wins tie | 0/-93 | -17/-92 | -35/-192 |
| S2 | +6/0 | +28/0 | +42/0 |
| S11 drop ATR price check | 0/0 | 0/-4 | 0/-4 |
| S3, S5, S6, S9, S10 | 0/0 | 0/0 | 0/0 |
| S7 | +1/+1 | 0/0 | 0/0 |

Cumulative, X1: old 1136/665 -> S1 1136/592 -> S2 1164/592 -> S3 1153/640 -> S4 980/608 -> S8 963/593 = v2.
Ties: 22 bars (8/14) had both an H1 and an H4 signal. Y2 pips H1 -> H4: X0 238->145, X1 245->153, X2 412->220.

## (c) Shared and only (`tables/shared.csv`; same side and signal time), pips y1/y2
| group | entries | X0 | X1 | X2 |
|---|---|---|---|---|
| shared, old exits | 50/70 | 762/759 | 1063/688 | 1355/1116 |
| shared, v2 exits | 50/70 | 763/668 | 1046/593 | 1321/920 |
| only old | 6/8 | 3/52 | 73/-23 | 73/-4 |
| only v2 | 2/0 | 68/- | -83/- | -172/- |

Re-entries of an extended wave in v2 (new pullback): 2/3 entries, X0 +74/+10, X1 +210/+67, X2 +365/+90.
Old-only removal step (`tables/old_only_reason.csv`, cumulative order): dead-below-start 9, new lines 4, memory 1.

## Pictures (`docs/research/round82/`)
6 old-only (seed 88 of 14) and all v2-only (only 2 exist, so not 6). Old-only 1 and 3 buy a wave whose start price had
already been broken. v2-only 1 is a very small H4 wave (target 32 pips); v2-only 2 is a clear wave. With 2 pictures on
one side, no firm "which looks more human" verdict.

## Limits
Odd 9, 10, 11, 13 unchanged. Direction, swing and tie rules are own.py's, so the blind rebuild's differences there
are not tested here. Both years chose the old entry. Random bars come from the same visit, which ends using later bars
(same limit as before). Nothing on 2024-02 or later was computed, so v2 is unconfirmed.
