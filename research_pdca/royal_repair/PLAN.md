# Royal road: repair, audit, re-test (experiment). Written before any outcome is computed.

Label: **experiment**. `scripts/study_gate.py` not passed, `require()` not called (M230/M238/M243 permission for
USDJPY 2022-02-11..2024-01-31; M293-M296 ask for this re-test). Not a royal-road performance result of record.
Data: `data/ohlc/fxcm_m1` 2022..2024 files, every row from 2024-02-01 on dropped at load. holdout/old never opened.
Y1 = entries 2022-02-11..2023-01-31, Y2 = 2023-02-01..2024-01-31. Trades not finished by 2024-01-31 = open (excluded, counted).
Cached candidate lists of `deck_wave` (triangles, wedges, line retests) were built on longer data by past-only code;
only rows with time < 2024-02-01 are used.

## Common to every list
- Direction: daily, 4h and the wave frame all point the trade's way (K08).
- Wave (M164, M168): start = where the current direction began ("turn" reading), end = the latest extreme.
  The "push" start is not used (AI choice). Zone = 50-61.8% of it (K31), widened by 0.5 x ATR14 of the wave frame
  (M162 Q2 "a little outside is OK"; width is an AI assumption).
- Fill = next 1-min open. Long buys ask / exits bid; short sells bid / exits ask. Spread = data, floor 0.4 pips.
  Same minute stop and target = loss. Gap through a stop = the open.
- Entry is refused: reward < 2 x risk (K56), release within 60 min (K03), ATR x3 counter bar (K06), long at 158-162 (K05).
- Target (chart place, K57, M162 Q7): wave end; for line-only retests the high the pull started from.
- Stop (chart place, K53): pattern entries = 0.5 ATR beyond the pattern end (M164), touch.
  Horizontal-line entries = entry-frame **body close** beyond the line by 0.3 ATR (K28 width; AI reading of
  "水平線を実体で抜けた位置の外側"), exit at next 1-min open. Zone-only entries = body close beyond 78.6% (K53).
  Stop and target are never multiplied from each other (M257/M258).
- One entry per scene: per (side, minute of the pullback low), earliest. Big = H4>M15 + H1>M15.
  Small = M15>M5 + M15>M1 + M5>M1.

## Grounds
A fib zone: the pattern bottom (or pullback low) is in the widened zone, pattern formed after the zone touch.
B pattern: DB/top, IHS/H&S, flag, triangle, wedge (M162 Q4), completed by neckline body break (K28, K33).
C flip line: a support/resistance flip line (K36) within 0.5 x wave-frame ATR of that bottom (AI width).
Confirmation candle (K40-K42): pin bar, engulfing, or body >= 1.0 ATR in the trade direction, without an opposite
wick longer than the body; on the break bar or the entry bar.

## Lists (all with chart stop/target above)
- P-family (pattern break, same stop and target, only the grounds differ): B only / A+B / B+C / A+B+C; also "B all".
- Candle entries without pattern: A alone (first confirming candle of a zone visit), A+C (first confirming candle of a
  visit with a flip line at the low), C alone (line retest of `scan.py`).
- "Triple (material)" = A+B+C. "2 of 3" = A+B, B+C, A+C pooled. "Each alone" = A alone, B all, C alone.
- Current system: `zone_year2/check/own.py` E2 (stop x1.5, target 20%, as registered in confirm_2024).
  It breaks M257/M258; shown as it is.

## Random
1,000 draws. For each trade, entry-frame bars of the same year where daily and 4h agree with the same side, same stop
and target distances, same fill and exit rules. Report mean, 95th pct, one-sided p (share of draws >= the list) for
total pips and win rate. Second stick (edge_vs_random's): symmetric +-2 ATR, same random.
"Beats random" = p <= 0.05 on total pips in BOTH years. Entries are clustered, so p is optimistic.

## Before / after (defects)
Start from the repaired list; put one defect back at a time, and all together:
 (a) exits judged on bid for both sides (cost 0.4 pips subtracted);
 (b) line stop = min(pullback low, line) - 0.5 ATR, wick touch;
 (c) no confirmation candle required (K38/K41 removed nothing);
 (d) pattern first: patterns anywhere with the zone as a side note -> the list is "B all" (no zone condition);
 (e1) zone with no margin; (e2) flags/triangles/wedges not counted; (e3) Fibonacci end = the high the pull started
     from instead of the latest extreme (only where computable; else reported as not applicable).
No outcome is used to choose any rule. Nothing is added after seeing results without saying so.

Cards: 8 random repaired triple entries (seed 95), docs/research/round95/.

## Addendum: line strength (owner's request relayed during the work; written before computing these rows)
"Draw a line and see whether price bounces from it." Reported first.
CORE has no number for what a bounce/touch is (K19 open) - the definitions below are **AI assumptions**, except:
K23 (3+ touches strong, 2 or fewer weak; broken 3+ times weak), K36 (held twice), K17 (slanted line from the period's
extreme, end points 20+ bars apart, 2+ touches besides the end points), K24/K40 (reach the zone, then a reversal candle).
- Line frame H4 or H1 (entry M15, "big"), M15 (entry M5, "small"). M1 entries not done for this section.
- Buy form (sell mirrored). Horizontal level = each confirmed swing price (5 left / 5 right) of the last 250 line bars.
  Bounce = a confirmed swing (high or low) within 0.5 x line-frame ATR of the level; two bounces are separate only if
  price moved 1.0 ATR away in between. Count = 1, 2, 3+ (the defining swing is one).
- Slanted line: from the lowest confirmed swing low of the last 120 line bars to any later confirmed swing low 20+ bars
  after it, no body close 0.3 ATR under it between them. Bounce = separate confirmed swing lows within 0.5 ATR of the
  line, end points included: classes 2, 3, 4+ (4+ = K17's "2 touches besides the ends").
- Entry: price left the line by 1 ATR, returns within 0.5 ATR, then the first entry-frame confirmation candle (as above)
  closing above it, big-trend direction (daily, 4h, line frame). A body close 0.3 entry-ATR under the line cancels.
  One entry per (side, pullback low); the line with the most bounces wins a tie on the same bar.
- Stop: horizontal = body close 0.3 entry-ATR beyond the line; slanted = price 0.5 entry-ATR beyond the line (K53).
  Target = highest high since price left the line (recent opposite high). Gates K03, K06, K05. K56 (2R) shown as a
  separate row, not applied to the main line rows.
- "Holds" = symmetric +-2 ATR hit rate (independent of exits), beside the chart-exit result. Random as above.
- Fibonacci overlap: a 38.2 / 50 / 61.8 level of the current wave within 0.5 x line-frame ATR of the line (AI).
- Re-run of edge_vs_random "original line(htf)": scan.py line retests (6 ladders), RR>=2 and gates, sym +-1 and +-2 and
  chart exits, random matched by side/trend and also by side/trend/UTC hour (as the original was).
