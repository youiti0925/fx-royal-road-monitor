# eye_test2 (EXPERIMENT / 実験): does the eye's take / pass sort the mechanical candidates?
観測専用 / READY通知不可 / 売買未使用. Not the royal-road verification; study_gate not used. Rules: PREREG.md.

- Pictures + instructions: ../../docs/research/round149/blind/ (cand_001..269.png, HOW_TO_LABEL.md)
- Secret key: /tmp/claude-0/s/297670254253/scratchpad/eye_test2_key.csv (not in the repo; `python -B code/make2.py` rebuilds it; needs the zone_shape caches).
  Copy the blind folder outside the repo before labeling: the repo holds dated results (zone_shape/tables).
- Score (after labeling only): `python -B code/score2.py LABELS.csv` -> tables/.
- **Sees:** H4 wave, M5 double bottom/top, neckline break (screen); H4/H1/M5 candles (reader). **Does not see:** daily frame, news / intervention, time of day, week close.

## Defects
1. Candidates cluster: a later picture can show what happened after an earlier candidate. Names are shuffled, rescaled, half mirrored, but a reader who compares pictures could match them.
2. Same cluster: the shuffle and random-take tests treat candidates as independent, so p is too small if anything.
3. Data used many times; R3x was fixed on it. Confirms nothing.
4. 15 pictures have less than 8 weeks of H4 (start of data); 18 H4 panels contain the data gap 2023-06-30..07-09 (flagged in the key).
5. Mirroring cannot hide the shape of a well-known move from someone who remembers it.
