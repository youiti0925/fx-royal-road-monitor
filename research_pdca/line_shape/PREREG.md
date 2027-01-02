# PREREG line_shape (実験 / experiment; study gate not passed, not the royal-road verification, nothing owner-approved)
Written before any LS signal, count or result was computed. Not changed afterwards. No search over numbers. Run once.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 2 = from 2023-02-01.
"CORE Kxx" = research_pdca/materials/CORE.csv (quotes in SOURCES.md). "AI" = AI assumption (ASSUMPTIONS.csv).
Question: LT entered on a small M15 swing break and lost. Does adding the SHAPE ground (double bottom / top at the line) and fixing three LT defects change it? LT itself is unchanged and shown beside.

## Bands
Exactly LT's (line_turn/code/lt.py: lines, linking, role, life). Not changed.

## Rule LS (long = support band; short = exact mirror). Shape timeframe F = M15 (LS) or H1 (LS-H1, same rules with H1 bars, H1 marks, H1 ATR)
"a" = ATR14 of F. "A" = H4 ATR14 of the last H4 bar closed when the first low's bar opened.
1. Shape: at the close of F bar t the known marks B (ATR reversal x2, line_turn's K) end with low L1, high H, low L2 (in that order, L2 the last mark).
2. CORE K34: |L1 - L2| <= 0.5 x a (a at the L2 bar: AI). "clear opposite swing between" = H is a mark B swing (AI).
3. Band (change from LT: replaces the arrival state): a band with role support, known when the L1 bar opened; both L1 and L2 prices inside [bottom - 0.25 A, top + 0.25 A] (0.25 = LT's arrival width; "both near" AI). The band must still exist (shares a line) with role support at bar t.
4. FIX 1, correct side (change from LT): the last F close before the L1 bar that is outside [bottom - 0.25 A, top + 0.25 A] is ABOVE it (price came to support from above).
5. No whole F bar from L1 to t is >= 1 A beyond the band on the far (lower) side (LT's 1 ATR, only the far side: the rally to the neckline is part of the shape; AI).
6. Neckline = H's high (horizontal; CORE K35 allows horizontal or gently sloped; horizontal is AI).
   Break (CORE K33, K28): bar t-1 is the FIRST bar after the L2 bar whose close > neckline + 0.3 x a (a at that bar), and bar t continues: close[t] > close[t-1] ("next candle continuing" = higher close: AI).
   L2 must already be known at bar t (if the break happened before L2 became known, the shape is dropped; counted).
7. Entry: buy at the open of the first minute after bar t closes. This is a "breakout" entry (CORE K43); the retest entry is NOT built.
8. Stop (CORE K53 "a little outside the end of the shape"; owner decision Q6/M164: "a little" = ATR x 0.5): min(L1, L2) - 0.5 x a (a at the L2 bar; which ATR is AI). Dropped if price already traded to the stop between L2 and t.
9. One signal per shape. A later shape on the same band (shares a line) needs both its lows after the previous signal bar (AI). If one shape matches several bands: the band nearest the lower low (AI).
10. FIX 2 (change from LT): no new trade on a band (any shared line) while a trade from it is open. FIX 3: at most one entry per direction per entry minute (the first in the order: signal time, then distance to band).
    Both are applied per variant after the H4-state filter.

## Exits (same signals)
- LS-hold: stop, or H4 body close through the last known H4 swing low (LT-hold, same code).
- LS-tp: also a limit at the nearer of (a) measured move = neckline + (neckline - min(L1, L2)), (b) the near edge of the nearest band ahead whose role is opposite (resistance for a buy), bands as known at entry, no minimum distance.
  CORE K57 says "measured move, OR the nearest major opposite S/R": both are candidates, the nearer is counted. Note: owner decision Q7 (M162) says "when the two differ, use the nearest major line"; counting the nearer differs from it when the measured move is nearer (number of such trades is reported). A target already behind the entry is ignored; none left = as LS-hold.
  Fill rules as LT (spread, ask >= bid + 0.4 pips, +0.5 pips per trade, same minute: stop first).
## Variants
LS-all, LS-noagainst (skip if the H4 state by marks B at signal time is opposite), x hold / tp, x M15 / H1 = 8.
## NOT applied (materials' items left out; needs the owner before any claim)
Fibonacci axis (so this is NOT the triple of K29), flip-line requirement (K36), RR >= 2 filter (K56; per-trade RR is reported, not filtered), confirmation candle 1 ATR body (K40-K42), retest, D1/W1 wall (K10), fundamentals/events, indicators, triple tops, head-and-shoulders, flags, triangles, slanted lines.

## Before counting
LT-all-hold must give 116 trades / -941 pips and ZT-hold +308 / -235, else stop.
## Counting
8 LS variants x (year1, year2, both) x (all, buy, sell) = 72 cells; X0, PB1, ZT-hold, LT-all-hold, LT-noagainst-hold the same way = 45.
trades, wins (pips>0), losses, win rate, pips, yen (10,000 units), average win/loss, trades per week (owner target about 1), median stop, pips without the 5 largest, number stopped,
random baseline (1,000 draws: same side and holding time in M15 bars, random start in the year; mean, 95th pct, p), seed 123.
Big legs: the 107 of zone_turn_diag, random-start comparison as LT.
Cut-off check: 20 random LS entries (seed 123, M15 and H1 pooled) recomputed with all data after the entry time removed; signals and targets identical.
## Pictures
10 H4 strips with bands and every LS-all (M15) entry, stop, target. Close-ups: first trade in strips 1,3,5,7,9 and the 3 lowest LS-all-hold pips not already picked.
