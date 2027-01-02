# line_entry (実験; study_gate not passed; observation only)
State 2026-12-29: STOPPED AT THE SAMPLE PICTURES. No outcome was computed; there is no trades or results table.
USDJPY 2022-02-11..2024-01-31 (development years, used many times).

Run: `python -B code/pics.py` (samples + tables/samples.csv), `python -B code/cutcheck.py 0|1`.
code/le_core.py imports signal_rebuild/code (read only). It contains the exit engine `run()`, which nothing calls yet.
Pictures: docs/research/line_entry/ (sample_*, check_L1_sell_*). L0 = the late entries on the same patterns as the L1 samples.

Known weak points (not changed; see the report): K24 conflict (entry on the exact line, no reversal sign); K28 0.3 ATR lets a tiny candle
count as a break; many small zigzag shapes; L2's flipped line history (K36) is not drawn; no event filter; signal_rebuild's pattern loop
skips the newest bar (cutcheck adds a dummy bar for that; matters only for the "plain" break).
Facts per trade and the random baseline of PREREG are not written yet.
