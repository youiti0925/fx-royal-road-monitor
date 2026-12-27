# Exits at chart places only: plan (written before any outcome of these cells was computed)

Why: M255/M256 (owner: a target set as N x the stop is meaningless; the two places are unrelated) and M257 (as relayed
by the task). Experiment, not a study of record (M230/M243); `study_gate.py` not passed. USDJPY, entries
2022-02-11..2024-01-31 only (`own.load()` keeps data < 2024-02-01). Years reported separately:
y1 = to 2023-01-31, y2 = from 2023-02-01. These years were already used to choose the entry (not unseen).

Entry: `zone_year2/check/own.py` (E2, s786) imported unchanged; same list for every cell. Its own filter still uses
the old 78.6% - 0.5 ATR level; that is part of the frozen entry, not of the exits here.

Words (buys; sells mirrored): a = wave start, z = wave extreme, C = signal bar close (all known at the signal bar).
"Just beyond" (one convention for every stop): place - (spread + 1 pip), spread = ask - bid at the close of the last
1m bar before the signal (floor 0.4). No ATR anywhere in the exits.

## Stops (where the idea is wrong)
| id | place | reason |
|---|---|---|
| P1 | 78.6% line z - 0.786(z-a) | material: beyond it the trend is void (doctrine fib-zone row, line 219) |
| P2 | wave start a | the wave itself is undone |
| P3 | lowest M15 low of the pullback so far (touch bar..signal bar) | the pullback has not ended |
| P1c | exit only when a wave-frame (H1/H4) bar CLOSES beyond the 78.6% line; disaster stop just beyond a | material's body-close wording |
| P2c | exit only when a wave-frame bar closes beyond a; no other stop (none was asked) | same |

## Targets (where price is expected to reach; no offset, the place itself)
| id | rule | reason |
|---|---|---|
| Q1 | z | the previous high; K57 real chart level |
| Q2 | lowest-priced confirmed M15 swing high formed between wave start and signal bar, with C < price < z; else z | first obstacle |
| Q3 | half at Q2, half at z, stop unchanged | partial at the obstacle |
| Q4 | at z, if the wave-frame bar closes past z, hold and trail under the wave frame's last push low until a bar closes through it | owner's direction rule |

Cells: {P1,P2,P3} x Q1..Q4 = 12 main; {P1c,P2c} x Q1..Q4 = 8 variants. Nothing else.

## AI choices (not in the material, not asked of the owner)
1. Spread + 1 pip as "just beyond" (given by the task). Close rules use the line itself (no offset).
2. Swing high for Q2: 5 bars each side (the project's frozen swing definition), only from the wave start on.
3. Q4: "reaches z" = first 1m after entry with exit-side price at z. Decision at that wave bar's close: close past z ->
   hold; otherwise take profit at market there. So Q4 has no resting order at z. Push low = last confirmed wave-frame
   swing low (5 each side) before the running high; it only moves up. The original stop stays.
4. Close-based exits are filled at the first 1m open >= bar end + 1 min.
5. R: risk = |fill - hard stop|. P1c uses the disaster stop distance. P2c has no stop, so the P2 just-beyond distance
   is used as risk (a loss can exceed 1R).
6. Skip rule (separate reading, K56 as a check): skip when (target - C) < 2 x (C - stop place just beyond).
   P1c uses P1, P2c uses P2. Q3 uses the average of its two target distances. Applied after the frozen dedup;
   a skipped visit is not re-entered later.

## Fills
Market at first 1m open >= signal + 1 min; buy at ask (floor 0.4), exit on bid; sells reverse; 0.5 pip extra per trade.
Stop and target in one minute = stop. Gaps through a stop fill at the open. If the price is already at/through the hard
stop at the fill: no trade (counted). Open at data end: closed at last price (counted).

## Reported per cell and year
n, win %, total pips, avg pips, worst loss, max drawdown pips (by exit), longest losing run, total R, median holding
hours, pips without best 5, long / short. Fixed lot = pips; fixed risk = R.
Random: a random eligible M15 bar (not the touch bar, same year) inside the same visit, exit rebuilt at that bar,
same draw across all cells, 1000 draws: mean, 95th percentile, p = share >= real. Skip reading: the rule is applied to
the random bars too (skipped = 0).
"Good" = pips > 0 AND above random mean, both years. "Strong" = also p <= 0.05 both years. Chance = the same counts
for each random draw treated as a fake entry. No cell is picked by total alone.
