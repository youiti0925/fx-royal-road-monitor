# Same entry rule on smaller waves: plan (written before any outcome was computed)

Experiment, not a study of record (M230/M243). `study_gate.py` not passed. USDJPY, entries 2022-02-11..2024-01-31,
data `< 2024-02-01` (`zone_year2/check/own.load()`); nothing later is read. Years reported separately.

## Entry: `own.py` with frames as parameters, nothing else changed
| row | direction frames (plus the wave frame) | wave frames | entry frame |
|---|---|---|---|
| B (reference) | D, H4 | H4, H1 | M15 |
| M | H4, H1 | H1, M15 | M5 |
| M-noH1 (M without H1 waves) | H4, H1 | M15 | M5 |
| M' | D, H4, H1 | H1, M15 | M5 |
| M'-noH1 | D, H4, H1 | M15 | M5 |
| S | H1, M15 | M15, M5 | M1 |
| S' | D, H4, H1, M15 | M15, M5 | M1 |

The forming wave bar is built from entry-frame bars; ATR in the stop is ATR14 of the entry frame; pivots 5/5;
half-pullback visit, 78.6% invalidation, E2 bar, `entry_row` filter and `once` dedup as in `own.py`.
Before any new number: B must give the same trades as `own.py` (56 / 78, +815 / +897 pips at next open, no extra).

## Exits (exactly three). Buys; sells mirrored. C = signal close, z = wave extreme, a = wave start
- E_frozen: L = z - 0.786(z-a) - 0.5 ATR(entry); stop C - 1.5(C - L); target C + 0.2(z - C).
- E_sym: stop C - A, target C + A; A = ATR14 of the wave frame, last closed bar at the signal.
- E_extreme: E_frozen stop, target z.
The entry list is the same for all three.

## Fills
Buy at ask (spread floor 0.4 pip), exit on bid; sells reverse. Stop and target in one minute = stop; gaps fill at the open.
Main reading: first 1m open >= signal close + 1 min (row S, S': the next 1m bar, i.e. first 1m open >= signal close),
+0.5 pip per trade. Also: the same fill with no extra cost. For S, S' a stricter fill (signal close + 1 min, +0.5) is shown
for reference only (not used for flags). Price already at/through the stop at the fill = no trade (counted).
Open at data end: closed at the last price (counted). R = net pips / |fill - stop|.

## Reported per row, exit, year
n, per week and per day (= per week / 5) beside the owner's targets (big: once a week; small: several a day),
win %, geometry win % (mean stop/(stop+target), distances from C), total pips, total R, avg R, max drawdown R and pips
(exit order), worst loss, longest losing run (entry order), median target and stop pips, share of targets < 3 x the spread
at the fill. Random: a random eligible bar (ok, `entry_row` valid, same year) inside the same visit, same stop/target
distances from that bar's close, same fill; 1000 draws; mean, 95th percentile, p (share >= real), for pips and R.

## Flag (decided now)
A row x exit (B is reference) is flagged only if, on the main reading, in BOTH years total pips > 0, total R > 0, and both
are above the random mean. p <= 0.05 is noted, not required. Cells looked at: 18 new (6 rows x 3 exits) + 3 reference.
Chance: count how many cells a random draw would flag (same seed per trade across the three exits).

## Only for flagged cells
Union with row B under the same exit E_frozen for B: walk by entry time, skip a candidate whose visit interval overlaps the
visit interval of an already kept same-side trade (one position per wave; no chaining through skipped ones). Yearly pips
and R; compounding (1 + f R) at f = 1% and 2%, ordered by exit; growth per year and worst drawdown. Overlapping positions
are treated sequentially, which understates real simultaneous risk.

---
# Addendum: the larger wave (written before any outcome for these rows was computed)

Reason: costs matter least on big waves. Owner: "もっとでかいところ狙えるポイントもある" (its exact meaning has not been asked;
reading it as "a larger wave with the same rule" is an AI assumption). Same window, data `< 2024-02-01`, same generalised code.

| row | direction frames (plus the wave frame) | wave frames | entry |
|---|---|---|---|
| L | W, D | D, H4 | H1 |
| L2 | D, H4 | D, H4 | H1 |
| B (reference) | D, H4 | H4, H1 | M15 |

Weekly bars: NY 17:00 week, pivots 5/5 as everywhere, usable after the week ends. No price data before 2022 is opened, so the
weekly direction is first known 2022-09-04 21:00 UTC (checked before outcomes; it is up until 2023-01-15, down afterwards
through 2024-01). L counts only from 2022-09-05: about 21 weeks in year 1 and 52 in year 2 (73 in all).

Exits: E_frozen, E_sym, E_extreme (as above), E_hold5 and E_hold10 = no target; frozen stop; else close at the last 1m price
of the 5th / 10th NY trading day after the entry day. Data ending first = closed at the last price (counted open_at_end).
Main reading: 1 min delay, +0.5 pip. No swap/rollover cost is modelled (it matters for multi-day holds).

Reported per row, exit, year as above (no geometry win rate or target size for E_hold), plus long/short split.
Random, 1000 draws each, same stop/target distances or holding rule as the real trade:
(a) random eligible H1 bar (B: M15) inside the same visit;
(b) "direction day": random entry-frame bar close in the same year where the row's direction frames agree with the trade's side;
(c) "trend only": random entry-frame bar close in the same year, same side as the trade, no condition.
Fewer than 20 trades in a year = no conclusion possible for that row, whatever the numbers. Cells: 2 rows x 5 exits = 10 new
(B's 5 are reference). Flag rule as before (both years positive pips and R, above (a)).
