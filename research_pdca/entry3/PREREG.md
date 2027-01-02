# PREREG entry3 (実験 / EXPERIMENT; study gate not passed, not the royal-road verification, nothing owner-approved)
観測専用 / READY通知不可 / 売買未使用.
Written before any E1 / E2a signal, count or result was computed. E2 / E3 results (line_shape, line_shape2, _small, _tiny) were already known.
Run once. No number search. Not changed afterwards. Data: USDJPY 2022-02-11..2024-01-31 only (used many times; confirms nothing).
Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
Question (owner, M339): after "where do you enter at a double bottom: 1 second bottom starts up / 2 neckline break / 3 break, return, bounce" the owner answered 「どれがいいの？」.

## Sizes (same bars and bands as built before; nothing changed)
big: H4 / daily lines, M15 shapes. small: H1 / H4 lines, M5 shapes. tiny: M15 / H1 lines, M1 shapes.
"a" = ATR14 of the shape timeframe, "A" = ATR14 of the line timeframe (as LS). Long is written; short is the exact mirror.

## Entries
- E2 = LS, unchanged (line_shape/PREREG.md): two known lows within 0.5 a, neckline = the high between, first close > neckline + 0.3 a, next close higher. Enter next bar open.
- E3 = LS2 retest, unchanged (line_shape2/PREREG.md): after E2's signal, within 12 bars back to the neckline, then a bar closing above it and up.
- E2a (diagnostic; NOT per CORE K28): the same shapes as LS; signal = the FIRST close after the second-low bar that is above the neckline (no 0.3 a, no next bar). Second low must be known by then, else dropped (counted). Enter next bar open.
- E1 (AI ASSUMPTION; NOT in the materials as an entry for this shape; goes against CORE K33, which says a double bottom without the neckline break is not an entry):
  1. L1 = a KNOWN swing low (marks B); H = a KNOWN swing high (marks B) after it (the "clear opposite swing", as LS S02). The second low need not be known.
  2. Dip low d = the lowest low of the bars after the H bar up to the signal bar t; |d - L1| <= 0.5 a (a at the d bar).
  3. Sign: bar t is after the d bar and is the FIRST bar after it whose close > the previous bar's high. If that first bar came before H was known, that dip low is lost.
  4. Band conditions of LS with d as the second low: support band known when the L1 bar opened, L1 and d inside [bottom - 0.25 A, top + 0.25 A], band still alive with that role at t,
     price came from above, no whole bar >= 1 A below the band from L1 to t, later shape on the same band needs both lows after the previous E1 signal.
  5. One E1 signal per first low. Enter next bar open. Stop = min(L1, d) - 0.5 a (owner Q6/M164: ATR x 0.5). Neckline = H's high.

## Targets (all exits also keep the stop and the line-frame swing-break exit of LS)
- N = the neckline (E1 only: for E2a / E2 / E3 price is already past it at the signal, so it is not counted).
- MM = neckline + (neckline - lower of the two lows).
- Q7 = the near edge of the nearest opposite-role band ahead (owner M162); if none, MM.
A target already behind the entry price = no target (held to stop / swing exit), as LS. Entry at or beyond the stop: no trade.
One open trade per band and one per direction per entry minute, applied per entry x target (LS FIX 2/3). "noagainst" variants are not run.

## Before counting (else stop)
big LS-all-tp 12 / 9W / +69; small E2-MM 46 / +88; tiny E2-MM 236 / -721. Also my copy of the shape function in "LS" mode must give exactly LS's signal list at all three sizes.

## Counting
3 sizes x 9 (E1 x N/MM/Q7, E2a, E2, E3 x MM/Q7) x (year1, year2, both) = 81 cells, plus 27 x 4 half-years = 108 cells.
Per cell: trades, wins (net > 0), losses, win rate, net / gross / cost pips, yen at 10,000 units, average win / loss, median stop, median reward-to-risk (trades with a target), trades without a target,
break-even win rate = |avg loss| / (avg win + |avg loss|), trades per trading day and per week, net without the 5 largest.
Costs: FXCM bid/ask (ask >= bid + 0.4 pips) + 0.5 pips. Random baseline: same count, buy/sell mix and holding time in shape bars, random start in the same year, costs paid, 1,000 draws, seed 123: mean, 95th percentile, p.
Owner targets printed beside: small wave several a day (M200), big wave about 1 a week (M202).
"Best" = largest net pips over both years for that size; "distinguishable from chance" only if p is small against the 9 cells tried at that size (p < 0.05 / 9) and both years positive.
Description only (uses later information, not a rule): E1 trades split by whether the same shape later gave an E2a signal; and E1 vs E2 pips on shapes where both traded.

## Cut-off check
20 random E1 signals (seed 123; 7 big, 7 small, 6 tiny): bands, E1 signal list up to t and both targets rebuilt with all bars after the signal bar removed; identical.

## Pictures (fixed before results)
Small size. Shapes = union of (direction, first low) over E1, E2a, E2, E3 signals, in time order of the first signal; n shapes, N = floor(n/6): shapes 1, 1+N, ..., 1+5N. One picture per shape with every entry that exists on it.
