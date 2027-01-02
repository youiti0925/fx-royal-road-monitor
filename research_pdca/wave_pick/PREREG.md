# wave_pick: rules fixed before any count or picture. 実験 (no study gate, no trade results)
観測専用 / READY通知不可 / 売買未使用. USDJPY 2022-02-11..2024-01-31 only.
Swings: H4, "reversal of k x ATR14" (copy of triple_dir reversal). Known only from the bar that confirms them.
State is taken at each H4 close; each H1 bar uses the last H4 close at or before its own end.

- R1 (current, k=2): the last two known swings (low then high = up wave; high then low = down wave). No side from a trade exists here, so the latest completed leg decides (AI assumption). "Stale" = an H4 close beyond the start after the end; R1 still draws it.
- R2 (live leg, k=2): state = direction + start. End = most extreme H4/H1 price since the start.
  - Up wave dropped when an H4 close is below its start (mirrored). K14 body close; the H4 frame is an AI assumption.
  - Start moves forward to a later known swing low only when price has since gone above every high between the old start and that low (the push that made the new high starts there). Latest such low.
  - A pullback alone never changes the wave.
  - No wave: take the most extreme known swing of the opposite type formed after the dropped wave's start (dropped up wave -> a swing high -> down wave), if no H4 close has passed it. Until one is known: no wave.
  - Very first wave: the latest completed leg (as R1), if not already dropped.
- R3 (k=3): R2 with 3 x ATR swings.

Counts, over H1 bars: share with a valid wave (R1: exists and not stale); median size (pips) and length (days = H4 bars from start to end / 6) over valid bars; new waves per month (R1: either point changes; R2/R3: start changes); retracement of the current H1 close from the wave end: <0 (past the end) / 0-38.2 / 38.2-50 / 50-61.8 / 61.8-100 / >=100 (past the start).
Pictures: fortnights as dir_label (from the first Monday of 2022-04, 08, 12, 2023-04, 08, 12), seen at the last H1 bar of week 2 (end) and of week 1 (mid). Nothing later than the seen time is drawn.
Check: 20 random times (seed 123), wave identical when all later minute data is removed.
