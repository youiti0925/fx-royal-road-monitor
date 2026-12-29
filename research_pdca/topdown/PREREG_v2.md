# topdown PREREG v2 (EXPERIMENT / 実験)
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used.
**Written AFTER the v1 must-pass failure (PREREG.md, tables/mustpass.txt) and BEFORE any totals.** The changes were chosen knowing where v1 missed the 2022-05-31 example, so finding it now is not independent evidence. PREREG.md is kept. Everything not listed here is unchanged.

1. Confirming candle, E-retest (K42): from the touch bar on, inside the 24 bars, the first H1 candle in the break direction with BODY >= 1.0 x A (A = H1 ATR at the break bar, as in v1 E) that closes beyond the neckline; entry = next H1 open. K42's "long wick against the direction does not count" is not applied (no size given) [AI].
2. Targets (K57): T1 = measured move = neckline + (neckline - lowest pattern low); T2 = daily leg top; T2 nearer than T1 -> T1 = T2. K56 uses T1. H4 swing highs are no longer targets.
3. Pattern lows [AI]: first low = the lowest H1 low after the daily leg's top, as known at that bar (the pullback low; a new lower low restarts). Later lows = swing lows of an H1 zigzag 3.0 x ATR after it, each >= pullback low - 0.5 ATR. At least two lows in total. Neckline = highest H1 high from the first to the last of them. Height >= 3.0 x ATR as before.
4. K28 (next candle continues) is required for E-break only: the bar after the break bar must close above the break bar's close [AI: meaning of "continues"]; entry = open after that bar. E-retest (K43) does not need it. Every trade states its type.

## Must-pass v2 (stated before the run)
An E-retest buy with entry within 1 H1 bar of 2022-05-31 09:00 JST, stop within 0.10 of 127.35, T2 within 0.10 of 131.35, AND kept by the main version (K56: T1 distance >= 2 x stop distance).
T1 is now the measured move by definition, so v1's "T1 near 129.78" no longer applies; T1 is reported.
If it fails: report the step and stop. No totals.
