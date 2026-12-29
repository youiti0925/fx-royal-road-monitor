# topdown (EXPERIMENT / 実験): daily -> H4 -> H1 candidate generator
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. Definitions: PREREG.md.

## Result: MUST-PASS FAILED. Stopped. No totals, baseline, trade list, per-trade pictures or cut-off check.
No number was changed after seeing this.

Right: daily leg 121.28 -> 131.35 (confirmed 5/20 JST), zone reached, H1 break on the same bar as the hand reading (5/30 21:00 JST), stop 127.34 (hand 127.35), T2 131.35.

| step | generator | hand reading | cause |
|---|---|---|---|
| C bottoms | 126.55, 126.68, 126.81, 126.86 | 126.36, 126.55, 126.68 | going back from the last low, the run stops because 126.55 is more than 0.5 ATR under the minor low 127.12 just before it; the 5/24 bottom is lost |
| C neckline | 127.425 | 127.58 | the 127.58 high is before the shortened run |
| E entry | 5/31 02:00 at 127.55 | 5/31 09:00 at 127.79 | "first bullish candle above the neckline" accepts a ~1 pip body; 7 hours early |
| F T1 | 127.58 (RR 0.15, so K56 skips it) | 129.78 | "nearest H4 swing high above entry" picks the closest one; hand skipped 127.58, 128.30, 128.94 |

So the 5/31 entry is produced, but 7h early, and the K56 filter would drop it.

Two points about the hand reading itself (facts, not changes):
- With the hand's own entry 127.79 and stop 127.35, the next H4 high 128.30 gives RR 1.15: under a "nearest target" rule K56 rejects the good example too. Which high counts as the "major" one (K57) is not written anywhere.
- K28 also asks the next candle to continue: the bar after the break closed 0.5 pip lower than the break close. Strictly, the good example fails K28.

Open definitions that differ from the hand reading (need a decision before a new PREREG; some are the owner's):
1. which lows belong to one bottom pattern (minor lows inside it must not cut it);
2. how big the confirming candle must be;
3. which opposite swing high is the target.

## Cautions
Development years, used many times. All sizes are AI assumptions (ASSUMPTIONS.csv). Weekly, H4/H1 direction, news, fundamentals are not looked at.

## Files
- code/td.py (generator + must-pass check), code/pics.py
- tables/mustpass.txt (diagnosis output)
- ../../docs/research/round151/mustpass_fail.png
