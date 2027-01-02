# Clean version v2 of the confirmed entry: plan (written before any v2 outcome was computed)

Experiment (M230/M243), not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY, entries 2022-02-11..2024-01-31, data read < 2024-02-01 (`own.load()`). y1 = to 2023-01-31, y2 = from 2023-02-01.
Both years already chose the old entry (not unseen). "Old" = `zone_year2/check/own.py` E2/s786, unchanged.

## v2 (written for buys; sells mirrored on mirrored bars)
1. Frames M15, H1 as before. H4/D: New York 17:00 boundaries; the bucket made of the Friday 17:00 minute is dropped
   (D, and the same artefact in H4).
2. Direction per H1/H4/D: one state, `own.direction()` unchanged (up until a close below the last confirmed low before
   the running high; down until a close above the last confirmed high before the running low). Swings 5/5, ties as own.py.
3. Wave (H4 and H1, only while that frame is up, re-read every M15 bar):
   - start = the protected low: last confirmed wave-frame swing low before the running high (running high includes the
     unfinished wave bar; if it makes the new high, the latest confirmed low).
   - the start must not be older than the extreme low of the preceding down leg (only after the turn). Otherwise no wave.
   - end = highest high from the start bar to now (unfinished bar included). Never a high from before the start.
4. One wave = one start. A higher high extends the same wave (end and 50% level move). Each (start, end high) is one
   pullback. A new high after a visit starts a new pullback that may be entered again (AI reading of "once per pullback").
5. A pullback that had a visit (or was discarded) and disappears or changes start is used up; it never comes back.
6. Visit: first M15 bar after the end bar whose low <= 50% level (only bars on which the wave is already known). Touch bar
   must have D, H4, wave frame all up, else that pullback is discarded (unchanged from old).
7. The pullback is dead once any M15 low is below the wave start, or ANY wave-frame bar closed since the end bar is below
   end - 0.786 x (end - start).
8. Signal: a later M15 bar of the visit with D, H4, wave up, close > open and close > previous close.
   Signal is invalid (skip, try the next qualifying bar) if close <= stop place or close >= end, or the fill
   (first 1m open >= signal + 1 min) is at/beyond the stop or target of X2. The old 78.6% - 0.5 ATR price check on the
   signal bar is NOT used (no ATR in the v2 entry). One entry per pullback.
9. Overlapping visits per side: old rule (`own.once`) unchanged, but on the same bar the H4 wave wins over H1.
10. Stop place = wave start - (spread + 1 pip).

## Exits (1m delay, +0.5 pip, bid/ask, spread floor 0.4; stop first in a shared minute)
- X0 frozen: L = end - 0.786(end-start) - 0.5 ATR14(M15); stop = C - 1.5(C-L); target = C + 0.2(end-C). The only use of
  ATR in v2 (Wilder, seeded with the mean of the first 14 TR). If C <= L the exit is undefined: no X0 trade (counted).
- X1: stop place; half at the nearest (lowest) confirmed M15 swing high between wave start and signal with C < price < end
  (else end), rest at end.
- X2: stop place; all at end.
- Fill at/beyond that exit's stop or target: no trade for that exit. Open at data end: closed at last price.
- Fixed lot = pips. Fixed risk: R = pips / |fill - stop|.

## Ablation steps (each alone on old, and cumulative 1..11; cumulative 11 = v2)
S1 lines: start = protected low after the turn, end = highest high since start (old odd 3, 5)
S2 one wave = one start: a change of start ends the visit (odd 4)
S3 no re-entry of a disappeared/used pullback (odd 1, 2)
S4 dead below the wave start (odd 6)
S5 78.6% close checked on all wave bars since the end (odd 7)
S6 a failed signal bar does not kill the visit (odd 8)
S7 no trade if the fill is beyond stop or target (odd 14)
S8 H4 wins a same-bar tie (odd 12)
S9 New York daily bars, no one-minute Friday bar (odd 15)
S10 Wilder ATR seeding (odd 16)
S11 drop the 78.6% - 0.5 ATR price check on the signal bar (stated trigger only) -- not in the 16; needed so v2 has no
    ATR in the entry. Before S11 that check still applies.
NOT changed (stay as old): odd 9 (touch without direction agreement discards), 10, 11 (overlap rule by visit, per year),
13 (target gap bonus only on the fill minute).

## Reading
Per year and exit: n, per week (target 1/week), win %, pips, worst, max drawdown pips (closed trades), R, pips without
best 5; random = one random M15 bar of the same visit that passes the version's price filter (not the touch bar, same
year), exit rebuilt, same draw across exits, 1000 draws: mean and p = share >= real. "Keeps the edge" = v2 pips above the
random mean in both years, with p shown. No choice by total alone. Shared trades = same side and same signal time.
Pictures: 6 only-old + 6 only-v2, seed 88, before-picture only, stop/target drawn = X2 places.
