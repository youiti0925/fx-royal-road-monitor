# sma_ride2: get on only after the move has got going. 実験 (EXPERIMENT), study_gate not passed
USDJPY 2022-02-11..2024-01-31 (used many times; confirms nothing). Year 1 = to 2023-01-31, year 2 = from 2023-02-01.
3 variants x 2 frames x 2 years = 12 cells looked at (+4 baseline). No parameter search. Entry numbers are AI assumptions (ASSUMPTIONS.csv).
**Sees:** bar close, SMA20, ATR14 (E1), SMA20 direction (E3). **Does not see:** wave shape, lines, higher frames, the box (drawn only), news, time of day, swap. No stop, no target.
- A0 = sma_ride rule A; E1 = close >= 1 ATR14 from SMA20; E2 = 3 closes on one side; E3 = SMA20 turned too. Exit = close back across SMA20.
- Totals: tables/rows.csv; the 10 largest A0 rides against the variants: tables/top10_given_up.csv.
- Pictures: docs/research/round114/contact_sheet_wave.png, contact_sheet_box.png. Code: code/ride2.py, pics.py, count.py, check.py (run with python -B).
- Baseline A H1 +2167 / +56 and A H4 -52 / -435 reproduced.
