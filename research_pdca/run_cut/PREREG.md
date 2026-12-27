# PREREG run_cut (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any RC exit, count or result was computed. entry3 results (same entries, targets MM / Q7) were already known.
Run once. No number search. Not changed afterwards. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
Owner (M344): 「自分が信じてる方向に伸びる分にはいいよ、逆にいったら引かないとだめだろ」.

## Unchanged from entry3 (research_pdca/entry3/PREREG.md)
Sizes, bars, bands, shapes, entries E1 (AI ASSUMPTION; not in the materials; against CORE K33), E2a (diagnostic; not per CORE K28), E2, E3, initial stop (low of the shape - 0.5 a of the shape frame),
entry at next bar open, costs (bid/ask, ask >= bid + 0.4 pips, + 0.5 pips), one open trade per band and one per direction per entry minute (applied per entry x exit, so trade lists differ between exits).

## RC (run and cut), long written, short is the exact mirror
- No take-profit. Level starts at the initial stop.
- Shape frame (M15 big / M5 small / M1 tiny), marks B (swing confirmed by a reversal of 2 x ATR14). A swing low "becomes known" at the close of the bar that confirms it (or replaces the last low with a lower one).
- Every swing low that becomes known at a shape-bar close after the entry minute gives candidate = low - 0.5 x ATR14(shape frame, at the low bar). Level = max(level, candidate). Never moves down.
  The low's own bar may be before the entry (it only became known after). "Higher low" = one whose candidate raises the level.
- At each shape-bar close after entry: first test close < level in force before this bar (K14: body close; a wick alone does not count; bid bars), then apply the lows that became known at this close.
  If broken: exit at the next bar's open (first minute after the bar; sell side uses ask).
- The initial stop stays active all the time (touch, minute bid/ask, gap filled at the open). No other exit; the line-frame swing-break exit of entry3 is NOT applied. Year end closes open trades.
## RC-fast (second version, sensitivity to swing size)
Same with marks C (1.5 x ATR14). Nothing else.

## Beside them
MM (entry3 near target) and Q7 (line target): entry3 code unchanged, incl. stop and line-frame swing-break exit. HOLD: stop + line-frame swing break, no target (the old hold exit).
E1 x N is not repeated.

## Before counting (else stop)
MM and Q7 rows for E1/E2a/E2/E3, all sizes and years, must equal entry3/tables/rows_*.csv (trades and net pips).

## Counting
3 sizes x 4 entries x 5 exits (RC, RCfast, MM, Q7, HOLD) x (year1, year2, both) = 180 cells; x 4 half-years = 240 cells.
Per cell: trades, wins (net > 0), losses, win rate, net pips, yen at 10,000 units, average win / loss, largest win, median holding time (clock), winners' mean and median MFE / initial stop distance,
gave-back = trades whose MFE reached >= 1 x initial stop distance and ended net <= 0, break-even win rate, trades per trading day and week, net without the 5 largest,
random baseline (same count, buy/sell mix, holding time in shape bars, random start in the same year, costs paid, 1,000 draws, seed 123: mean, 95th percentile, p).
MFE = best bid high (sell: best ask low) from the entry minute up to but excluding the exit minute, or the exit price if better.
Gave-back comparison with HOLD is given twice: HOLD's own trade list, and HOLD applied to exactly RC's entries.
"Distinguishable from chance" only if p < 0.05/20 (20 entry x exit cells per size) and both years positive.
Owner targets printed beside: small several a day, big about 1 a week.

## Pictures (fixed now)
Small size, E2 entries, exit RC: trades in entry-time order, n trades, N = floor(n/8): trades 1, 1+N, ..., 1+7N.

## Cut-off check
20 random RC trades (seed 123; 7 big, 7 small, 6 tiny, over all four entries): the entry signal rebuilt with all bars after the signal bar removed; every level step rebuilt with shape bars after the step bar removed;
the exit bar rebuilt with bars after the exit-signal bar removed; identical.
