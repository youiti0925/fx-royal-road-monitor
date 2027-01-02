# Stop-loss study (experiment only; written BEFORE any outcome was computed here)

Permission: owner M230 / M243 (outcomes for USDJPY 2022-02-11..2024-01-31 only). Not a study of record;
`study_gate.py` is not passed. No data after 2024-01-31 is used.

## Entries
Main-line original method (`reversal` + `line_htf`), `scan.find` unchanged, gate `tables.BASE` (reward >= 2x current
stop etc.), daily and 4h both in the trade direction. Ladders separately: H4>M15, H1>M15, H1>M5, M15>M5, M15>M1,
M5>M1. One entry per (ladder, side, pullback low). Year 1 = 2022-02-11..2023-01-31, year 2 = 2023-02-01..2024-01-31.
Alternatives never re-select entries; only the stop moves. Target = list target (never moved).

## Fills (as `experiment_1y/check/mine.py` mode ask)
Enter at next 1m open (buy ask / sell bid); exit on the other side; gap through stop fills at the open; stop and
target in the same minute = loss. Real spread, no extra cost (a 0.6 pip extra column is also given).
Trades undecided at the end of data are excluded from win rate and pips, and counted.

## Definitions
- usual holding time H = median entry-to-exit minutes of resolved trades (current stop, list target), per ladder.
- "stopped then went my way": stopped by the current stop, then the list target is touched within 2H of ENTRY
  (second reading: within 2H after the stop). Overshoot = worst price beyond the stop from the stop minute until the target.
- No-stop excursion: limit 5H from entry. "Eventual winner" for level X (1R, 2R, list target; R = current stop
  distance from the signal close) = level touched within 5H; MAE = worst price before that minute, from the signal close.
  Saved share = eventual winners whose MAE stays short of the alternative stop. Minute of the target touch counts as adverse first.
- "Usual" trading minutes are data minutes (weekends do not count).

## Stop placements (buy side; sell mirrored). a = entry-frame ATR14 at the signal bar
- cur: stop_ref - 0.5a (stop_ref: IHS right shoulder, DB lower bottom, LINE min(pullback low, line))
- head: IHS head - 0.5a (DB and LINE: same as cur)
- htf: last confirmed higher-frame pivot low (5+5) below the signal close - 0.5a
- fib786: top - 0.786*(top - last confirmed higher-frame pivot low before the top) - 0.5a; if not below the signal close, cur
- neck1 / neck15 / neck2: neckline (or broken line) - 1 / 1.5 / 2a
- buf05 / buf1: cur - 0.5 / 1 x (a + spread)
- close (extra, material reading "body break"): exit at the next open after an entry-frame candle CLOSES beyond
  stop_ref (LINE: the line); no intrabar stop.
9 alternatives + cur, on 6 ladders = 60 cells. All the 0.5a buffers and the "spread-adjusted ATR = a + spread" are AI assumptions.

## Controls
- random: random entry-frame bar in the same year where daily and 4h agree with the side; same stop and target
  distances as the paired real entry; 1000 sets (same random bars for every placement). "close" uses the same distance below.
- width shuffle: real entries, stop distances (in ATR) shuffled between trades of the same ladder and year, 1000 times.
  Tests whether the PLACE matters beyond the width.
- chance count: apply "beats random mean in both years" (and "... and positive in both") to each random set itself;
  the distribution of passing cells out of 60 is what luck gives.

## Pictures
seed 85, ladders with M15 or M5 entry frame: 6 losers where the target was reached after the stop, 6 other losers.

## Added AFTER the first results (marked so)
- `askfix`: shorts only, stop moved out by the signal-time spread (code computes the stop on bid, but a short is
  stopped on ask). Longs unchanged. 66 cells in total.
