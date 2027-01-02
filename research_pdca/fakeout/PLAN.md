# Fakeout / shake-out, stop places, exits, reverse (EXPERIMENT). Written before any number is computed.

Not a result of record (`study_gate.py` not passed; owner approval of charts missing). Measure only, no tuning.
USDJPY entries 2022-02-11..2024-01-31 (Y1 to 2023-01-31, Y2 from 2023-02-01); price rows from 2024-02-01 dropped at load.
Trades = the saved repaired lists `royal_repair/tables/trades_*.csv`, unchanged: triple (ABC), two-of-three, A, B_all, C;
big and small; Y1, Y2 = 20 cells. Baseline row is always shown beside every variant. Fill/exit/random rules = `royal_repair/code/run.py`.
ATR = 14-bar ATR of the entry frame at the entry bar unless said. Pivots 5 left / 5 right, last 250 bars (AI).

## 1. Shake-out
Losing trade = pips <= 0 and stopped out. (a) shake-out: after the stop exit, the exit-side price comes back to the entry
fill within N = 5, 20, 60 entry-frame bars (the bar of the stop counts as bar 0; the stop minute itself is not used).
(a2) of those, from the stop onwards reaches the original target before going 1x the stop distance beyond the stop
level (no time limit; same minute = fail). (b) otherwise true failure. Depth beyond the stop level before returning
(N=60): median, 75th, 90th in pips and ATR. Random baseline: the same share among stopped random entries.
Stop position vs line (the row's flip line, far edge), wave start, pattern extreme (`bottom`): in front / on (+-0.5 pip,
AI) / beyond. Rows without that reference are counted as "none".

## 2. Stop at chart places (target unchanged, same entries, no RR re-filter; touch stop)
S0 as now. S1 = line far edge - 0.5 ATR (only rows with a line). S2 = pattern extreme (rows without a pattern: the
pullback low) - 0.5 ATR. S3 = wave start - 0.5 ATR (line-only rows: wave start recomputed with the same M168 code).
Sell mirrored. Rows where a place is undefined are left out of that row and S0 is shown on the same subset.
Random: same year, daily+4h agree with the side, same stop and target distances. Geometric break-even = mean of
risk/(risk+reward).

## 2b. Best favourable move and exits by situation (stop = S0; places only, no multiples of the stop)
MFE = best exit-side move from fill until the stop level is hit (body-close stops: until that exit), in pips and as a
share of the target distance; wins are followed past the target until the stop level is hit.
Opposing place = the nearest price strictly between entry fill and target among: confirmed swing highs of the entry
frame and of one frame up (the ladder's wave frame), and support-turned-resistance flip lines (K36, near edge) of the
wave frame. (Sell mirrored.)
T1 take all there (none -> as baseline). T2 half there, rest to the original target with stop moved to the entry price
(this moves a stop after entry: conflicts with K52). T3 = T1 if any weak sign, else baseline. Weak signs:
w1 wave frame is a range: last two swing highs and lows are not higher-high + higher-low (K13; K11 range) - pivot width AI;
w2 the opposing place is closer than 1.0 wave-frame ATR - AI assumption (no number in the material);
w3 a daily swing high lies ahead within 3 ATR (K10; which ATR is not stated: wave-frame ATR = AI; round numbers left out).
Random: same pool and distances; the place and the signs are computed at the random bar itself.

## 2c. Take profit and reverse (extra 0.5 pip cost on every leg on top of the spread; baseline also shown with it)
R1 first leg = T1 (reverse only when it exits at the place). Reverse at the next entry-bar open; stop = place + 0.5 ATR;
target = the first trade's entry fill (AI reading of "original entry area").
R2 = R1 but only after a bounce sign: within the take-profit bar and 5 more, a bar that closes back below the place and
closes below its open; a bar closing above the place first cancels (AI definition; K14 body close). Enter next bar open.
R3 first leg = baseline; reverse at the original target (stop = target + 0.5 ATR, target = entry fill).
No reverse if the reverse open is already past its stop or target.
R4: reverse legs of R1/R2/R3 split: (against) daily and 4h still point the first trade's way at the reverse bar;
(not against) otherwise. Triangle entries also shown apart. Nothing dropped.
Random for a reverse leg: same side as the reverse, same year, same UTC hour, same "against / not" state, same distances.
"Turned" = reverse target reached before reverse stop.

## 3. Fakeout signs and re-entry
Break line = the pattern neckline (as drawn in royal_repair cards) or the flip line (line-only and A+C rows). No line: n/a.
Signs, on shake-outs (N=60) / true failures / wins:
F1 next bar after the break bar did not continue (K28); F2 a close back beyond the break line within 3 bars after the
break bar (K28 fakeout exclusion; 3 bars AI); F3 long wick against (opposite wick > body) on break or entry bar (K42);
F4 (at stop time only) the bar that hit the stop closed back on the right side of the stop level: wick only (K14).
K27's three signs are not measured (no numbers in the material).
Re-entry (AI assumption), once per stopped trade: within 20 entry bars from the stop bar, the first bar that closes on
the right side of the break line (no line: of the entry price is NOT used; row is n/a) with a body in the trade direction.
Enter next bar open; stop = lowest point from the stop to that bar - 0.5 ATR; original target; skip if open >= target.
Random: as section 2. Shown: re-entry leg alone and baseline + re-entry.

## Cards
6 drawn at random (seed 97) from the N=60 shake-outs of big+small two-of-three.
