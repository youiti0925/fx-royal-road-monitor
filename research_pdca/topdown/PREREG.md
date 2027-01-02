# topdown PREREG (EXPERIMENT / 実験) — written before the code was run
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. One version only; no number search.
Written for buys; sells = the same code on price -> -price.

## Data
USDJPY FXCM M1 2022-02-11 .. 2024-01-31 (UTC). Bars built from bid. D/H4 roll at New York 17:00; H1 by the hour. ATR = Wilder 14 of that timeframe.
Decision time T = close of an H1 bar. Only bars / swings finished by T are used.

## Zigzag (D: 3.0 x ATR, H4: 2.0 x ATR, H1: 1.5 x ATR)  [AI]
Wicks (high/low). A swing high is confirmed by the first later bar whose low is >= k x ATR(that bar) below it (not the bar of the extreme itself); it is usable from that bar's close. Lows mirrored.

## A. Daily leg (K07, K08, K13)
Confirmed daily swing low L -> confirmed swing high H, with H >= highest high of the last 60 daily bars at the confirming bar (fewer if the data is shorter) [AI: 60]. One active leg at a time: the latest qualifying leg of either side [AI].
The leg ends when: a newer qualifying leg is confirmed; an H1 high goes above H; or a daily close below L-side 78.6% (K53, H - 0.786(H-L)).

## B. Zone (K09, K24, K31)
After the H1 bar that made the top: first H1 low <= H - 0.382(H-L). Band 38.2-61.8% (K31 says 50-61.8; wider band is [AI]). A gap below the band still counts as reached; the leg lives until 78.6% daily close.

## C. H1 pattern (K33)
H1 swing lows whose bar is at/after the zone bar and confirmed by T. From the latest low, go back while (later low >= earlier low - 0.5 ATR at the later low) [AI]. Need >= 2 lows. Neckline = highest H1 high from the first to the last of these lows. Height = neckline - lowest of these lows >= 3.0 x H1 ATR (at T) [AI: 3].

## D. Break (K28)
First H1 bar (pattern known at its close) with close > neckline + 0.3 ATR. One break per neckline bar per leg.
**K28 "next candle continues" is NOT applied** (task definition; deviation from the material).

## E. Entry (K40, K43). ATR A = H1 ATR at the break bar.
- E-break: open of the next H1 bar after the break.
- E-retest: within the 24 H1 bars after the break [AI: 24]: a bar's low <= neckline + 0.3A (touched); any close < neckline - 1.0A voids; the first bar from the touch on that is bullish (close > open) and closes above the neckline -> open of the next H1 bar. The candle must also fall inside the 24 bars.
The leg must still be active at T. The same side and T is taken once.

## F. Stop, targets (K53, K56, K57)
Stop: E-retest = lowest low after the break up to the signal bar - 0.5A; E-break = last pattern low - 0.5A.
T1 = the lowest confirmed H4 swing high (all history) above the entry price; if none, or above T2, T1 = T2 [AI]. T2 = H (leg top).
Always skipped: T2 <= entry, or entry <= stop. Main version also skips T1 distance < 2 x stop distance (K56); "no-RR" version keeps them.

## G. Exits
x1 all at T1; x2 all at T2; x3 half T1, half T2 with stop moved to the entry price after T1 (from the next M5 bar) [AI].
Entry at ask (buy) of the first M1 open of the entry hour; exits on bid M5 bars; ask floored at bid + 0.4 pips; minus 0.5 pips per trade (repo convention, run_cut2 / zone_year2). Stop and target in one bar = stop; gap through the stop = the open. Time limit: close of the 20th weekday trading date after the entry date [AI: K is silent]; end of data = close there.
One open trade per leg per (entry variant, exit, RR version).

## Must-pass (before any totals)
An E-retest signal with entry within 1 H1 bar of 2022-05-31 09:00 JST, buy, stop within 0.10 yen of 127.35, T1 within 0.10 of 129.78, T2 within 0.10 of 131.35 [AI: tolerance]. If not: report the rejecting step and stop. No number is changed.

## Totals
Years: 2022-02-11..2023-01-31, 2023-02-01..2024-01-31. yen = pips x 100 (10,000 units). Break-even win rate = avg loss / (avg win + avg loss). Trades/week = trades / (weekdays/5). Owner target (big wave): about 1 a week.
Random baseline: per trade, a random H1 open among hours whose active daily leg has the same side, same stop/T1/T2 distances, same exit and costs; 1,000 draws of the whole set (seed 20261229); p = share of draws with total >= the real total.
Cut-off check: every signal that became a trade is rebuilt with all data from T on removed; must match.
