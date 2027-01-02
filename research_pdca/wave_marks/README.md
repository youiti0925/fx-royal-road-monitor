# wave_marks: four ways to mark highs and lows (recognition only; no entries, no outcomes; study_gate not passed)
USDJPY 2022-02-11..2024-01-31 (bid, H4 and H1). No holdout / old files. Nothing owner-approved. No winner chosen.
Run: `python3 code/marks.py` (figures + tables/numbers.csv, figures.csv), then `python3 code/write_docs.py`.
Figures: `docs/research/round113/h4_01..10.png` (two years, 72-day strips), `h1_01..06.png` (six 2-week windows, seed 113).

Methods: A = 3 x ATR14 reversal (current, same logic as scene4/code/core.py), B = 2 x, C = 1.5 x, D = 5 bars each side + leg >= 1 x ATR.
Files: SOURCES.md (quotes), ASSUMPTIONS.csv (all undecided), tables/numbers.csv, tables/eye_notes.csv.

## numbers.csv columns
- swings = final marks known after warm-up (first bar where all methods have a label). Leg ATR = ATR14 at the leg's start point.
- delay = bar known minus bar of the extreme. age_last = at each bar close, bars since the latest known point.
- label flips = changes among up / down / none per month (tol05: equal within 0.5 ATR; tol0: no tolerance). Up never turns to down without passing none.
- replaced_after_known = a known mark later moved to a more extreme bar (only D).

## Caveats
- The figures draw the FINAL marks. In D some were different when first known.
- "Closest to a person" is the AI's eye on 16 figures; the owner has not seen them.
- The label does not apply the K14 body-close break.

## The system sees / does not see
Sees: wick highs/lows by the four rules. Does not see: trendlines, levels, patterns, body-close breaks, other timeframes, the owner's eye.
