# PREREG sheet20 (実験 / EXPERIMENT; no study_gate; not the royal-road verification; nothing owner-approved for scoring)
観測専用 / READY通知不可 / 売買未使用. Fixed 2026-12-29, before any picture was drawn and before any mark exists.

Purpose: 20 decision pictures in the owner-approved FORMAT (docs/research/one_sample/v2_sample.png). The 45 marks are put on later by
separate readers who do not see what happened afterwards. No totals and no win rate here.

## Scenes (fixed)
- Population: the 269 candidates of research_pdca/eye_test2 (USDJPY 2022-02-11..2024-01-31, R3x + E2, no one-open-trade rule), in the order
  of decision time. Must be 269 rows with mechanical RC+N sum +1,434 pips, else stop.
- Pick: numpy default_rng(20261229).choice(269, 20, replace=False), sorted by time. No scene is replaced. Results are not looked at when picking.

## Pictures
- Only bars closed at or before the decision time (close of the signal bar). Calendar: release TIMES after the decision time may be listed
  (a calendar is known in advance), never their actual / forecast values.
- Every definition and size not taken from the materials: ASSUMPTIONS.csv (all "AI の仮定"). Where a definition was chosen or adjusted so
  that the v2 sample scene reproduces, ASSUMPTIONS.csv says so (fitted on one scene = not evidence that it is right).
- No marks, no take/pass, no outcome on any picture. Panel titles are neutral.

## Outcomes
- tables/outcomes_KEEP_FROM_READERS.csv, written by code/outcome.py only (calls conditions_gate.require first). Readers must not open it.
  Columns: materials' stop / target first-touch on M5, and the old build's exit and pips. Not summed here.
