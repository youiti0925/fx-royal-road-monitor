# line_shape2: LS with the owner's Q7 target and a neckline-retest entry. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing).
Rules: PREREG.md (written before results; LS results were already known; not changed). Run in code/: python -B tally.py, why.py, pics.py. No separate checker.
**Sees:** LT's H4/daily bands, M15 (or H1) double bottom/top, neckline break, return to neckline + bounce. **Does not see:** Fibonacci, flip-line requirement, RR >= 2 filter, confirmation-candle size, news, D1/W1 wall, indicators, other shapes, slanted lines, K43 depth/return count (recorded only).

## M15, all (10,000 units; 1 pip = 100 yen). Reproduced: LS-all-hold 12 / 0W 12L / -923; LS-all-tp 12 / 9W 3L / +69
- LS-Q7: 12, 2W 10L, -682 pips, -68,151 yen (year1 1W4L -372; year2 1W6L -309). Avg win +45.5 / loss -77.3, median stop 73.1, median RR 3.01, 0.12/week, random mean +14 (p 0.95). RR>=2: 8, 0W 8L, -534.
- LS-retest-mm: 7, 5W 2L, +86, +8,624 yen (year1 2W0L +88; year2 3W2L -2). +37.7 / -51.2, stop 73.5, RR 0.56, 0.07/week, random -4 (p 0.28). RR>=2: none.
- LS-retest-Q7: 7, 2W 5L, -231, -23,118 yen (year1 1W1L -67; year2 1W4L -164). +61.6 / -70.9, stop 73.5, RR 2.92, 0.07/week, random +33 (p 0.84). RR>=2: 6, 1W 5L, -273.
- Owner target for trades: about 1/week (big waves).
- noagainst / H1 variants and all cells: tables/rows.csv (20 variants x year1, year2, both = 60 cells). H1 retest: 0 trades.
- M15 12 signals: 7 retested, 4 never returned in 12 bars, 1 returned without bounce. H1 2: none returned.
- Same 7 shapes: breakout-entry LS-tp +112 (6W1L), retest-mm +86 (5W2L).

## Why so few (tables/why_so_few.csv; description only)
915 M15 shapes: 56 at a band, 4 too early, 855 not. Distance to nearest right-role band (H4 ATR, median ATR 50 pips): 0.25-0.5: 50, 0.5-1: 81, 1-2: 129, 2-3: 110, 3-5: 169, >5: 316 (102 with no such band). Median 3.6.
H4 swing points (B): not-at-band shapes at one of all known points 453/855 (chance 461); at one of the last 6: 136/855 (chance 158). At-band shapes: 50/56 (chance 28), 34/56 (chance 8).

## Pictures (docs/research/round124/retest_1..7.png), AI's eye, owner has not judged
Clear: #1 #2. Small but acceptable: #3 #7. Doubtful or not a shape: #4 #5 #6.

## Defects
1. Far too few trades. 2. K43 depth is ambiguous: from post-break extreme 1.2-4.8 ATR (0 of 7 inside 0.3-1.0); as dip past neckline 0.01-0.67 (4 of 7).
3. Q7 lines can be 315 pips away with a 28-pip stop (#5); the H4 swing exit never fired first, so LS-Q7 ends at the line or the stop.
4. No news filter (#3: one US CPI bar reaches target A and stop). 5. Shapes across a weekend or a few bars wide count (#4, #5). 6. All LT/LS band defects inherited.
