# PREREG eye_test2 (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用. Fixed 2026-12-29, before any label exists.
Question: among mechanical candidates, do the ones the eye TAKES do better than the ones it PASSES?
(Earlier eye_test at 120 random moments: 116 "wait", so moments are now candidates.)

## Candidates
- USDJPY 2022-02-11..2024-01-31 only. Signals of zone_shape, unchanged: M5 double bottom/top, E2 (neckline break > 0.3 ATR, next close further).
- Reproduced first (assert in code): 560 E2 signals; R3x one-open-trade trades 259, +1,277 pips, RC+N.
- Candidates = every E2 signal with the R3x wave, retracement 0-78.6% (all four bands), stop not already passed at entry.
  No one-open-trade rule: 269. (Cap 280 with a fixed-seed draw: not needed.)
- Decision time = close of the signal bar. Entry = next minute open (= next M5 open), buy at ask, sell at bid.

## Pictures
- H4 8 weeks, H1 2 weeks, M5 last 120 bars (10 hours), bid, only M1 rows before the decision time. Two shape points circled, neckline, candidate side.
- Last close = 100.00, no dates, random half mirrored, shuffled names (seed 20261229). One labeling pass in file order; no re-labeling after scoring.

## Scoring (code/score2.py). Input: id, decision (take/pass), stop, target, grounds 0-3, reason
- Missing row or decision other than take/pass: left out of both groups, listed. A "take" with bad or missing levels stays "take" in (a) and has no trade in (b).
- (a) PRIMARY. Taken vs passed under RC+N (run_cut2, as zone_shape), each candidate alone: counts, win rate, net pips, yen (10,000 units), averages, median, year 1 / year 2.
  p = (1 + shuffles with mean(taken) - mean(passed) >= observed) / 10001, 10,000 shuffles keeping the number taken. One-sided.
- (b) Reader's stop/target (picture units -> real price; distances from the fill). M5 bars, first touch within 2880 bars (10 trading days), both in one bar = stop,
  gap through stop filled at the open, else close of the last bar. Spread (floor 0.4 pip) + 0.5 pip.
  Break-even win rate = L / (L + W), W = mean(target distance) - 0.5 pip, L = mean(stop distance) + 0.5 pip.
  Random take (10,000): the same number of candidates drawn without repeats from all 269; the reader's (stop, target) pairs, each as multiples of
  M5 ATR14 at its own signal bar, dealt to them at random; each drawn candidate keeps its own side, entry and ATR. p on net pips and on win rate.
- (c) by grounds count (take and pass; mechanical and own). (d) by mirrored flag.

## Reading the result
- "The eye adds something" only if (a) p < 0.05 AND the taken group is positive in net pips in year 1 and in year 2. Otherwise: not shown.
- (b) is secondary: reported with its random-take p. (c), (d) are descriptions; no claim from them.
- With few takes, a small edge cannot be seen.
