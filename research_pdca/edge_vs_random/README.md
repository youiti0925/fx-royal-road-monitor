# Entries against random entries (experiment, not the royal-road result)

USDJPY, entries 2022-02-11..2023-01-31 (y1) and 2023-02-01..2024-01-31 (y2). Rules in `PLAN.md`. `study_gate.py` not passed.

## Answer first
- **1109 rows, 4890 distinct eligible tests. Flagged: 28 better than random, 61 worse. Chance alone: about 49 in total.** With week clustering (p_week<=0.01): 21 better, 39 worse. The tests overlap heavily, so the chance count is rough.
- **No main big or small list (pooled ladders) shows an edge for the pattern, triangle or slant-line methods.** Original pattern, main line: small sym2 0.448 vs random 0.444; big 0.568 vs 0.507 (n 38+36, p 0.36).
- **The one repeated, two-year edge: the first touch of the 50-61.8% zone with no pattern (C visit only), small waves.** Symmetric win +3 to +7 points (p 0.001-0.008) in push / turn / swing waves (these three are nearly the same scenes, not three proofs). Spread does not explain it. It is still below 50% (43-51%), so it does not pay at a 1:1 exit, and the 12/48/192-bar moves mostly do not pass.
- Adding a pattern, flip line or gates to the zone touch adds no edge; several of those versions are worse on move 48 (small).
- Smaller flags, each one of many: 1h-line break entries (small, sym1 0.518 vs 0.408; about 2 a week); original pattern H1>M5 main line (sym2 0.590 vs 0.484, n 93+63); not stable across k.
- Rules that **subtract**: K42 "big candle in the entry direction" (small: move48 -1.5 ATR, move192 -3 ATR against random; yes minus no flagged; both years). The "next candle, preferred only, wick filter" versions of K42 are also worse on move48. Neck tilt 0.5-1 (big, sym2, only 14+13 entries).
- Rules that **add**: none reliably. The only yes-minus-no passes are K10 "daily/weekly line, 4h ATR" (big, only 11+14 entries on one side) and no flag for K27, K30 (2+/3 grounds), K49, K50, K53 depth, shape size, break vs return as "adds". "k30why same-height width 0.25" passes on sym1 only and loses the flag when p_week and spread are both considered.
- Reference entries (D): no edge. "Trend side only" looks worse on sym, but that disappears when the spread is added back (entries at 4h closes, where spread is wide). Pullback to the 20-bar average, prior-day break and 1h-average bounce: nothing.

## Frequency against the targets (big once a week, small several a day)
- Zone touch, small, push / turn / swing: 18.0 / 18.9 / 23.9 a week (3.6 / 3.8 / 4.8 a day). Meets "several a day".
- Original pattern main line: big 0.72 a week, small 8.2 a week (1.65 a day).

## Counts by section
| section | eligible distinct tests | expected by chance | better | worse | better, p_week<=.01 | worse, p_week<=.01 |
|---|---:|---:|---:|---:|---:|---:|
| A | 888 | 8.9 | 9 | 7 | 7 | 4 |
| B | 3588 | 35.9 | 8 | 45 | 4 | 30 |
| C | 354 | 3.5 | 10 | 2 | 10 | 0 |
| D | 60 | 0.6 | 1 | 7 | 0 | 5 |

## Ranked: better than random (p<=0.01 both ways, same sign both years)
| row | size | measure | n y1/y2 | per week (day) | list vs random | diff (y1 / y2) | p / p_week | spread added back |
|---|---|---|---|---|---|---|---|---|
| B K42 / asmaterial: 実体は望ましいだけ・次の足・戻りの入りも・ひげ>実体を外す / no | big | move192 | 21/31 | 0.5 (0.10) | 7.678 vs 1.764 | +5.914 (+6.325 / +5.636) | 0.003 / 0.000 |  |
| C zone first (push) / visit only | M5>M1 | sym2 | 558/628 | 11.5 (2.33) | 0.486 vs 0.439 | +0.047 (+0.059 / +0.035) | 0.001 / 0.000 | +0.049 |
| C zone first (swing) / visit only | M15>M1 | sym2 | 288/325 | 6.0 (1.21) | 0.512 vs 0.438 | +0.074 (+0.074 / +0.074) | 0.002 / 0.000 | +0.071 |
| C zone first (swing) / visit only | small | sym2 | 1148/1311 | 23.9 (4.84) | 0.483 vs 0.447 | +0.036 (+0.042 / +0.030) | 0.001 / 0.001 | +0.034 |
| A original line(htf) / raw | small | sym1 | 302/367 | 6.5 (1.32) | 0.468 vs 0.402 | +0.065 (+0.121 / +0.020) | 0.001 / 0.001 | +0.050 |
| A original line(htf) / main line | M5>M1 | sym1 | 65/83 | 1.4 (0.29) | 0.541 vs 0.402 | +0.139 (+0.215 / +0.079) | 0.001 / 0.001 | +0.125 |
| C zone first (swing) / visit only | small | sym1 | 1148/1311 | 23.9 (4.84) | 0.438 vs 0.403 | +0.034 (+0.041 / +0.029) | 0.002 / 0.001 | +0.031 |
| A original line(htf) / main line | small | sym1 | 108/118 | 2.2 (0.44) | 0.518 vs 0.408 | +0.109 (+0.149 / +0.073) | 0.003 / 0.001 | +0.100 |
| A original line(htf) / raw | M5>M1 | sym1 | 190/238 | 4.2 (0.84) | 0.472 vs 0.401 | +0.071 (+0.138 / +0.018) | 0.006 / 0.002 | +0.056 (flag gone) |
| A continuation(cont) / against | M15>M5 | sym2 | 26/23 | 0.5 (0.10) | 0.673 vs 0.467 | +0.207 (+0.187 / +0.230) | 0.007 / 0.002 | +0.200 |
| C zone first (swing) / visit only | M5>M1 | sym2 | 746/847 | 15.5 (3.14) | 0.481 vs 0.442 | +0.039 (+0.043 / +0.035) | 0.005 / 0.002 | +0.037 (flag gone) |
| B neck tilt / 0.5-1 / no | big | sym2 | 25/23 | 0.5 (0.09) | 0.729 vs 0.515 | +0.214 (+0.121 / +0.315) | 0.007 / 0.002 | +0.218 |
| C zone first (push) / visit only | small | sym2 | 859/989 | 18.0 (3.64) | 0.483 vs 0.447 | +0.036 (+0.059 / +0.016) | 0.002 / 0.002 | +0.037 |
| C zone first (turn) / visit only | small | sym1 | 891/1055 | 18.9 (3.83) | 0.434 vs 0.405 | +0.029 (+0.028 / +0.030) | 0.007 / 0.004 | +0.021 (flag gone) |
| C zone first (push) / visit only | M15>M1 | sym1 | 209/235 | 4.3 (0.87) | 0.462 vs 0.396 | +0.066 (+0.109 / +0.028) | 0.006 / 0.004 | +0.068 |
| C zone first (push) / visit only | small | sym1 | 859/989 | 18.0 (3.64) | 0.435 vs 0.403 | +0.033 (+0.043 / +0.023) | 0.005 / 0.005 | +0.035 |
| A original pattern / main line | H1>M5 | sym2 | 93/63 | 1.5 (0.31) | 0.590 vs 0.484 | +0.105 (+0.134 / +0.063) | 0.007 / 0.006 | +0.110 |
| B K10 / asmaterial: 日足・週足の線だけ・ATRは4時間足 / yes-no | big | move192 | 11/14 | - | yes minus no | +9.754 (+9.109 / +10.196) | 0.002 / 0.007 |  |
| A original pattern / raw | H4>M15 | move192 | 59/48 | 1.1 (0.21) | 5.366 vs 1.212 | +4.154 (+5.229 / +2.834) | 0.007 / 0.008 |  |
| C zone first (swing) / visit only | M15>M5 | sym1 | 284/317 | 5.8 (1.18) | 0.499 vs 0.446 | +0.053 (+0.048 / +0.057) | 0.009 / 0.008 | +0.054 |
| B K30-C / k30why: 同じ高さの山とみなす幅 0.25本ぶん / yes | small | sym1 | 134/126 | 2.5 (0.51) | 0.492 vs 0.407 | +0.085 (+0.108 / +0.061) | 0.006 / 0.010 | +0.063 (flag gone) |

## Ranked: worse than random (same thresholds)
| row | size | measure | n y1/y2 | per week (day) | list vs random | diff (y1 / y2) | p / p_week | spread added back |
|---|---|---|---|---|---|---|---|---|
| A slant first / raw | M15>M5 | sym1 | 25/17 | 0.4 (0.08) | 0.167 vs 0.437 | -0.270 (-0.271 / -0.268) | 0.001 / 0.000 | -0.249 |
| D 1 trend side only / vs unconditional | M5 | sym1 | 1040/1118 | 21.0 (4.25) | 0.380 vs 0.417 | -0.036 (-0.028 / -0.044) | 0.002 / 0.000 | +0.026 (flag gone) |
| A slant first / against | M15>M5 | sym1 | 16/13 | 0.3 (0.06) | 0.172 vs 0.416 | -0.244 (-0.223 / -0.269) | 0.006 / 0.000 | -0.211 (flag gone) |
| D 1 trend side only / vs unconditional | M15 | sym1 | 1040/1118 | 21.0 (4.25) | 0.414 vs 0.452 | -0.038 (-0.025 / -0.051) | 0.001 / 0.000 | -0.014 (flag gone) |
| B K42 / asmaterial: 実体は望ましいだけ・次の足・戻りの入りも・ひげ>=実体の2倍を外す / yes | small | move48 | 645/568 | 11.8 (2.39) | -0.455 vs 0.178 | -0.634 (-0.454 / -0.838) | 0.001 / 0.000 |  |
| D 1 trend side only / vs unconditional | M1 | sym3 | 1023/1085 | 20.5 (4.15) | 0.398 vs 0.430 | -0.032 (-0.026 / -0.038) | 0.003 / 0.000 | +0.003 (flag gone) |
| B K42 / core_rows: 入る向きの実体が ATR×1.0 以上の足 / yes-no | small | move192 | 165/134 | - | yes minus no | -3.095 (-2.377 / -3.981) | 0.003 / 0.000 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>実体を外す / yes-no | small | move192 | 163/134 | - | yes minus no | -3.095 (-2.418 / -3.921) | 0.003 / 0.000 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>=実体の2倍を外す / yes-no | small | move192 | 164/134 | - | yes minus no | -3.055 (-2.368 / -3.900) | 0.002 / 0.000 |  |
| B K42 / asmaterial: 実体は望ましいだけ・次の足・抜けの入りだけ・ひげ>実体を外す / yes | small | move48 | 621/551 | 11.4 (2.31) | -0.445 vs 0.159 | -0.604 (-0.384 / -0.852) | 0.003 / 0.000 |  |
| B K42 / asmaterial: 実体は望ましいだけ・次の足・戻りの入りも・ひげ>実体を外す / yes | small | move48 | 590/512 | 10.7 (2.17) | -0.442 vs 0.163 | -0.605 (-0.422 / -0.815) | 0.002 / 0.001 |  |
| B K42 / asmaterial: 実体は望ましいだけ・次の足・抜けの入りだけ・ひげ>=実体の2倍を外す / yes | small | move48 | 660/580 | 12.1 (2.44) | -0.416 vs 0.159 | -0.575 (-0.382 / -0.793) | 0.002 / 0.001 |  |
| A slant first / raw | H1>M5 | sym1 | 40/27 | 0.7 (0.13) | 0.254 vs 0.439 | -0.185 (-0.160 / -0.221) | 0.002 / 0.001 | -0.177 |
| B K42 / core_rows: 入る向きの実体が ATR×1.0 以上の足 / yes | small | move192 | 165/134 | 2.9 (0.59) | -2.360 vs 0.619 | -2.978 (-2.233 / -3.896) | 0.002 / 0.002 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>実体を外す / yes | small | move192 | 163/134 | 2.9 (0.58) | -2.368 vs 0.597 | -2.965 (-2.255 / -3.829) | 0.002 / 0.002 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>=実体の2倍を外す / yes | small | move192 | 164/134 | 2.9 (0.59) | -2.337 vs 0.597 | -2.934 (-2.208 / -3.822) | 0.002 / 0.002 |  |
| D 1 trend side only / vs unconditional | M1 | sym2 | 1023/1085 | 20.5 (4.15) | 0.378 vs 0.411 | -0.033 (-0.037 / -0.029) | 0.002 / 0.002 | +0.020 (flag gone) |
| A line(entry frame) / against | H1>M5 | sym2 | 15/27 | 0.4 (0.08) | 0.238 vs 0.460 | -0.222 (-0.016 / -0.336) | 0.008 / 0.002 | -0.224 |
| B neck tilt / 0.5-1 / yes-no | big | sym2 | 14/13 | - | yes minus no | -0.372 (-0.351 / -0.396) | 0.003 / 0.003 | -0.378 |
| B K10 / core_rows: 日足・週足の線かキリ番(1円)が ATR×3 以内に無い(ATRは入る足) / no | small | move192 | 102/79 | 1.8 (0.36) | -2.181 vs 0.394 | -2.575 (-3.010 / -2.013) | 0.010 / 0.004 |  |
| B K42 / asmaterial: 実体は望ましいだけ・どちらかの足・抜けの入りだけ・ひげ>実体を外す / yes | small | move48 | 696/610 | 12.7 (2.57) | -0.313 vs 0.176 | -0.489 (-0.302 / -0.702) | 0.006 / 0.004 |  |
| B K30-A / k30why: 帯の少し外も可: ふつうの足1本ぶん / no | small | move48 | 637/538 | 11.4 (2.31) | -0.384 vs 0.168 | -0.552 (-0.235 / -0.928) | 0.008 / 0.005 |  |
| B K42 / asmaterial: 実体は望ましいだけ・どちらかの足・戻りの入りも・ひげ>=実体の2倍を外す / yes | small | move48 | 693/610 | 12.7 (2.56) | -0.320 vs 0.158 | -0.478 (-0.304 / -0.675) | 0.006 / 0.005 |  |
| D 1 trend side only / vs unconditional | M5 | sym2 | 1040/1118 | 21.0 (4.25) | 0.419 vs 0.448 | -0.029 (-0.015 / -0.042) | 0.006 / 0.005 | +0.002 (flag gone) |
| B K42 / asmaterial: 実体は望ましいだけ・抜けの足・戻りの入りも・ひげ>=実体の2倍を外す / yes | small | move48 | 678/593 | 12.4 (2.50) | -0.337 vs 0.168 | -0.505 (-0.299 / -0.741) | 0.007 / 0.006 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>実体を外す / yes | small | move48 | 163/134 | 2.9 (0.58) | -1.308 vs 0.249 | -1.557 (-1.006 / -2.228) | 0.001 / 0.006 |  |
| B K42 / core_rows: 入る向きの実体が ATR×1.0 以上の足 / yes | small | move48 | 165/134 | 2.9 (0.59) | -1.297 vs 0.246 | -1.544 (-0.982 / -2.236) | 0.003 / 0.006 |  |
| B K50 / asmaterial: 質問1・2・3・5・6が全部はい / no | small | move48 | 604/532 | 11.0 (2.24) | -0.360 vs 0.165 | -0.525 (-0.423 / -0.640) | 0.006 / 0.006 |  |
| B K50 / core_rows: 6つの質問(4番以外)が全部はい / no | small | move48 | 604/532 | 11.0 (2.24) | -0.360 vs 0.166 | -0.526 (-0.410 / -0.659) | 0.009 / 0.006 |  |
| B K49 / asmaterial: 同じ(指標を外した5軸) / yes | small | move48 | 352/302 | 6.4 (1.29) | -0.648 vs 0.181 | -0.828 (-0.229 / -1.527) | 0.006 / 0.006 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・抜けの入りだけ・ひげ>=実体の2倍を外す / yes | small | move48 | 422/392 | 7.9 (1.60) | -0.507 vs 0.154 | -0.661 (-0.354 / -0.991) | 0.005 / 0.006 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・抜けの入りだけ・ひげ>実体を外す / yes | small | move48 | 422/392 | 7.9 (1.60) | -0.507 vs 0.149 | -0.656 (-0.359 / -0.976) | 0.006 / 0.006 |  |
| B K42 / asmaterial: 実体1倍以上・次の足・戻りの入りも・ひげ>=実体の2倍を外す / yes | small | move48 | 164/134 | 2.9 (0.59) | -1.284 vs 0.248 | -1.533 (-0.971 / -2.221) | 0.002 / 0.007 |  |
| B K42 / asmaterial: 実体は望ましいだけ・抜けの足・抜けの入りだけ・ひげ>実体を外す / yes | small | move48 | 679/584 | 12.3 (2.49) | -0.311 vs 0.174 | -0.485 (-0.286 / -0.717) | 0.007 / 0.007 |  |
| B K10 / asmaterial: 線とキリ番10円・ATRは入る足 / yes | small | move48 | 692/612 | 12.7 (2.57) | -0.292 vs 0.160 | -0.452 (-0.268 / -0.660) | 0.010 / 0.007 |  |
| B K42 / asmaterial: 実体は望ましいだけ・どちらかの足・抜けの入りだけ・ひげ>=実体の2倍を外す / yes | small | move48 | 705/621 | 12.9 (2.61) | -0.292 vs 0.181 | -0.472 (-0.296 / -0.673) | 0.009 / 0.008 |  |
| B K30-A / k30why: 帯: 38.2〜61.8% / no | small | move48 | 650/554 | 11.7 (2.37) | -0.350 vs 0.165 | -0.515 (-0.168 / -0.923) | 0.008 / 0.008 |  |
| B K53 depth / last wave 61.8-78.6 / no | small | move48 | 600/508 | 10.8 (2.18) | -0.392 vs 0.162 | -0.554 (-0.213 / -0.957) | 0.005 / 0.008 |  |
| B K42 / asmaterial: 実体1倍以上・どちらかの足・抜けの入りだけ・ひげ>=実体の2倍を外す / yes | small | move48 | 529/483 | 9.8 (1.99) | -0.399 vs 0.159 | -0.558 (-0.314 / -0.825) | 0.009 / 0.009 |  |

sym{k} = share of target-before-stop at +-k ATR14 of the entry frame (bid/ask). move{N} = signed move after N entry bars in ATR, no cost.
All rows, including those not flagged: `tables/edge_rows.csv`.

## Limits
- One pair, two years, both already used for experiments. Nothing here is confirmed on unseen data.
- Baseline is not matched on volatility or on what price just did; the "spread added back" column only removes the cost part.
- Unresolved symmetric tests (no hit by 2024-01-31) are dropped.
- Lists come from the saved intermediate output of `deck_wave` (built on data to 2025-05 by code that uses only past bars).
  Zone visits were rebuilt on data ending 2024-01-31 and match exactly (`code/check_visits.py`); the other lists were not re-checked.
- Not tested: the two-sided pending-order scenes (no side), long2 "broken side only", EUR/other pairs.
- Rule columns were computed for the main-line lists only; `mainline2_*` enters as depth, neck tilt and shape size.
- Read: CLAUDE.md, LESSONS.md, owner_decisions M230-M243, experiment_1y and confirm_2023 READMEs and code, deck_wave code. Not read: owner material (CORE.csv, slides); no pictures looked at.

## Run
`python code/run.py <deck_wave intermediate dir> <scratch dir>` then `python code/summary.py`, `python code/readme.py`.
