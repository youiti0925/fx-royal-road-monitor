# Fakeout / shake-out, stop places, exits, reverse (EXPERIMENT)

Not a result of record (`study_gate.py` not passed, no chart approval). USDJPY entries 2022-02-11..2024-01-31;
Y1 = to 2023-01-31, Y2 = from 2023-02-01. Rules: `PLAN.md` (written first). Assumptions: `ASSUMPTIONS.csv`.
10,000 units: 1 pip = 100 yen. Two = two-of-three list, big / small waves. These years were used many times.
The system looked at: daily+4h+wave-frame direction, fib half zone, pattern, flip line, one reversal candle.

## Verdict
- Shake-outs are common, but about as common as after random entries. They are not a sign the entry was right.
- A wider stop at line / pattern places saves almost none of them. Wave-start stop saves about half, with much larger
  losses, and mostly breaks RR>=2 (K56).
- Early take-profit raises win rate and shrinks wins (not an improvement). Reversing there loses.
- No fakeout sign separated shake-outs from the rest. Re-entry: one good cell, not repeated in the other year.
- Nothing passes random in both years.

## 1. Shake-out (two-of-three): back to entry within 5 / 20 / 60 entry bars; "then target" = of the 60
- big Y1: 11 losses (-463p): 3 / 3 / 8 (-349p), then target 0. Random back-60: 56%.
- big Y2: 17 (-650p): 5 / 7 / 8 (-183p), then target 2. Random 53%.
- small Y1: 165 (-1704p): 30 / 62 / 95 (-821p), then target 26. Random 58%, then target 14% (actual 16%).
- small Y2: 164 (-1454p): 20 / 68 / 99 (-853p), then target 18. Random 58%, 13% (actual 11%).
Beyond the stop before returning (median / 75th / 90th, pips; ATR): big Y1 26/38/65 (1.7/3.9/5.1), Y2 8/16/18
(0.9/1.6/2.1); small Y1 4.5/7.7/13.7 (1.4/2.6/4.5), Y2 4.5/8.5/19.9 (1.7/3.0/6.1). The 0.5 ATR margin is smaller
than the median.
Stop position (small two, losers; shake-out/true): vs line in front 62/57, on 18/5, beyond 103/63, no line 11/10;
vs pattern extreme in front 92/53, on 22/13, beyond 80/69; vs wave start almost always in front (187/121).
Big two: vs line in front 8/6, beyond 7/5; extreme in front 10/2, beyond 6/10; wave start in front 16/12.
All lists: `tables/shake_*.csv`, `position_*.csv`.

## 2. Stop places, same entries, same target (S0 = baseline). "p" vs random with the same distances
big two Y1: S0 21: 10-11 47.6% +1089p (+108,910y) worst -52 DD 387 0.41/w, rnd 170/917, p .025, geoBE 20
- S1 17: 8-9 47.1% +620p worst -250 DD 274, p .18 (S0 on same 17: +965); S2 21: 8-13 38.1% +566p DD 393 p .21
- S3 21: 14-7 66.7% +1550p worst -250 DD 727, rnd 990/2378, p .28, geoBE 56
big two Y2: S0 23: 6-17 26.1% +762p (+76,160y) worst -70 DD 445 0.44/w, p .113
- S1 17: 6-11 +892p DD 275 p .050 (S0 same: +989); S2 23: 5-18 +260p DD 480 p .35
- S3 22: 14-8 63.6% +1323p worst -420 DD 1274, p .042, geoBE 54
small two Y1: S0 215: 50-165 23.3% -234p (-23,420y) worst -59 DD 299 4.2/w, p .84
- S1 162: 39-123 -462p (S0 same -314); S2 215: 53-162 -252p worst -84 DD 435; S3 209: 110-99 52.6% -842p DD 1464
small two Y2: S0 211: 47-164 22.3% -365p (-36,510y) worst -41 DD 508 4.0/w, p .76
- S1 154: 37-117 -255p (S0 same -254); S2 211: 50-161 -215p DD 408; S3 204: 107-97 52.5% +764p DD 571 p .068
Shake-outs turned into wins (Y1, Y2): big S1 0/6, 0/6; S2 0/8, 0/8; S3 4/8, 5/8. small S1 4/73, 3/72;
S2 8/95, 8/99; S3 42/92, 50/99. S3 RR below 2: 19/21, 21/22, 190/209, 178/204.
Full rows (all lists): `tables/stops_*.csv`.
The owner's card (round95 card_2, 2022-08-29 long): S0 -5.6p, S1 -8.5p, S2 -4.7p (all stopped), S3 +12.2p, T1 +1.8p.

## 2b. Best favourable move before the stop, and exits
Median best move, pips (share of target distance), two: wins (followed to stop level) big 351 / 599, small 73 / 87.
Shake-outs big 64 / 15 (27 / 16%), small 3.2 / 3.5 (17 / 13%). True failures big 36 / 39 (29 / 19%), small 7.0 / 3.6.
Nearest opposing place = median 6-7% of the way to the target (`tables/mfe_*.csv`, `exits_*.csv`).
- big Y1: base 10-11 +1089p | T1 19-2 90% +151p (+15,130y) worst -49 DD 60 p .21 | T2 18-3 +296p p .11 | T3 = T1
- big Y2: base 6-17 +762p | T1 16-7 70% +28p p .38 | T2 16-7 +393p (+39,330y) DD 143 p .011 | T3 16-7 +87p p .21
- small Y1: base 50-165 -234p | T1 151-64 70% -199p p .69 | T2 142-73 -232p | T3 = T1
- small Y2: base 47-164 -365p | T1 143-68 68% -123p p .37 | T2 132-79 -135p | T3 143-68 -84p p .22
Win rate near the geometric break-even of the near place (big 77 / 73%, small 74%): higher win rate, smaller wins.
T2 moves a stop after entry (conflicts with K52). Weak signs fire on 21/21, 22/23, 206/215, 204/211, so T3 is
nearly T1. w1 range = K13/K11 (pivot width AI); w2 place within 1 ATR = AI; w3 daily high within 3 ATR = K10.

## 2c. Take profit and reverse (0.5 pip extra per leg; "first" = T1 with that cost)
two, R1: big Y1 first 17-4 +141p, reverse 12: 4-8 -23p, combined 21: 17-4 +118p (+11,793y) p .24.
big Y2 first 15-8 +17p, reverse 12: 3-9 -40p, combined 13-10 -23p. small Y1 first 119-96 -306p, reverse 110: 31-79
-80p, combined 85-130 -386p (-38,610y). small Y2 first 102-109 -228p, reverse 94: 15-79 -96p, combined 75-136 -324p.
Turned (reached the entry price before place+0.5 ATR): 4/12, 3/12, 33/110, 22/94; the rest ran through.
R2 (after bounce candle): reverse 2-1 -20p; 0 trades; 7-13 -31p; 6-22 -53p.
R3 (at original target): reverse 1-6 +22p; 0-5 -32p; 2-18 -8p; 3-32 -36p.
R4: every reverse was against daily+4h (0 "not against" cases), so that group cannot be judged. Triangle entries:
R1 reverse 1-0 +6, none, 2-8 -8, 0-9 -11. Reverses skipped because the next open was already past stop/target:
7 of 19, 4 of 16, 40 of 150, 48 of 142. `tables/reverse_*.csv`.

## 3. Fakeout signs (CORE: K14, K28, K42; K27's three signs have no numbers and were not measured)
two, small: shake-out / true failure / win
- F1 next bar did not continue: 0/89, 0/77, 0/40 (the list already requires it)
- F2 closed back inside within 3 bars: 6/89 (7%), 3/77 (4%), 3/40 (8%)
- F3 long wick against: 35/194 (18%), 20/135 (15%), 12/97 (12%)
- F4 stop hit by wick only: 46/89 (52%), 43/77 (56%), n/a. Big: 8/9 vs 2/7 (too few).
Re-entry (rule in PLAN.md), leg alone: big Y1 0-8 -340p, Y2 4-6 +67p; small Y1 28-83 +435p (p .05), Y2 23-96 -193p
(p .71). Baseline + re-entry: big +749 / +828 (base +1089 / +762), small +201 / -558 (base -234 / -365).

## 4. Cells (one-sided p <= .05)
Stops 56 cells, 5 flagged (chance 2.8); exits 60, 6 (3.0); reverse 113, 4 (5.7); re-entry 36, 1 (1.8); baseline 20, 1.
No row flagged in both years. Lists overlap and entries cluster; nothing here is a confirmation.

## Limits
Stops / targets were recomputed from prices saved to 3 decimals: a few small-wave rows differ from royal_repair by up
to 4 pips per cell (`csv_mismatch`). Random matches stop/target distances, not the chart structure (T1 places and weak
signs are recomputed at each random bar; reverse legs match hour and higher-frame state).

## Cards
`docs/research/round97/card_1..6.png` (seed 97, from 210 small+big two-of-three shake-outs). Opened and checked.
2 of the 6 later reached the target; 4 have no horizontal line (pattern + half zone).

## Run
`code/fk.py big <scratch>`; `code/fk.py small <scratch>` (about 4 min); `code/cards.py <scratch>`.
