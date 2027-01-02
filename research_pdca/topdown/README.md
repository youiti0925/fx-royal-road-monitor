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

## Version 2 (PREREG_v2.md; written after the v1 failure, before any totals): MUST-PASS FAILED again. Stopped. No totals.
- Now matches the hand reading: lows 126.36 / 126.55 / 126.68, neckline 127.58, break bar 5/30 21:00 JST, stop 127.34, T2 131.35.
- E (K42): the 08:00 bar (hand's confirming candle) has body 16.3 pips; 1.0 x ATR = 17.8. The next bar (body 41) triggers: entry 10:00 at 128.20.
- F (K56): risk 86 pips, measured-move T1 128.80 = +60 pips, RR 0.70 < 2. The main version drops the good example.
- Arithmetic only, not a run: at the hand entry 127.79, RR to 128.80 would be 2.3.
- The tension: waiting for a 1 ATR candle (K42) moves the entry away from the stop and toward the target, which RR 2 (K56) then rejects.
- Files: code/td2.py, code/pics2.py, tables/mustpass_v2.txt, ../../docs/research/round151/mustpass_v2_fail.png

## Version 3 (PREREG_v3.md; S = 1.0 ATR body, H = 0.5 ATR body, not in the materials): MUST-PASS FAILED. Stopped. No totals.
- H enters 2022-05-31 07:00 JST at 127.64 (2 h before the hand's 09:00; limit was 1 h). Its trigger is the 06:00 bar, body 12.0 pips (minimum 8.9).
- Everything else matches: stop 127.34, T1 128.80 (measured move), T2 131.35, RR 3.86, kept by K56.
- No single body size was searched. 0.5 lets an earlier candle through; 1.0 skips the hand's candle. The hand entry follows no body-size rule fixed so far.
- Files: code/td3.py, tables/mustpass_v3.txt

## Totals (PREREG_v4.md; must-pass RELAXED, not passed). 観測専用 / READY通知不可 / 売買未使用. 実験
Funnel: 10 daily legs, 9 reached the zone, 43 necklines with 2+ lows (all reach 3 ATR), 30 breaks.
E-break 17 signals -> 2 pass K56. E-retest H 15 -> 13 pass (11 trades). E-retest S 10 -> 5 pass (4 trades).

Exit all at T1 (x1), with K56 skip:
- E-break (S=H): 2 trades, 0W 2L, -253 pips (-25,275 yen), 0.02/week.
- E-retest S: 4 trades, 0W 4L, -237 pips (-23,747 yen), 0.04/week.
- E-retest H: 11 trades, 1W 10L, -500 pips (-49,966 yen), 0.11/week. The one win is the 2022-05-31 example used to build the rules; without it -615.
Owner target (big wave): about 1 a week. x2 / x3, no-RR, per year, random p (0.55-1.00): tables/results.csv.

Pictures (31, all trades): 14 of 31 have 4+ "bottoms" (max 16). Rule 3 lets a whole rising move count as one bottom pattern (e.g. t19, t24); a person would not mark it so.
E-break without K56 is positive (+141 / +867 / +415 for x1/x2/x3) but p 0.55-0.71 and that version breaks K56.
Cut-off check: 50 signal rows rebuilt with later data removed, 0 mismatches (tables/cutoff_check.csv).
Files: code/run.py, pics3.py, check.py; tables/results.csv, trades.csv, funnel.csv; ../../docs/research/round151/t01..t31, summary.png.

## Version 5 (PREREG_v5.md; written AFTER v4 totals and charts were seen) 観測専用 / READY通知不可 / 売買未使用. 実験
Changes: lows within 0.5 daily ATR (max 4), break within 10 trading days, leg skipped after a crash day. Relaxed must-pass met (same as v3-H).
With K56, x1: E-break 0 trades. E-retest S 1 trade, 0W 1L, -44. E-retest H 4 trades, 1W 3L, -15 (x2 +239, x3 +112); the win is the 2022-05-31 example; without it -131.
No K56, E-break: 3 trades, 3W, +308 / +1105 / +440 (x1/x2/x3); 3 trades only.
Frequency 0.01-0.04 a week against a target of about 1. tables/v5/, ../../docs/research/round151/v5/. Cut-off check: 13 rows, 0 mismatches.

## Version 6 (PREREG_v6.md; written AFTER v5 totals) 観測専用 / READY通知不可 / 売買未使用. 実験
Same v5 rules on D->H1, H4->M15, H1->M5. D reproduces v5 exactly. tables/v6/ (results_, trades_, funnel_, cutoff_), ../../docs/research/round151/v6/.
- Unique traded signals: D 9, B 19, S 80. Highest frequency 0.35/week (owner: big ~1/week, small several a day).
- E-break never passes K56 at any scale with the measured-move target.
- The direction filter as defined (close vs 20-bar average AND latest confirmed swing) is nearly self-contradictory: a confirmed swing high means price already fell 3 ATR. It agrees with the active leg on about 7% of bars: B 0 trades, S 1.
- Crash rule stops 26 of 58 legs (B), 114 of 245 (S).
- Cut-off check: D 13/13, B 29/29, S 30 of 125, 0 mismatches.
Code: v6.py, run6.py, pics6.py, check6.py.

## Version 7 (PREREG_v7.md; written AFTER v6 totals and charts) 観測専用 / READY通知不可 / 売買未使用. 実験
New direction rule (close vs 20 average and average's 5-bar slope), K56 also tested against the leg extreme (T2), crash rule on/off. Scales B and S.
Headline (fixed before the run: direction on, K56-T2, crash on, S, E-retest, x3): B 7 trades 2W 5L -129 pips; S 8 trades 2W 6L -96 pips. p 0.91 both. 0.07 / 0.08 a week.
The 2023-08-24 scene is now taken (H: +86 pips x3; S: +4). Cut-off check 30 per scale, 0 mismatches. tables/v7/, ../../docs/research/round151/v7/.
Code: run7.py, pics7.py. A few no-RR rows have a measured-move T1 behind the entry price (B 6 rows, S 6 rows); they are booked as a small loss.
