Cause found in the previous rounds (cut_fast, stop2pips, signal_rebuild; I looked at docs/research/signal_rebuild/sample_S2.png): every build enters LATE — after a bar has closed far from the line. In the S2 sample the double bottom is 133.92, neckline 134.13 (a 20-pip pattern); the machine bought at 134.42, eight hours after the break and 30 pips above the line, with a 54-pip stop. Owner M418/M420: 'you put the stop too far down', 'your entry is simply wrong'.
What this round changes: ONLY the entry price and when it is allowed — the entry is AT the line, when price comes back to it; if price has left, no entry.

# PREREG line_entry (実験 / EXPERIMENT; not the royal-road verification; study_gate NOT passed)
観測専用 / READY通知不可 / 売買未使用. Written 2026-12-29 before any detection or outcome of this folder. USDJPY 2022-02-11..2024-01-31
(development years, used many times). Nothing here is proof. Words below are for buys; sells are the mirror.

## Older studies with resting / level entries, and what differs here
- limit_entry (RESULTS_CSV): limit 0.25/0.5 ATR back from a daily/H4 signal. Not at a pattern neckline.
- line_shape*, zone_shape*, confirm_*: neck break / retest only at H4/H1 bands; entry after a bar close.  topdown: H1 neck retest behind daily/H4 gates.
- signal_rebuild (today): same detector, same patterns; S1/S2 enter at the market after a bar CLOSES. Here: resting order at the line itself.
- broad_outcome / cut_fast / stop2pips: one-bar entry; only exits/stops moved.

## Setting (signal_rebuild/code/signals.py, imported read only)
BIG: side = H4 Dow direction, patterns on M15. SMALL: H1 Dow direction, patterns on M5. Counter-move >= 1 ATR of the direction timeframe.
Double bottom / top or inverse H&S / H&S at the pullback end; neckline broken by a candle body.
PRIMARY break = K28 of the materials (close >= neck + 0.3 ATR and the next bar closes further) — signal_rebuild S1. The order can be placed only
when that is known, i.e. at the close of the confirming bar. SIDE BY SIDE (drops part of K28, needs the owner's permission to become the rule):
"plain" = first body close above the neck; order placed at the close of the break bar.

## Entries (fixed now)
- L1: resting buy AT the neckline. Filled in the first minute whose ask low <= neck (spread floor 0.4 pip), from order placement until the close of
  the N-th bar after the break bar. N = 12 (primary); 6 and 24 shown beside it, not for choosing. Fill price = neck (never better). Not filled = no trade.
  Cancelled from the close of a bar where the direction timeframe no longer points this way. Stop = pattern end (double: lower bottom; inverse H&S:
  right shoulder, K53) - 0.5 x ATR14 of the pattern timeframe at placement. If neck - stop > 3 x pattern height (neck - lowest point): no trade.
- L2: same order at a flipped level (K36, broad_scenes rule on the direction timeframe, evaluated at placement) whose broken edge lies inside the
  pattern (above the stop-side end, at or below the neck); several: the highest. Same stop, same 3x rule. None = no trade.
- L0 (comparison): signal_rebuild S1 and S2 on the same patterns (market entry after the bar close), same stop, same targets, same time limit.

## Targets and fills
+1R, +2R (symmetric signal test); MM = neck + pattern height (K57); PE = the extreme the pullback started from (as known at placement).
Full position, stop never moved. Time limit 3 trading days (both sizes). Cost 0.5 pip; buys exit on bid. Minute first touch; stop before target in
the same minute; gap beyond stop fills at the open. In the fill minute the stop counts, a target does NOT (the high may be before the fill).
A target not beyond the entry: left out of that target and counted. Trades overlapping the 2023-06-30..07-09 data hole: left out.
10,000 units, yen = pips x 100.

## Random baseline
Each trade: 1,000 random armed pattern bars of the SAME pullback, market entry at the next minute open, same stop distance and same target
distance in pips. p = share of draws (of the whole set) with mean pips (and win rate) >= the real one (+1 rule). Not a tradable baseline
(where a pullback ends is known only later).

## Facts
broad_scenes facts at the last closed H1 (BIG) / M15 (SMALL) bar before the fill are stored per trade. No filtering by them.
## Cut-off check
30 random trades (seed 20261229): data cut right after the fill minute; same order (time, level, stop, targets) and same fill must come out.
## Sample pictures (before counting)
Seed 20261229 picks a random moment; the first filled order after it is drawn (BIG and SMALL), cut at the fill bar. No outcome.
"Fixed the cause" = yes only if L1 entries are at the line with stops near the pattern AND L1 beats L0 and random with net pips > 0 in both years.

## Change of order (same day, before any outcome was computed)
Owner's rule passed on by the coordinator: the build is checked on pictures until it is right before anything is counted. This run STOPS after the
samples: 6 per entry type (3 BIG + 3 SMALL; first filled orders after a seeded moment), L0 drawn on the L1 patterns. No outcome table exists.
