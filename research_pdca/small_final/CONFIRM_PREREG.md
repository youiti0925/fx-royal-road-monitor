# CONFIRM_PREREG — one rule, one run(実験 / EXPERIMENT。study_gate 不合格。王道の検証ではない。観測専用 / 売買未使用)
Written after development, before any confirmation. NOT RUN by the writer.

## Read first
- Development result of this rule: year 1 (2022-02..2023-01) +5875.0 pips; year 2 (2023-02..2024-01) -719.4 pips. The year-2 check FAILED. Both years were used many times.
- Year 1 profit is Mar+Apr 2022 (+6128); the other months sum to -253. Random entries with the same side/stop/exit did as well in year 1 (p 0.32) and better in year 2 (p 0.98).
- The confirmation period was used once before, for another shape. It is not a clean period.
- 45 required items: in 2, part 14, no 29 (CONDITIONS_USED.csv). Exit moves the stop and has no target: conflicts with CORE K52, K56, K57.

## Period and pass line (fixed now)
- USDJPY, data/ohlc/fxcm_m1 minute bid/ask (times UTC, minute start). Trades with entry time 2025-07-01 00:00 .. 2026-12-18 23:59 UTC.
- Warm-up: load from 2025-01-01 (bars before 2025-07-01 only feed the calculations). Load nothing after 2026-12-18.
- Known minute-data holes: none listed for this range, except whatever the loader reports. Report any gap; do not skip trades for it unless reported before looking at results.
- ONE run. No change of any number afterwards.
- PASS only if all three: net pips > 0, AND net pips without the 5 best trades > 0, AND at least 100 trades.
- The dev code hard-codes 2022-2024 (sheet20/code/gen.py T0/TEND, loader years): change only dates and input files.

## Bars (bid prices)
- M15, H1: group minutes by UTC floor to 15 min / 1 h. open=first, high=max, low=min, close=last. Only bars with at least one minute exist. Bar end = start + 15 min / 1 h.
- H4: convert minute time to New York time, add 7 h, floor to 4 h; subtract 7 h and convert back to UTC for start and end (=start+4h). Drop H4 bars that start on New York Friday at or after 17:00.
- ATR(14) per timeframe: TR = max(high, previous close) - min(low, previous close) (first bar: previous close = own close). ATR = first TR, then ATR + (TR-ATR)/14.
- At any time T only bars with end <= T are used.

## Direction rule (used on H1 and on H4 separately)
- Swing high at bar j: high[j] > every high of bars j-5..j-1 and >= every high of bars j+1..j+5. Swing low: mirror (low < previous five, <= next five). Known only at the end of bar j+5.
- Walk bars i in order. At bar i take j=i-5; add its swing high, then its swing low (if any) to a list z. If the last item of z is the same kind, replace it only when more extreme; else append.
- state=0 at start. While state=0: if a swing high exists in z and close[i] > high of the latest one: state=up, e=i, origin=bar of the lowest low in 0..i.
  Else if a swing low exists and close[i] < low of the latest: state=down, e=i, origin=bar of the highest high in 0..i. (Ties: first bar.) No flip test on the same bar.
- While state is up: if high[i] > high[e]: e=i. q = latest swing low in z whose bar < e. If q exists and close[i] < low[q]: origin=e; e = bar of the lowest low in e..i; state=down.
- While state is down: mirror (e follows lower lows; q = latest swing high before e; close[i] > high[q] -> origin=e, e = bar of highest high in e..i, state=up).
- "state at T" / "origin at T" = values after the last bar with end <= T.

## Entry signal (walk every M15 bar i = 1,2,...; T = end of bar i)
- nd = number of H1 bars with end <= T. sg = H1 state after H1 bar nd-1 (+1 up, -1 down); 0 if nd < 15. If sg=0: set last=0, next bar.
- fav = high if sg=+1 else low; adv = low if sg=+1 else high.
- If sg != last: last=sg, E=fav[i], Ei=i, pb=none, next bar.
- A = H1 ATR of bar nd-1. Candidate pullback extreme cp = adv[i] (bar cpi=i) if pb is none or sg*(adv[i]-pb) < 0, else (pb, pbi).
- SIGNAL if all: sg*(E-cp) >= A; and sg*(close[i]-open[i]) > 0; and sg*(close[i]-fav[i-1]) > 0 (fav of the previous M15 bar).
  On a signal: record pb=cp, pbi=cpi; then E=fav[i], Ei=i, pb=none.
- Else if sg*(fav[i]-E) > 0: E=fav[i], Ei=i, pb=none. Else: pb=cp, pbi=cpi.

## Filters on a signal (both must hold)
1. H4 state at T equals sg (unknown = no trade).
2. Pullback not beyond 78.6%: org = H1 origin at T. s0 = the M15 bar with the lowest low (buy) / highest high (sell), first if tied,
   among M15 bars with end > start of H1 bar org and end <= end of H1 bar org (if none, the first M15 bar with end > that start).
   Need s0 < pbi. S = low (buy) / high (sell) of bar s0. F = highest high (buy) / lowest low (sell) of M15 bars s0..pbi. Need sg*(F-S) > 0.
   depth = sg*(F-pb) / (sg*(F-S)). Trade only if depth <= 0.786. If not computable = no trade.
No other filter. No calendar, no indicators. Every signal that passes is traded, even while others are open. 10,000 units each.

## Entry and stop
- Entry minute = first minute with time >= T. Spread floor: ask = max(recorded ask, bid + 0.004) for every ask price. Buy at ask open, sell at bid open.
- A = H1 ATR at T, rounded to 0.001. Initial stop = pb - sg*0.1*(unrounded A), rounded to 0.001.

## Exit (XT)
- No target.
- Stop test every minute from the entry minute: buy: bid low <= stop -> fill min(stop, that minute's bid open). Sell: ask high >= stop -> fill max(stop, ask open).
- Trailing: M15 swing lows (buy) / highs (sell), rule above with 5 bars each side on M15 bars; a swing at bar j is known at the end of bar j+5.
  For each swing whose known time is strictly after T, in time order, from the first minute with time >= known time:
  buy: if low[j] > stop and low[j]-0.1*A > stop then stop = low[j]-0.1*A. sell: if high[j] < stop and high[j]+0.1*A < stop then stop = high[j]+0.1*A. The stop never loosens.
- Time limit: take the entry minute in New York time + 7 h; deadline = the same clock time 3 Monday-Friday days later (convert back to UTC).
  If still open, exit at the close of the last minute before the deadline (buy bid close, sell ask close). At the end of loaded data, same with the last minute.

## Result
- pips per trade = 100*sg*(exit - entry) - 0.5 (cost). yen = pips*100 (10,000 units). win = pips > 0.
- Report: net pips and yen, trades, wins-losses, win rate, without best 5, max drawdown (closed trades by exit time), worst loss run, max open at once, per weekday,
  and (information only) first signal per H1 leg (same side, S and F) and a random-entry comparison (same side and stop distance, random M15 start of the same UTC date).
