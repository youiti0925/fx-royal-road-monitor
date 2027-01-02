# DRAFT — forward paper test (not registered, not to be run without review)

Label: experiment. `study_gate.py` not passed; chart not approved by the owner. No orders, no notifications.

## Countermeasure chosen
**None — keep the old shape unchanged.** No filter beat random removal on both shapes (`README.md`).

## Rule (frozen)
USDJPY. Entries = `zone_year2/check/own.py` E2/s786; exit = X0. Written for buys, sells mirrored.
- M15 entries; wave frames H1 and H4 (H4 and D on New York 17:00 boundaries, own.py's bars, unchanged).
- Direction (`own.direction`, swings 5/5): D, H4 and the wave frame all up.
- Wave and visit as in `own.detect`: first M15 bar reaching the 50% level of the wave; the pullback is discarded if a
  wave bar closes below the 78.6% level.
- Signal: the first later bar of the visit with the three frames up, close > open and close > previous close. If that
  bar fails the price check there is no entry. Overlapping visits per side: `own.once`.
- Fill: first 1m open at least 1 minute after the signal close, plus 0.5 pip cost; bid/ask, spread floor 0.4.
- L = end - 0.786 (end - start) - 0.5 ATR14(M15). Stop = C - 1.5 (C - L). Target = C + 0.2 (end - C).
  C = signal close. Stop wins a shared minute. No entry if C <= L.
- 10,000 units, fixed. Swap recorded from the broker statement where available.
Before starting: one script that reproduces dev old X0 = 56 + 78 trades, +766 / +811, and is then frozen by commit.

## Period
Only prices after the commit that freezes this file and the script. Weekly append, no re-run of past weeks with new code.
Judged once, when both 52 weeks and 60 trades have passed (dev rate 1.3 a week). No early stop for success.

## Pass (all of these; AI assumptions, to be reviewed)
1. Total pips after costs > 0.
2. Above the mean of 1,000 random entries (random M15 bar under the same direction condition, same stop and target
   distances, as in `confirm_2025/PREREG.md`), with p <= .10.
3. Win rate above the share the stop and target distances give by themselves (mean of per-trade d_stop/(d_stop+d_target)).
Report in the owner's layout: entries, wins, losses, win rate, pips, yen, worst, max drawdown, shorts, longs, per week
(target about 1). Missing source weeks are listed.
Stop and review (not a verdict) if closed-trade drawdown exceeds 250 pips (dev: 84).

## Shadow log (recorded, never vetoing)
For every entry also store the K3, M3 and K2+M3 flags (`countermeasure/PLAN.md`). At the end compare each with random
removal; a flag counts only with p <= .05. They are the only three that counted on old X0, and only weakly.

## To settle before registering
- The near target means a high win rate with large losses relative to wins; the owner's meaning of the 70% target is
  still unconfirmed.
- At 60 trades this test can only detect a large edge.
