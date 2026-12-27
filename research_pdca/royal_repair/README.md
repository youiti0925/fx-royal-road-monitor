# Royal road: defect repair, 70-item audit, re-test (EXPERIMENT)

Not a performance result of record: `study_gate.py` not passed, no owner approval of charts. USDJPY entries
2022-02-11..2024-01-31 only (Y1 = to 2023-01-31, Y2 = from 2023-02-01). Nothing from 2024-02-01 on was read into any result;
holdout/old files not opened. 10,000 units: 1 pip = 100 yen. Design: `PLAN.md`.

## Verdict
- The repaired royal road does **not clearly beat random**.
- Lines with more past bounces did **not** hold more often. Fibonacci on the line did not consistently help.
- Triple grounds: big 3 + 3 entries (0.06/week; owner target about 1/week). Too few to judge.
- Big only: two grounds had a higher win rate and pips per trade than each single ground in both years (21 and 23 entries;
  stops/targets differ; not significant in Y2). Small: adding grounds did not help. "More grounds = higher probability" is
  **not shown, and not disproved for big waves**.
- Passes random in both years (chart pips): current zone E2, and repaired pattern + flip line outside the zone (B+C, big,
  8 and 9 entries). Neither passes the symmetric +-2 ATR test in both years. B+C is worth one registered check on new
  data; it is not evidence to trade.

## 1. Lines (owner's "draw a line and see if price bounces"). Y1 / Y2, chart stop and target
Bounce definition is an AI assumption (CORE K19 open). "Hold" = +-2 ATR hit rate, random in brackets.
BE = break-even win rate. p = chance that random entries make at least as many pips.

Horizontal, big (H4/H1 line, M15 entry)
- 1 bounce: 173 / 128 entries (3.4 / 2.5 a week), 102-71 / 75-53, win 59.0 / 58.6% (BE 59.7 / 63.8), -77 / -295 pips
  (-7,660 / -29,470 yen), worst -134 / -83, max DD 523 / 357, p .64 / .70, hold 49.7 (50.9) / 52.3 (47.5)
- 2 bounces: 122 / 140 (2.4 / 2.7), 68-54 / 90-50, 55.7 / 64.3% (BE 60.3 / 65.7), -376 / -99 pips (-37,650 / -9,910 yen),
  worst -121 / -115, DD 958 / 563, p .89 / .55, hold 50.8 (50.6) / 49.3 (47.9)
- 3+ bounces: 199 / 238 (3.9 / 4.6), 123-76 / 124-114, 61.8 / 52.1% (BE 51.9 / 53.8), +1,130 / -274 pips
  (+113,040 / -27,360 yen), worst -84 / -223, DD 549 / 1,428, p .010 / .70, hold 47.7 (50.5) / 47.1 (48.0)

Horizontal, small (M15 line, M5 entry), pips: 1 bounce -370 / -21; 2: -48 / -978; 3+: -636 / -500. Hold 41.7-50.0%.

Slanted, big: 2 bounces -88 / -358; 3: -44 / -190; 4+: 31 / 37 entries, -11 / +259, p .71 / .099.
Slanted, small: 2: -84 / -219; 3: -186 / -85; 4+ (the only K17-conforming class): 54 / 49 entries, 41-13 / 27-22,
75.9 / 55.1% (BE 50.7 / 48.5), +217 / +36 pips, worst -15 / -14, DD 25 / 50, p .001 / .076, hold 57.4 (48.1) / 55.1 (45.6).
Closest to positive; not significant in Y2; the money is small (+21,731 and +3,572 yen).

Fibonacci 38.2/50/61.8 within 0.5 ATR of the line, with vs without (pips Y1/Y2; entries Y1/Y2):
- horizontal big: with -140 / -477 (115 / 149), without +817 / -190 (379 / 357)
- horizontal small: with -403 / -224 (322 / 366), without -650 / -1,274 (773 / 651)
- slanted big: with -314 / +329 (42 / 52), without +171 / -618 (129 / 119)
- slanted small: with +77 / -126 (87 / 87), without -129 / -142 (229 / 190)

Re-run of edge_vs_random "original line(htf)" (small): original 108 / 118 entries, +180 / -109 pips, +-1 ATR hold 55.6 (38.7) /
44.9 (36.1) - the old flag reproduces. With K42 candle and body-close stop: 121 / 137, +166 / -295 pips, 47.9 / 42.3,
p .018 / .098 (hour-matched .058 / .214). The flag shrinks and there is no money in it. Big: -157 / +297 pips, 11 / 10 entries.

## 2. CORE 70 audit (`FIDELITY_AUDIT.csv`; judged by opening code)
| list | implemented | partial | missing |
|---|---|---|---|
| deck_wave | 20 | 36 | 14 |
| current zone E2 (own.py) | 7 | 11 | 52 |
| this repair | 24 | 25 | 21 |

deck_wave's FIDELITY.csv claimed 24; K06 K23 K31 K38 K41 K53 K61 are not fully implemented. The repair has more "missing"
than deck_wave because it does not compute the record-only columns (K47-K50 etc.).
**Touch count / line strength: yes, CORE K23 requires it** (3+ touches strong, broken 3+ times weak). deck_wave recorded it
and never used it (only touches >= 2); the current system has no lines; here it is compared (1/2/3+), and not supported.

## 3. Fixes and unit checks (`tables/unit_checks.csv`: 5 of 5 trades pass for each)
- (a) short stop judged on ask (K70, data spread). Effect on chart pips: 2 pips or less.
- (b) line stop = body close beyond the line (K53). Big two-of-three Y1 922 -> 1,089; line alone Y1 -57 -> -157, Y2 529 -> 297.
- (c) candle confirmation required (K40-K42; K38/K41 removed nothing). It helped: B all big 281/248 -> 615/396;
  small B all -501/-622 -> -27/-503.
- (d) zone first, then pattern (K09). Almost no change (two-of-three Y2 775 -> 762).
- (e1) "a little outside the band is OK" (M162 Q2). Without it triple has 1 and 0 entries.
- (e2) flags/triangles/wedges count (M162 Q4). Without: B all big 615/396 -> 678/87.
- (e3) Fibonacci end = latest extreme (M164). Old end: two-of-three Y1 1,089 -> -58; B all 615/396 -> 269/246. Largest.
- All defects together: B all big -11 / +328 (p .91 / .33) vs repaired +615 / +396; two-of-three +278 / +598 vs +1,089 / +762.
- How much they distorted the earlier verdict: edge_vs_random already used the correct bid/ask side and symmetric exits,
  so (a) and (b) could not have changed it. (c) (d) (e) could: pips were understated, but with defects or without, no
  before/after row beats random in both years (0 of 70). The verdict does not flip.

## 4. Re-test, repaired. Y1 / Y2 (full numbers: `tables/retest.csv`)
Big (H4, H1 -> M15). Pips; random mean and 95th are in the csv.
- Current E2: 56 / 78 entries (1.10 / 1.50 a week), 52-4 / 73-5, 92.9 / 93.6% (BE 48.9 / 63.9), +815 / +897 pips
  (+81,517 / +89,675 yen), worst -29 / -84, DD 29 / 84, p .006 / .001. Breaks M257/M258 (stop x1.5, target 20%).
- Triple A+B+C: 3 / 3 (0.06), 0-3 / 1-2, 0 / 33.3%, -130 / +416 pips (-13,037 / +41,622 yen), worst -58 / -29,
  DD 130 / 54, p .996 / .144
- Two of three: 21 / 23 (0.41 / 0.44), 10-11 / 6-17, 47.6 / 26.1% (BE 21.3 / 14.0), +1,089 / +762 (+108,917 / +76,153 yen),
  worst -52 / -70, DD 387 / 445, p .020 / .107
- Zone alone: 9 / 10 (0.18), 3-6 / 1-9, 33.3 / 10.0% (BE 47.7 / 30.1), -78 / -208, worst -63 / -103, DD 104 / 208, p .78 / .87
- Pattern alone: 32 / 37 (0.63 / 0.71), 9-23 / 8-29, 28.1 / 21.6% (BE 18.4 / 16.7), +615 / +396, worst -81 / -94,
  DD 368 / 522, p .37 / .39
- Line retest alone: 11 / 10 (0.2), 3-8 / 2-8, 27.3 / 20.0% (BE 47.5 / 9.4), -157 / +297, worst -93 / -68, DD 256 / 167,
  p .86 / .12

Small (M15, M5 -> M5, M1). Owner target several a day; none of these comes near beating random.
- Triple: 15 / 19 (0.3), 4-11 / 3-16, 26.7 / 15.8%, +43 / -51, worst -12 / -17, DD 49 / 100, p .39 / .69
- Two of three: 215 / 211 (4.2 / 4.1), 50-165 / 47-164, 23.3 / 22.3%, -230 / -364, worst -59 / -41, DD 296 / 507, p .84 / .75
- Zone alone: 96 / 105, 27-69 / 33-72, +12 / -38, p .41 / .35
- Pattern alone: 304 / 302, 71-233 / 61-241, -27 / -503, p .69 / .83
- Line alone: 114 / 132, 28-86 / 29-103, +41 / -250, p .32 / .85

Owner's benchmark 1,100 pips a month (M260): two-of-three big is about 77 a month, triple big about 12.

## 5. Number of cells (chance flags about 5% at p <= .05)
- re-test: 46 single-year cells, 5 flagged (chance 2.3); 2 of 23 list-size rows flagged in both years
- re-test symmetric: 46 cells, 5 flagged, 0 both years
- lines: 112 cells, 11 flagged (chance 5.6), 0 of 56 both years; symmetric 1 flagged, 0 both
- edge re-run (chart pips): 8 cells, 1 flagged, 0 both years
- before/after: 142 cells, 9 flagged, 0 of 70 both years
Entries are clustered and lists overlap, so p values are optimistic and rows are not independent.

## 6. Eight cards (`docs/research/round95/card_1..8.png`, seed 95 from 40 triple entries)
Result: 2 wins, 6 losses. 7 are small-wave, 1 big. Slanted line existed in 1 of 8 (card 5).
Card dots use the flip line's own swings (3/3, `big_wave/code/lines.py`); section 1 uses 5/5 swings.
Would a person draw these? (from the pictures only)
1. Line: weak (two close dots inside one cluster). Pattern: the triangle is acceptable.
2. Line: weak (price later runs through it many times). Flag: acceptable.
3. Line: weak (crossed repeatedly). Triangle: tiny, marginal. Zone depth 0.70, outside 50-61.8 (margin).
4. Line: the best one (mostly turns from below). Head and shoulders: acceptable.
5. Line: flat cluster, weak. Double top: no - 1-2 pip candles at rollover. Stopped by the 3.5-pip spread. Slanted line:
   plausible but short.
6. Line: plausible (3 turns). Head and shoulders: doubtful (steep neckline, uneven troughs).
7. Line: moderate. Inverse head and shoulders: no - head about as low as shoulders; looks like a falling channel.
8. Line: moderate to weak. Triangle: marginal (two points a side).

## What still differs from the material
Missing: K01 K10 K12 K16 K19 K20 K21 K26 K27 K37 K43 K46 K47 K48 K49 K50 K51 K58 K59 K60 K66.
Partial: see `FIDELITY_AUDIT.csv` (25), e.g. K02 (no speeches), K17/K18 (slanted lines only in section 1), K23 (compared,
not filtered), K32 (wave start/end not approved on charts), K38 (no channel), K41 (big candle 1 ATR, glossary 2),
K61-K63 (no approval, no registration).

## Cause and countermeasure
- Cause 1: lines and patterns are chosen by code rules that the owner has never approved; the cards show several a
  person would not draw. Countermeasure: show these 8 cards to the owner and ask, per card, which lines are wrong, before
  any further outcome count.
- Cause 2: triple grounds as coded almost never happens on big waves (0.06 a week against 1). By LESSONS section 7 this
  points at our construction (one wave reading, 4h/1h only, narrow flip-line distance), not at the market. Countermeasure:
  check the construction against owner-marked examples; do not drop a ground without asking (M293-M296).
- Small waves: stops of a few pips meet the spread (card 5). Countermeasure to ask the owner: no entries at rollover.

## AI assumptions (need the owner's answer)
Zone margin 0.5 ATR; flip-line distance 0.5 ATR; wave = "turn" start to latest extreme; candle = pin/engulfing/body >= 1 ATR;
line stop width 0.3 ATR; all bounce/line definitions in PLAN.md addendum.

## Read / not read
Read: CLAUDE.md, LESSONS.md, CORE.csv rows used, deck_wave code and check reports, own.py, edge_vs_random code,
experiment_1y, relevant owner_decisions entries, parts of doctrine_v7. Not read: the two slide decks and Drive material.

## Run
`code/lists.py <dw cache> lists.pkl` -> `run.py lists.pkl <scratch>` -> `lines_test.py <scratch>` ->
`unit_checks.py`, `cards.py`, `audit.py`. The deck_wave cache (tri/, long2/) is scratch data and is not in the repo.
