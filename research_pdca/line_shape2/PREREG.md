# PREREG line_shape2 (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
Written before any line_shape2 entry, count or result was computed. LS results (line_shape) were already known. Run once. No number search.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing). Year 2 = from 2023-02-01.
LS itself (bands, shapes, break, stop, fixes, costs, H4 swing exit, H4 state) is imported unchanged from line_shape/code/ls.py and shown beside.
Before counting: LS-all-hold must give 12 / -923 pips and LS-all-tp 12 / 9W 3L / +69, else stop.

## LS-Q7 (same signals and entry rule as LS)
Target = near edge of the nearest band ahead of the entry whose role is opposite (resistance for a buy), bands as known at entry (the same object LS-tp used as candidate b).
If such a line exists it is the target, whether nearer or farther than the measured move. If no line is ahead: measured move if ahead (the two cannot "differ" then: AI reading). Neither: no target (as hold).
Stop and H4 swing exit as LS. FIX 2/3 applied per variant as LS, so a longer-held trade may block a later signal (reported if entries differ from LS).

## LS-retest (same shapes and confirmed break bar t as LS; entry differs)
Owner decision Q5 + K43 + doctrine step retest_second_wave: come back to the neckline AND bounce, then enter. Long (short = exact mirror), F = shape timeframe:
1. Wait over F bars u = t+1 .. t+12 (12 = AI).
2. Cancel if the low of any bar up to u reaches the LS stop ("stop hit first").
3. "Returned" = some bar in t+1..u has low <= neckline (no tolerance).
4. "Bounced" = the first bar u, at or after the first returned bar, with close > neckline AND close > open (AI). Entry = open of the first minute after bar u closes.
5. None within the 12 bars: no trade. Entry at or beyond the stop: no trade.
Stop = LS stop (unchanged). Recorded, not filtered (K43 says ideal): depth = (highest high from bar t-1 to the bar before the first returned bar - lowest low from first returned bar to u) / ATR14 of F at bar t-1; dip below neckline = (neckline - that lowest low) / same ATR; number of separate returns.
LS-retest-mm: target = measured move (neckline + (neckline - lower low)) if ahead of entry. LS-retest-Q7: target as LS-Q7.
One open trade per band and one per direction per minute, in order of entry time (as LS FIX 2/3).

## Variants and counting
New: {Q7, retest-mm, retest-Q7} x {all, noagainst} x {M15, H1} = 12. Old beside: LS {all, noagainst} x {hold, tp} x {M15, H1} = 8. Headline = M15 all.
Each x (year1, year2, both), sides pooled: trades, wins (pips>0), losses, win rate, pips, yen at 10,000 units, average win/loss, median stop, median reward-to-risk at entry, trades per week (target about 1),
random baseline (LS method: 1,000 draws, same side and holding time, random start in the year; mean, p; seed 123), and the subset with reward >= 2 x risk (K56), shown separately, description only.
Also described: how many signals had no retest and why, and what LS-tp/Q7 did on those (description).
Cut-off check: LS's own check, and every retest entry recomputed with bars after the bounce bar removed.

## Why so few (description only, no trading, no rule)
M15 shapes with two lows within 0.5 ATR (915). For each not at a band: distance = the smallest, over bands, of how far the worse of the two lows is outside [bottom, top], in H4 ATR (LS accepts <= 0.25). Bands known when the L1 bar opened; (a) role on the right side, (b) any role.
H4 swing points = marks B (ATR x2 reversal) on H4, confirmed by then. "At a swing point" = both lows within 0.25 H4 ATR of one point. Shown for: any point so far (either kind), and only the last 6 points (AI).
Chance level: the same test with both lows shifted +2 ATR and -2 ATR (average).
