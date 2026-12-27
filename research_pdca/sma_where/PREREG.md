# sma_where: 「実験」, DESCRIPTION ONLY. Written before any outcome was split by these descriptors.

study_gate.py not passed, not called. USDJPY 2022-02-11..2024-01-31 (used many times). No threshold, filter or rule is picked from the outcomes. No "best" rule.
Already seen before writing: the yearly totals of both readings and the 8 pictures of round111/sheet_kept.png (5 losers: kept 2-6). The hypothesis comes from those.

## Question
Did the entry come after the move had already ended?

## Trades
sma_noflow/tables/trades.csv unchanged: "old" (300), "G1a" (71). Must equal sma_1h: old 142 +389 / 158 -1448; G1a 36 -89 / 35 -93, else stop.

## Descriptors (bar i = the completed H1 signal bar; entry is the next bar's open; only bars <= i; sells mirrored: price x -1)
- a: i - bar of the highest high in bars i-74..i (latest bar if tied).
- b: (that high - close[i]) / ATR14[i].
- c: swing high = high above the 5 highs before and not below the 5 highs after (low mirrored); usable only when its 5th bar after is <= i. Last two swing highs, last two swing lows. HH+HL = both strictly higher; LH+LL = both strictly lower; mixed = the rest. (For a sell the names are mirrored: HH+HL = "with the trade".)
- d: yes if any close in bars i-23..i is beyond the SMA75 against the trade.
- e: sign of SMA75[j] - SMA75[j-1] (zero keeps the previous sign); e = i - first bar of the current same-sign run.

## Buckets
a, b, e: terciles of the descriptor itself, cut points computed per reading over its trades of both years (low <= q33 < mid <= q67 < high). c: the 3 classes. d: no / yes.
Per bucket, year 1, year 2, both: trades, wins (pips > 0), losses, win rate, pips, yen at 10,000 units.

## Permutation
1,000 shuffles of trade outcomes (seed 112), within each year. Statistic: max - min across buckets, of (1) win rate and (2) mean pips per trade. Buckets with fewer than 5 trades are left out of the spread. p = share of shuffles >= observed.
5 descriptors x 2 readings (x 2 statistics x 3 periods) are looked at, so some small p is expected by chance.

## When the impression counts as supported (fixed now)
"Move already ended" side: a high, b high, c LH+LL, d yes, e high (old slope = lagging average). Other side: a low, b low, c HH+HL, d no, e low.
A descriptor supports it only if the "ended" side has BOTH lower win rate and lower mean pips than the other side, in year 1 AND year 2, in BOTH readings. Anything less = not supported / partly.

## Also
The descriptor values of the 8 pictured trades are listed (does the number match the eye?). Pictures: "old", c only, 6 lottery trades of HH+HL and 6 of LH+LL (seed 112).
