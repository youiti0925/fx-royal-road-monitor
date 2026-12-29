# topdown PREREG v6 (EXPERIMENT / 実験)
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used.
**Written AFTER the v5 totals were seen.** The only change is the set of timeframes (CORE K09 higher->lower; owner targets: big wave about 1 a week, small wave several a day). Same v5 logic, every ATR multiple kept, on the corresponding timeframe. S (body 1.0) and H (body 0.5) side by side.

| scale | leg | pattern/entry | pattern band | freshness | crash bars | time limit | direction filter |
|---|---|---|---|---|---|---|---|
| D (reference = v5) | D zigzag 3xATR | H1 | 0.5 D ATR | 10 D bars | D | 20 trading days | none |
| B "big" | H4 zigzag 3xATR | M15 | 0.5 H4 ATR | 60 H4 bars | H4 | 10 trading days | daily |
| S "small" | H1 zigzag 3xATR | M5 | 0.5 H1 ATR | 60 H1 bars | H1 | 3 trading days | H4 |

Leg top = highest (lowest) of the last 60 leg bars. Zone, 78.6% void, neckline, height 3 ATR, break 0.3 ATR, max 4 lows, stop 0.5 ATR, K28 for E-break, targets (measured move, leg top), K56, exits, costs: as v5 on the scale's timeframes. Counts in bars (24-bar retest window) stay in pattern bars [AI].
Direction filter (K08) [AI definition]: at the decision time, last closed filter bar's close above (buy) / below (sell) its 20-bar average AND the latest confirmed 3xATR zigzag swing of that timeframe is a high (buy) / low (sell). Applied to signals; legs are built as before. Rows are reported with and without it.
Counting: one open trade per leg per row. Baseline: per trade a random pattern-bar open whose active leg has the same side (with the filter, also filter = that side), same distances, exit, costs; 1,000 draws; seed 20261229; p = share >= real. "Without best 5" = net minus the 5 largest trades.
Charts: 12 per scale, drawn from all traded signals by numpy seed 20261229 (not by result). Cut-off check: 30 random traded signals per scale (same seed; all if fewer).
Must-pass: scale D reproduces the v5 trade list exactly. Else stop.
No costs beyond the repo convention; news is not looked at.
