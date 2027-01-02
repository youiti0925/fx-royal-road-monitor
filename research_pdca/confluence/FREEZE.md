# FREEZE: zero candidates

Written 2026-12-23T17:43Z by the reviewing agent, from development data only (before 2024-01-01).

**Frozen candidates: 0.** No Track A cell and no Track B portfolio passed the development gates in DESIGN.md section 6. By that design a track that fails development does not open 2024-26. No `FREEZE.json` was written and there is no final script. The locked period must stay unopened for this study.

2024-26 is not untouched data in any case: parts of it were seen in earlier studies of other rules. 2022-23 was also seen earlier, and the gotobi effect is known on all of 2015-23.

## Why each failed

| Candidate | n | win / break-even % | net pips at 0.3 / 0.8 / 1.5 | t | Gates failed |
|---|---|---|---|---|---|
| LOG S10 | 61 | 42.6 / 55.2 | -6.74 / -7.24 / -7.94 | -1.76 | A1-A8 |
| LOG S15, LOG S07, GBM S07 | 0 | - | - | - | A1-A8 |
| GBM S10 | 1152 | 52.1 / 50.2 | +1.10 / +0.60 / -0.10 | +0.92 | A2 A3 A5 A6 A7 |
| GBM S15 | 1275 | 49.6 / 48.8 | +0.29 / -0.21 / -0.91 | +0.30 | A1 A2 A3 A5 A6 A7 A8 |
| B-ALL (% of equity, 2018-23) | 3257 | 43.6 / 45.3 | -4.13% / -4.87% / -5.90% | -0.32 weekly | GB1-GB5 |

## What the review recomputed (scripts in `review/`)

- **Data and trades, Track A** (`a_check.py`): own loader gives the same M1 rows for all 7 pairs. All 1152 + 1275 + 61 trades, and the 2183 + 581 trades of the clock-only S15 controls, match in pips, unit and exit minute. No pair-slot traded twice, no position-limit violation. 16 features on 700 random rows, computed only from data before the decision, match.
- **Walk-forward, Track A** (`a_wf.py`): own purge, weights, calibration, cut selection and trading, on the saved feature matrix. GBM S10 1152 of 1152 and GBM S15 1275 of 1275 trades identical. LOG was not refitted.
- **Track B** (`b_check.py`): all 8 rules and B-ALL from raw data match to rounding. This was not blind: the reviewer had read the Track B code and its interpretation notes. The time-shift control was not recomputed; B-ALL fails without it.
- No look-ahead, test-year scaling, test-year cut selection or wrong fill was found. No code of either track was changed.

## Extra runs that printed performance (diagnostic, results already seen; none may be promoted)

Same GBM cells, only the random seed of the model changed:

| Cell, seed | n | win / break-even % | net 0.3 / 0.8 | t | years traded |
|---|---|---|---|---|---|
| S10, 20261223 (the design's) | 1152 | 52.1 / 50.2 | +1.10 / +0.60 | 0.92 | 4 |
| S10, 1 | 2796 | 50.2 / 49.5 | +0.36 / -0.14 | 0.37 | 4 |
| S10, 2 | 1366 | 51.6 / 49.9 | +0.99 / +0.49 | 0.86 | 3 |
| S10, 3 | 1126 | 54.0 / 50.0 | +2.23 / +1.73 | 2.00 | 3 |
| S10, 4 | 1183 | 54.0 / 50.2 | +2.12 / +1.62 | 1.88 | 3 |
| S10, 5 | 1283 | 53.5 / 49.7 | +2.12 / +1.62 | 1.76 | 4 |
| S15, 20261223 (the design's) | 1275 | 49.6 / 48.8 | +0.29 / -0.21 | 0.30 | 5 |
| S15, 1 | 1634 | 51.0 / 48.9 | +0.84 / +0.34 | 1.15 | 5 |
| S15, 2 | 1586 | 50.2 / 48.1 | +0.81 / +0.31 | 0.86 | 5 |

- Every seed fails A2 (t >= 3.0) and A3 (5 positive years). Choosing seed 3 now would be choosing by eye.
- All six S10 seeds are positive, but they trade the same market years, so they are not six pieces of evidence. The profit is mostly 2022. The top 5% by edge, traded every year, is +0.07 to +0.30 pip at 0.3 and negative at 0.8 for every S10 seed.

## Weaknesses that do not change the verdict

1. The S15 ranking score ignores time exits, and 67% of its trades end that way. It therefore favours late slots. This weakens the search for S15; it cannot create a false pass.
2. Crossed quotes are repaired to zero spread (EURUSD: 211,883 bars, about 6%). Costs on those bars are slightly too low, so real results would be a little worse.
3. About half of the GBM S10 trades overlap another open trade, and they fall in 168 different weeks. 1152 trades is far less than 1152 independent tests.
4. The test is not sharp enough to exclude a small edge. For GBM S10 one standard error is about 1.2 pips. The right words are "not proven", not "proven useless".

## Pass conditions

None apply, because nothing is frozen. Any future idea needs a new design and must be judged on fills after 2026-12-23.

## SHA-256 of the files reviewed

```
8626b2ff094ad7fe0512e5db71d6ae15b3fbde508972c65ba3eda6b6f620cb26  DESIGN.md
fab5ed060e63dedc7be810ce6c13a40029b5102943e072f0080b135263d8be8e  trackA/cload.py
ec06bb8042745744dbe2a9bc1c5cd5d7962f488a238328887ff01f4c41afb0c9  trackA/labels.py
d6303de86088e7df1bfa2550f638bcdd04120632faa10c24752fb97c14efc889  trackA/feats.py
b521b773d282d406a283fb82662ea8dbfac3d61211b7e46bf6e57d26c2d15611  trackA/build.py
509cfc97156ddca2496994bdee8ae916253ea627b302a0c190141052a0210f9f  trackA/wf.py
c17876e39f38e28dabb167a3bfb849d428294f120e6da61e53488870ebb87f27  trackA/report.py
31e124ba090a8714799f20d91a1df2dfc9b836d35087c5ad376e741d3b459539  trackA/leak.py
3d875019a85364bf7cef0bef68a053b47bde4a68927e2ae815d4e43983bf69c9  trackA/synth.py
5a1471ea7f63a43f2510d5e5afdfd611066d26faafb847b920e835305a1b2421  trackA/l5.py
2dea08ba62ad419667025c26015cd5bd72ffc772865d53a4e3c02adf4d422924  trackA/lead.py
f87dd7671f1fa85347db0c6db873d069b5772f61fb9f98d5456897354158bf8c  trackB/tb.py
5aa8cf6f23363007fec9da40d5df8a637abb70abb37aaadaa01206a5c1452d55  trackB/run.py
e8be4b42af994840d8b87d906b7c79249388713b2c9e1519a00b8b99d5ceb155  trackB/leak.py
8ac3cb946b6985301f5fd7bbd4deab525d2ea5c43225f08adbaa3cafc776835e  trackB/synth.py
7a4db2ea06a84d4fed5573c4a0b6fbffd834b9e9f9c3a74f4990e2591348d8e7  trackB/rates.csv
58328dbf557f5a28d7fb262c894ac0ba4340b6bdca918507e49515a0b6307fae  review/a_check.py
6baa7e0787190840635c41799d8c53cb521c67559ce837c28e2a6b55505ef559  review/a_wf.py
e93d3d1a53c1d81e4b3aac67a0fc46dc32e729aeb6aaaa937f9a9e72d5892f56  review/b_check.py
7b4d5f915bc7a427b570c9a705035b7987a8d62da29ed78b48508bb6f63146d8  review/rawload.py
```
