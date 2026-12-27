# PREREG zone_shape2 (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any zone_shape2 count or result. Already known: zone_shape (R3x E2a zone 59 trades +854, 810 from the top 5, random p 0.012; R2x +76; E2 28 / +796).
Purpose: does that finding stand when nearby things are changed? NOT to pick a best variant. Run once. Closed list. Every row is reported.
Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).

## Base (zone_shape, imported unchanged)
M5 double bottom/top, E2a neckline break, H4 wave R3x (3 x ATR swings, void on H4 body close beyond 78.6%), with the wave side, second bottom/top at 50-61.8% of the wave, exit RC+N.
One open trade per wave across ALL depths 0-78.6% (as zone_shape); a zone is a filter on that list. So zone neighbours use the same trade list, and a shallow trade can block a zone trade.
Must reproduce first: E2a zone 59 / +854 and E2 zone 28 / +796, else stop.

## Rows (closed list). All rows use entry E2a; only the named thing changes.
0. base.  (printed for reference only, not counted: E2 zone; R2x zone = 2 x ATR swings)
1. wave swings 2.5 x ATR; 3.5 x ATR.
2. zone 45-65; 55-70; 40-55 (both ends included). 50-61.8 is the base.
3. shapes on M15 bars (same H4 wave); shapes on M1 bars (same H4 wave); H1 wave (3 x ATR on H1, void on H1 body close beyond 78.6%) with M5 shapes.
   The shape timeframe also sets the stop (0.5 ATR of that timeframe), the neckline close exit, the stairs and the random pool bars.
4. same base entries: RC only (no neckline exit); RC+N plus a take-profit at the wave's end (0% level = extreme before the second point); RC+N plus a take-profit at the measured move (neckline + (neckline - outer bottom/top)).
   AI ASSUMPTIONS: "RC+N stop" = all RC+N exits (neckline, stairs, far stop) stay on, the target is added; prior extreme as the natural target of a pullback is AI's reading, not quoted from the materials.
   Target = limit order: buy fills when bid high >= target, sell when ask low <= target, at the target (or the minute open if it opens beyond). Same minute as the stop: stop first. Target not ahead of the entry price: no target for that trade.
5. leave-out on the base: drop each of 8 three-month blocks (Feb-Apr, May-Jul, Aug-Oct, Nov-Jan; AI assumption: these give 8 blocks over the data, calendar quarters would give 9);
   drop the best single day (JST entry date with the largest summed pips); buys only; sells only;
   drop trades open at any time on UTC 2022-09-22 or 2022-10-21 (known intervention events; AI assumption; waves measured from those spikes are NOT removed).
6. list of every base trade: date, side, retracement %, planned loss, result, max favourable; count with max favourable >= +20 pips and with result >= +20.

## Per row
trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, year 1 (to 2023-01-31) / year 2, four half-years (2022-02-11, 2022-08-01, 2023-02-01, 2023-08-01), average win / loss, per week (5 x trades / weekdays), net without the 5 largest, MEDIAN pips per trade, share of trades that reached +2 x planned loss before exit, random baseline.
Planned loss = entry to neckline + 0.5 pips (RC only row: entry to far stop + 0.5; the neckline version is printed too).
Max favourable = best price on the exit side from the entry minute up to (not incl.) the exit minute, or the exit price if better, in pips, minus 0.5.
Random baseline (as zone_shape): per real trade 200 shape-bar closes (seed 123) from the same year where the same wave has the same direction and that bar's own low/high is in the row's zone; same stop, neckline and target distances; same exit; no one-open rule. 1,000 draws (seed 124). p = share >= observed.
Matrix is drawn per row from the row's own trades, so the base p can differ slightly from zone_shape's 0.012 (that run drew over all depths). Leave-out rows reuse the base row's matrix.

## Questions fixed in advance
Neighbour rows = sections 1-4 except base and reference rows (11 rows). Count: net > 0 in both years; median > 0; p < 0.05 / (rows of sections 0-5 = 24); net without top 5 > 0.

## Pictures
Base trades: 5 largest and 5 smallest result pips. docs/research/round143/win_1..5.png, loss_1..5.png.

## Cut-off check
20 random trades (seed 123) over all neighbour rows' trades and the base: shape from shape bars cut at the signal bar; wave and retracement from H4/H1 bars cut at the signal close; exit (with target) re-run with data after the exit minute removed. Identical.
