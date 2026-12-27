# line_shape: LT bands + double bottom / top + neckline break. 実験 (EXPERIMENT), study gate not passed, nothing owner-approved
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 2 = from 2023-02-01.
Rules: PREREG.md (written before results, not changed). Run (in code/): python -B tally.py, pics.py, funnel.py. No separate checker.
**Sees:** LT's H4/daily horizontal bands, M15 (or H1) two lows/highs within 0.5 ATR, neckline close 0.3 ATR + next close, H4 state (noagainst only).
**Does not see:** Fibonacci, flip-line requirement, RR >= 2, confirmation-candle size, retest entry, D1/W1 wall, fundamentals, indicators, triple / head-and-shoulders / flags / triangles, slanted lines, shape width.

## Result in short (tables/rows.csv: 72 LS cells + 45 comparison cells; 10,000 units, spread + 0.5 pips)
- LS-all-hold (M15): 12 trades, 0W 12L, -923 pips, -92,255 yen (year1 -493, year2 -429). 0.12/week (target about 1).
- LS-all-tp: 12, 9W 3L, +69 pips, +6,911 yen (+21 / +48); without the 5 largest -97; random mean -35, p 0.31.
- LS-noagainst-hold: 10, 0W 10L, -710. LS-noagainst-tp: 10, 7W 3L, -17.
- LS-H1-all-hold: 2, 0W 2L, -287. LS-H1-all-tp: 2, 2W 0L, +139. LS-H1-noagainst: 0 trades.
- Funnel (tables/funnel.csv), M15: 4944 mark triples -> 915 lows within 0.5 ATR -> 56 at a band -> 53 correct side -> 22 broke the neckline -> 12 entries.
- Reproduced LT-all-hold 116 / -941 and ZT-hold +308 / -235. Cut-off check: all 14 LS entries identical (only 14 exist, not 20).
## AI's eye (docs/research/round123), owner has not judged
Clear shape at the line: #1 #4 #5. Small but acceptable: #2 #6. A person would likely not call it one: #3 #7 #8 #9 #10 #11 #12.
Strips 1 and 3 have no entry.
## Defects
1. Far too few trades; the band condition removes most shapes. FIX 2/3 (one open per band, same-minute) never triggered.
2. No minimum width: necklines 1-3 bars from a bottom count (#3, #9, #11, H1 #1). Materials give no number.
3. Entry is late (0.3 ATR close + next close): median reward/risk 0.31; in #2 and #8 the measured move was already passed at entry. Materials require RR >= 2 (K56), not applied.
4. LS-hold: all entries ended at the stop; the H4 swing exit never fired first (#3 was well in profit and came back).
5. LS-tp counts the nearer target; owner decision Q7 says the line. 9 M15 trades used the measured move although a band existed farther. The Q7 version was not computed.
6. Bands inherit all line defects of line_turn / watch_lines.
