# PREREG broad_scenes (実験 / EXPERIMENT; not the royal-road verification; study_gate not used; no results)
観測専用 / READY通知不可 / 売買未使用. Written 2026-12-29 before the finder was run. No outcome, win rate or profit is computed or stored.

## Why
Four studies that stacked the owner's conditions as FILTERS ended with far too few scenes. The owner calls them elements that raise the
probability and wants to learn which ○, how many, and which group. So scenes are taken broadly and every condition is a FACT column.

## Past studies this resembles (docs/research/RESULTS_LEDGER.md) and what differs
- trendfirst (12/23): big-timeframe direction first, then line / node signals. Here only H4 (H1) direction + a pullback + a break of one bar; nothing else gates. No results here.
- zone_first (12/27): first arrival in the 50-61.8 / 38.2-61.8 zone (10 and 24 trades). Here there is no zone requirement; depth is a column.
- topdown (12/29): daily -> H4 band -> H1 neckline, 7-8 trades, conditions loosened after seeing results. Here band / neckline are columns; nothing is loosened because nothing is seen.
- zone_scenes (12/29): daily+H4 agree, weekly not opposite, 50-78.6% pullback (3-36 scenes in 2 years). Same direction code (dow.py, M166) and level code; its filters (a-c) are columns here, except H4 direction.
- sheet20 (12/29): 45 items on 20 pictures, candidates were M5 double bottoms of an old machine; most ○ were always × (50% retrace 0/20, triple 0/20). Here candidates do not require the M5 shape, so ○ and × can both occur.
- cond_score (12/29): counted ○ on 269 machine candidates: no relation between number of ○ and result. Here the candidates are different (broad), the data is the SAME two years, used dozens of times: any later "best ○ group" from it is a lead to check elsewhere, not proof.
Read for this: the ledger entries, zone_scenes and sheet20 files. The trendfirst / zone_first / topdown / cond_score folders themselves were not opened.

## Data
USDJPY M1 (data/ohlc/fxcm_m1) 2022-02-11..2024-01-31 only. fxcm_m1_holdout / fxcm_m1_old are not opened. Only bars closed at or before the decision time T.
H4 = New York 17:00 based, daily = 07:00 JST days, weekly Mon-Fri, completed bars only.

## Scene (the only two requirements)
Two sizes, never mixed. BIG: direction bars H4, trigger bars H1, ATR = H4. SMALL: direction H1, trigger M15, ATR = H1.
1. Direction: dow.py (M166) on the direction bars: up = buy, down = sell, not yet decided = no scene. This rule is two-state after its first break, so a "range" never
   occurs after warm-up (H4 range -> no scene therefore removes only the warm-up; daily is same / opposite / unknown, never range).
2. Trigger (AI assumption): from the extreme E since the direction started (or since the last scene), price moves against the side by >= 1 x ATR; the first trigger bar with a
   body in the side's direction that CLOSES beyond the previous trigger bar's high (buy) / low (sell) is the scene. A new extreme beyond E without a trigger restarts.
   One scene per counter-move. The pullback extreme pb = the worst price since E (trigger bar included).

## Facts
Columns of tables/scenes_*.csv (definitions and my numbers: ASSUMPTIONS.csv). The price used at T is the last closed minute's quote (buy = ask, spread floor 0.4 pip; sell = bid),
so no later minute is used. Unknown = empty, with the reason in unknown_reasons. Calendar release TIMES after T may be used (a schedule is known in advance), values never.

## Checks
20 random scenes per size (seed 20261229) recomputed with every minute at or after T removed: the scene list up to T and all facts must be identical.
