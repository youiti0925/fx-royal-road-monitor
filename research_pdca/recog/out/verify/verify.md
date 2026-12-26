## 1. Prefix (truncation) test

| pair | cut (H1 bar) | cut time | H1 frame identical | triggers before cut (real / placebo) | triggers identical | lines | lines identical | patterns | patterns identical | alive levels identical |
|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 8456 | 2023-05-10 14:00:00 | True | 3691 (682 / 3009) | True | 117 | True | 24 | True | True |
| EURUSD | 15503 | 2024-07-04 14:00:00 | True | 6484 (1250 / 5234) | True | 212 | True | 43 | True | True |
| EURUSD | 22550 | 2025-10-15 03:00:00 | True | 9481 (1775 / 7706) | True | 304 | True | 59 | True | True |
| EURUSD | 28188 | full rerun (seed determinism) | True | 11969 (2268 / 9701) | True | 372 | True | 74 | True | True |
| GBPUSD | 8455 | 2023-05-10 13:00:00 | True | 3563 (696 / 2867) | True | 107 | True | 22 | True | True |
| GBPUSD | 15501 | 2024-07-04 17:00:00 | True | 6787 (1289 / 5498) | True | 195 | True | 43 | True | True |
| GBPUSD | 22548 | 2025-10-15 04:00:00 | True | 9705 (1869 / 7836) | True | 278 | True | 69 | True | True |
| GBPUSD | 28185 | full rerun (seed determinism) | True | 12484 (2371 / 10113) | True | 359 | True | 80 | True | True |
| USDJPY | 8455 | 2023-05-10 12:00:00 | True | 3615 (626 / 2989) | True | 126 | True | 22 | True | True |
| USDJPY | 15501 | 2024-07-04 14:00:00 | True | 6604 (1163 / 5441) | True | 213 | True | 42 | True | True |
| USDJPY | 22548 | 2025-10-15 03:00:00 | True | 9438 (1654 / 7784) | True | 300 | True | 60 | True | True |
| USDJPY | 28185 | full rerun (seed determinism) | True | 12241 (2150 / 10091) | True | 404 | True | 76 | True | True |
| AUDUSD | 8453 | 2023-05-10 19:00:00 | True | 3532 (658 / 2874) | True | 105 | True | 33 | True | True |
| AUDUSD | 15497 | 2024-07-04 20:00:00 | True | 6872 (1253 / 5619) | True | 205 | True | 52 | True | True |
| AUDUSD | 22541 | 2025-10-15 05:00:00 | True | 10108 (1862 / 8246) | True | 290 | True | 76 | True | True |
| AUDUSD | 28177 | full rerun (seed determinism) | True | 12580 (2335 / 10245) | True | 349 | True | 93 | True | True |
| EURJPY | 8454 | 2023-05-10 12:00:00 | True | 3579 (663 / 2916) | True | 101 | True | 23 | True | True |
| EURJPY | 15499 | 2024-07-04 16:00:00 | True | 6809 (1256 / 5553) | True | 196 | True | 42 | True | True |
| EURJPY | 22544 | 2025-10-15 03:00:00 | True | 10107 (1844 / 8263) | True | 297 | True | 59 | True | True |
| EURJPY | 28181 | full rerun (seed determinism) | True | 12856 (2322 / 10534) | True | 371 | True | 71 | True | True |

ALL IDENTICAL: True

## 2. Definition checks on every logged object and every real trigger (five pairs, incl. skipped >1 ATR)

| check | objects checked | violations |
|---|---|---|
| LINE log: anchors >= 20 bars apart | 1855 | 0 |
| LINE log: anchors sit exactly on the bar low/high | 1855 | 0 |
| LINE log: slope within 0.01..0.2 ATR/bar (rising support / falling resistance) | 1855 | 0 |
| LINE log: ATR used is the ATR of a bar between 2nd anchor and detection | 1855 | 0 |
| LINE log: 1st anchor is the 200-bar extreme at detection | 1855 | 0 |
| LINE log: zero candle bodies beyond the line by >0.1 ATR from 1st anchor to detection | 1855 | 0 |
| LINE log: >= 2 touches besides the anchors at detection | 1855 | 0 |
| LINE log: touch count field = 2 anchors + extra touches | 1855 | 0 |
| LINE log: every counted touch within 0.25 ATR of the line | 1855 | 0 |
| LINE log: touches >= 5 bars from 2nd anchor (anchors not counted as touches) | 1855 | 0 |
| LINE log: touches >= 5 bars from 1st anchor | 1855 | 0 |
| LINE log: touches >= 5 bars from each other | 1855 | 0 |
| LINE log: line age <= 400 bars | 1855 | 0 |
| PATTERN log: points are bar highs/lows, alternating, in time order | 394 | 0 |
| PATTERN log: neckline = recorded neck (the trough farther from the top) | 394 | 0 |
| PATTERN log: width >= 12 bars | 394 | 0 |
| PATTERN log: height >= 3 ATR | 394 | 0 |
| PATTERN log: outer peaks differ by <= 25% of the height | 394 | 0 |
| PATTERN log: 100 bars of history exist in the same data segment | 394 | 0 |
| PATTERN log: pattern extreme = extreme of [first peak - 100 bars, this bar] | 394 | 0 |
| PATTERN log: prior move >= 3x height | 394 | 0 |
| PATTERN log: no close beyond the neckline before this bar | 394 | 0 |
| PATTERN log: confirmed after the last peak (>= 2 ATR reversal seen) | 394 | 0 |
| PATTERN log: H&S head exceeds both shoulders by >= 15% of the height | 78 | 0 |
| LEVEL: band half-width = 0.25 ATR of the bar it was created | 8077 | 0 |
| LEVEL: touches field = number of recorded reversal points | 8077 | 0 |
| RESPECTED level: >= 2 reversal points | 2062 | 0 |
| RESPECTED level: reversal points >= 10 bars apart | 2062 | 0 |
| RESPECTED level: every reversal extreme lies inside the band | 2062 | 0 |
| RESPECTED level: every reversal point was followed by a >= 2 ATR move away (independent check) | 2062 | 1 |
| RESPECTED level: all reversal points are before the signal and known by then | 2062 | 0 |
| RESPECTED level: the last two reversals are within 300 bars of the signal/break | 2062 | 0 |
| RESPECTED level: no close through the band between the first reversal and the signal/break | 2062 | 0 |
| LEVEL_BREAK_RETEST: break bar closes through the whole band | 3858 | 0 |
| LEVEL_BREAK_RETEST: retest 1..12 bars after the break | 3858 | 0 |
| LEVEL_BREAK_RETEST: signal bar returns into the band and closes on the break side | 3858 | 0 |
| LEVEL_BREAK_RETEST: trade direction = break direction | 3858 | 0 |
| recorded distance (ATR) equals recomputed distance | 11446 | 0 |
| far flag = distance > 1 ATR | 11446 | 0 |
| LINE trig: anchors >= 20 bars apart | 3176 | 0 |
| LINE trig: anchors sit exactly on the bar low/high | 3176 | 0 |
| LINE trig: slope within 0.01..0.2 ATR/bar (rising support / falling resistance) | 3176 | 0 |
| LINE trig: ATR used is the ATR of a bar between 2nd anchor and detection | 3176 | 0 |
| LINE trig: 1st anchor is the 200-bar extreme at detection | 3176 | 0 |
| LINE trig: zero candle bodies beyond the line by >0.1 ATR from 1st anchor to detection | 3176 | 0 |
| LINE trig: >= 2 touches besides the anchors at detection | 3176 | 0 |
| LINE trig: touch count field = 2 anchors + extra touches | 3176 | 0 |
| LINE trig: every counted touch within 0.25 ATR of the line | 3176 | 0 |
| LINE trig: touches >= 5 bars from 2nd anchor (anchors not counted as touches) | 3176 | 0 |
| LINE trig: touches >= 5 bars from 1st anchor | 3176 | 0 |
| LINE trig: touches >= 5 bars from each other | 3176 | 0 |
| LINE trig: line age <= 400 bars | 3176 | 0 |
| LINE_TOUCH: no earlier (or same-bar) close beyond the line by >0.25 ATR (dead line never reused) | 2312 | 0 |
| LINE_TOUCH: break_bar is empty | 2312 | 0 |
| LINE_TOUCH: signal bar reaches the line (within 0.25 ATR) and closes on the trend side | 2312 | 0 |
| LINE_TOUCH: previous close on the trend side | 2312 | 0 |
| LINE_TOUCH: trade direction = line direction | 2312 | 0 |
| LINE_BREAK_RETEST: no close beyond by >0.25 ATR before the break bar | 864 | 0 |
| LINE_BREAK_RETEST: break bar closes beyond by >0.25 ATR | 864 | 0 |
| LINE_BREAK_RETEST: retest 1..12 bars after the break | 864 | 0 |
| LINE_BREAK_RETEST: signal bar comes back to the line and closes on the break side by >0.25 ATR | 864 | 0 |
| LINE_BREAK_RETEST: trade direction = break direction | 864 | 0 |
| NAMED level: centre = high/low of the previous 17:00-NY day (or week), recomputed | 6015 | 0 |
| NAMED level: high is resistance, low is support | 6015 | 0 |
| NAMED level: used only during the following day/week | 6015 | 0 |
| NAMED level: no close through the band before the signal/break | 6015 | 0 |
| LEVEL_REJECT: wick enters the band, close and previous close outside, wick >= half the bar | 4219 | 0 |
| LEVEL_REJECT: trade direction is away from the level | 4219 | 0 |
| LEVEL_REJECT: break_bar is empty | 4219 | 0 |
| PATTERN trig: points are bar highs/lows, alternating, in time order | 193 | 0 |
| PATTERN trig: neckline = recorded neck (the trough farther from the top) | 193 | 0 |
| PATTERN trig: width >= 12 bars | 193 | 0 |
| PATTERN trig: height >= 3 ATR | 193 | 0 |
| PATTERN trig: outer peaks differ by <= 25% of the height | 193 | 0 |
| PATTERN trig: 100 bars of history exist in the same data segment | 193 | 0 |
| PATTERN trig: pattern extreme = extreme of [first peak - 100 bars, this bar] | 193 | 0 |
| PATTERN trig: prior move >= 3x height | 193 | 0 |
| PATTERN trig: no close beyond the neckline before this bar | 193 | 0 |
| PATTERN trig: confirmed after the last peak (>= 2 ATR reversal seen) | 193 | 0 |
| PATTERN_NECK: signal bar is the first close beyond the neckline | 193 | 0 |
| PATTERN_NECK: within max(24, width) bars of confirmation | 193 | 0 |
| PATTERN trig: H&S head exceeds both shoulders by >= 15% of the height | 38 | 0 |
| LINE (per line): at most one retest signal and no touch signal after the break | 1645 | 0 |
| LINE_TOUCH: at most 2 lines per direction on one bar | 2296 | 0 |

examples AUDUSD: {'RESPECTED level: every reversal point was followed by a >= 2 ATR move away (independent check)': [('AUDUSD', 'LEVEL_BREAK_RETEST', 'respected', 187, [0, 65])]}

Lines logged: 1855. Bodies beyond the line between first anchor and DETECTION: by any amount >=1 bar: 18.7%, >=10 bars: 0.1%; by >0.1 ATR: 0.0%; largest overshoot 0.100 ATR.

Bodies beyond the line between first anchor and the SIGNAL bar (touch) / the bar before the break (retest), entered real line trades:

| trigger | n | >=1 body beyond (any amount) | >=10 such bars | >=1 body beyond by >0.1 ATR | >=1 by >0.25 ATR | largest (ATR) |
|---|---|---|---|---|---|---|
| LINE_BREAK_RETEST | 680 | 54.7% | 0.4% | 32.6% | 8.2% | 0.69 |
| LINE_TOUCH | 1858 | 29.5% | 0.2% | 10.2% | 3.7% | 0.40 |

## 3. Own bar-by-bar simulator vs builder (all five triggers, 1R and 2R, real + placebo)

- trades: own 100238, builder 100238, matched 100238, only own 0, only builder 0
- max |R difference| 0.00e+00; max |entry diff| 0.00e+00; max |stop diff| 0.00e+00; exit reason differs in 19 trades
- skips (real): own far 1302, other 182

| trigger | target | period | n | /month | win % [Wilson95] | break-even % | mean R [own month boot 95] | R @0.8 | placebo n (per seed) | placebo R | real-placebo [own boot 95] | builder: n / win % / mean R |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LEVEL_REJECT | 1R | TRAIN | 1313 | 54.7 | 48.2 [45.5, 50.9] | 50.9 | -0.053 [-0.130, +0.023] | -0.077 | 1311 | -0.048 | -0.005 [-0.080, +0.068] | 1313 / 48.2 / -0.053 |
| LEVEL_REJECT | 1R | TEST | 959 | 53.3 | 47.7 [44.5, 50.8] | 50.9 | -0.064 [-0.146, +0.019] | -0.093 | 952 | -0.059 | -0.005 [-0.081, +0.074] | 959 / 47.7 / -0.064 |
| LEVEL_REJECT | 1R | LATE | 857 | 53.6 | 48.7 [45.3, 52.0] | 51.1 | -0.049 [-0.122, +0.023] | -0.080 | 863 | -0.072 | +0.023 [-0.052, +0.093] | 857 / 48.7 / -0.049 |
| LEVEL_REJECT | 2R | TRAIN | 1313 | 54.7 | 33.1 [30.6, 35.6] | 35.0 | -0.054 [-0.147, +0.040] | -0.078 | 1311 | -0.037 | -0.017 [-0.103, +0.074] | 1313 / 33.1 / -0.054 |
| LEVEL_REJECT | 2R | TEST | 959 | 53.3 | 33.1 [30.2, 36.1] | 35.9 | -0.078 [-0.210, +0.057] | -0.108 | 952 | -0.091 | +0.012 [-0.123, +0.149] | 959 / 33.1 / -0.078 |
| LEVEL_REJECT | 2R | LATE | 857 | 53.6 | 32.4 [29.4, 35.6] | 35.8 | -0.094 [-0.223, +0.022] | -0.126 | 863 | -0.075 | -0.020 [-0.171, +0.119] | 857 / 32.4 / -0.094 |
| LEVEL_BREAK_RETEST | 1R | TRAIN | 1298 | 54.1 | 48.0 [45.3, 50.7] | 50.5 | -0.049 [-0.104, +0.004] | -0.074 | 1255 | -0.073 | +0.024 [-0.051, +0.095] | 1298 / 48.0 / -0.049 |
| LEVEL_BREAK_RETEST | 1R | TEST | 856 | 47.6 | 48.2 [44.9, 51.6] | 50.6 | -0.046 [-0.115, +0.032] | -0.076 | 932 | -0.058 | +0.012 [-0.072, +0.109] | 856 / 48.2 / -0.046 |
| LEVEL_BREAK_RETEST | 1R | LATE | 777 | 48.6 | 46.8 [43.4, 50.4] | 50.7 | -0.075 [-0.175, +0.019] | -0.108 | 773 | -0.039 | -0.036 [-0.133, +0.050] | 777 / 46.8 / -0.075 |
| LEVEL_BREAK_RETEST | 2R | TRAIN | 1298 | 54.1 | 31.3 [28.8, 33.9] | 35.5 | -0.118 [-0.199, -0.036] | -0.142 | 1255 | -0.095 | -0.023 [-0.122, +0.068] | 1298 / 31.3 / -0.118 |
| LEVEL_BREAK_RETEST | 2R | TEST | 856 | 47.6 | 32.0 [29.0, 35.2] | 35.1 | -0.086 [-0.159, -0.015] | -0.116 | 932 | -0.073 | -0.013 [-0.103, +0.080] | 856 / 32.0 / -0.086 |
| LEVEL_BREAK_RETEST | 2R | LATE | 777 | 48.6 | 32.7 [29.5, 36.1] | 35.3 | -0.074 [-0.232, +0.089] | -0.106 | 773 | -0.050 | -0.024 [-0.162, +0.116] | 777 / 32.7 / -0.074 |
| LINE_TOUCH | 1R | TRAIN | 774 | 32.2 | 46.1 [42.6, 49.6] | 50.9 | -0.093 [-0.159, -0.029] | -0.129 | 680 | -0.064 | -0.029 [-0.097, +0.039] | 774 / 46.1 / -0.093 |
| LINE_TOUCH | 1R | TEST | 599 | 33.3 | 46.4 [42.5, 50.4] | 51.0 | -0.092 [-0.156, -0.032] | -0.134 | 491 | -0.051 | -0.041 [-0.127, +0.024] | 599 / 46.4 / -0.092 |
| LINE_TOUCH | 1R | LATE | 485 | 30.3 | 45.8 [41.4, 50.2] | 51.5 | -0.114 [-0.221, -0.012] | -0.160 | 413 | -0.095 | -0.019 [-0.133, +0.088] | 485 / 45.8 / -0.114 |
| LINE_TOUCH | 2R | TRAIN | 774 | 32.2 | 29.8 [26.7, 33.2] | 34.7 | -0.140 [-0.240, -0.040] | -0.176 | 680 | -0.084 | -0.056 [-0.168, +0.055] | 774 / 29.8 / -0.140 |
| LINE_TOUCH | 2R | TEST | 599 | 33.3 | 33.6 [29.9, 37.4] | 34.9 | -0.040 [-0.163, +0.095] | -0.083 | 491 | -0.054 | +0.014 [-0.137, +0.156] | 599 / 33.6 / -0.040 |
| LINE_TOUCH | 2R | LATE | 485 | 30.3 | 28.9 [25.0, 33.1] | 35.4 | -0.189 [-0.312, -0.062] | -0.235 | 413 | -0.145 | -0.044 [-0.163, +0.090] | 485 / 28.9 / -0.189 |
| LINE_BREAK_RETEST | 1R | TRAIN | 290 | 12.1 | 41.0 [35.5, 46.8] | 50.6 | -0.189 [-0.292, -0.093] | -0.222 | 254 | -0.140 | -0.049 [-0.209, +0.102] | 290 / 41.0 / -0.189 |
| LINE_BREAK_RETEST | 1R | TEST | 222 | 12.3 | 49.1 [42.6, 55.6] | 51.0 | -0.037 [-0.179, +0.107] | -0.077 | 206 | -0.083 | +0.046 [-0.105, +0.202] | 222 / 49.1 / -0.037 |
| LINE_BREAK_RETEST | 1R | LATE | 168 | 10.5 | 50.0 [42.5, 57.5] | 51.4 | -0.028 [-0.182, +0.119] | -0.070 | 145 | -0.076 | +0.048 [-0.131, +0.226] | 168 / 50.0 / -0.028 |
| LINE_BREAK_RETEST | 2R | TRAIN | 290 | 12.1 | 26.9 [22.1, 32.3] | 34.2 | -0.215 [-0.374, -0.066] | -0.248 | 254 | -0.134 | -0.081 [-0.312, +0.125] | 290 / 26.9 / -0.215 |
| LINE_BREAK_RETEST | 2R | TEST | 222 | 12.3 | 33.3 [27.5, 39.8] | 34.7 | -0.041 [-0.230, +0.152] | -0.080 | 206 | -0.151 | +0.110 [-0.088, +0.300] | 222 / 33.3 / -0.041 |
| LINE_BREAK_RETEST | 2R | LATE | 168 | 10.5 | 32.7 [26.1, 40.2] | 34.4 | -0.049 [-0.202, +0.098] | -0.091 | 145 | -0.085 | +0.036 [-0.124, +0.200] | 168 / 32.7 / -0.049 |
| PATTERN_NECK | 1R | TRAIN | 70 | 2.9 | 44.3 [33.2, 55.9] | 48.2 | -0.074 [-0.271, +0.136] | -0.097 | - | - | - | 70 / 44.3 / -0.074 |
| PATTERN_NECK | 1R | TEST | 52 | 2.9 | 57.7 [44.2, 70.1] | 49.7 | +0.156 [-0.122, +0.441] | +0.127 | - | - | - | 52 / 57.7 / +0.156 |
| PATTERN_NECK | 1R | LATE | 29 | 1.8 | 58.6 [40.7, 74.5] | 49.1 | +0.178 [-0.275, +0.600] | +0.145 | - | - | - | 29 / 58.6 / +0.178 |
| PATTERN_NECK | 2R | TRAIN | 70 | 2.9 | 27.1 [18.1, 38.5] | 37.4 | -0.255 [-0.520, +0.048] | -0.278 | - | - | - | 70 / 27.1 / -0.255 |
| PATTERN_NECK | 2R | TEST | 52 | 2.9 | 42.3 [29.9, 55.8] | 33.7 | +0.250 [-0.283, +0.736] | +0.222 | - | - | - | 52 / 42.3 / +0.250 |
| PATTERN_NECK | 2R | LATE | 29 | 1.8 | 34.5 [19.9, 52.7] | 34.3 | +0.004 [-0.503, +0.407] | -0.030 | - | - | - | 29 / 34.5 / +0.004 |

largest |own - builder| over n and mean R (builder rounded to 3 dp): 0.0005

### All periods together (2022-01 .. end), five pairs, own simulator

| trigger | target | n | /month (5 pairs) | /month per pair | win % [Wilson95] | break-even % | mean R [month boot 95] | R @0.8 | placebo R | real-placebo [95] |
|---|---|---|---|---|---|---|---|---|---|---|
| LEVEL_REJECT | 1R | 3129 | 53.9 | 10.8 | 48.2 [46.4, 49.9] | 51.0 | -0.055 [-0.101, -0.009] | -0.083 | -0.058 | +0.003 [-0.041, +0.046] |
| LEVEL_REJECT | 2R | 3129 | 53.9 | 10.8 | 32.9 [31.3, 34.6] | 35.5 | -0.073 [-0.140, -0.007] | -0.100 | -0.064 | -0.009 [-0.077, +0.059] |
| LEVEL_BREAK_RETEST | 1R | 2931 | 50.5 | 10.1 | 47.8 [46.0, 49.6] | 50.6 | -0.055 [-0.096, -0.014] | -0.083 | -0.060 | +0.004 [-0.044, +0.055] |
| LEVEL_BREAK_RETEST | 2R | 2931 | 50.5 | 10.1 | 31.9 [30.2, 33.6] | 35.3 | -0.097 [-0.158, -0.034] | -0.125 | -0.076 | -0.021 [-0.083, +0.043] |
| LINE_TOUCH | 1R | 1858 | 32.0 | 6.4 | 46.1 [43.9, 48.4] | 51.1 | -0.098 [-0.142, -0.056] | -0.139 | -0.068 | -0.030 [-0.079, +0.015] |
| LINE_TOUCH | 2R | 1858 | 32.0 | 6.4 | 30.8 [28.7, 32.9] | 35.0 | -0.121 [-0.188, -0.051] | -0.161 | -0.091 | -0.030 [-0.105, +0.045] |
| LINE_BREAK_RETEST | 1R | 680 | 11.7 | 2.3 | 45.9 [42.2, 49.6] | 50.9 | -0.099 [-0.178, -0.022] | -0.137 | -0.105 | +0.006 [-0.094, +0.101] |
| LINE_BREAK_RETEST | 2R | 680 | 11.7 | 2.3 | 30.4 [27.1, 34.0] | 34.5 | -0.117 [-0.217, -0.019] | -0.154 | -0.128 | +0.011 [-0.115, +0.128] |
| PATTERN_NECK | 1R | 151 | 2.6 | 0.5 | 51.7 [43.7, 59.5] | 48.9 | +0.053 [-0.102, +0.223] | +0.026 | - | - |
| PATTERN_NECK | 2R | 151 | 2.6 | 0.5 | 33.8 [26.7, 41.6] | 34.9 | -0.031 [-0.268, +0.218] | -0.058 | - | - |

months with data: 58 (TRAIN 24, TEST 18, LATE 16)

### Level signals by kind of level (1R target, real only)

| trigger | level kind | period | n | win % [Wilson95] | break-even % | mean R [month boot 95] |
|---|---|---|---|---|---|---|
| LEVEL_REJECT | respected swing band (>=2 reversals) | TRAIN | 308 | 51.0 [45.4, 56.5] | 51.4 | -0.009 [-0.132, +0.108] |
| LEVEL_REJECT | respected swing band (>=2 reversals) | TEST | 261 | 49.0 [43.0, 55.1] | 50.6 | -0.030 [-0.172, +0.110] |
| LEVEL_REJECT | respected swing band (>=2 reversals) | LATE | 255 | 52.2 [46.0, 58.2] | 51.8 | +0.007 [-0.128, +0.126] |
| LEVEL_REJECT | respected swing band (>=2 reversals) | ALL | 824 | 50.7 [47.3, 54.1] | 51.3 | -0.011 [-0.088, +0.062] |
| LEVEL_REJECT | prev day/week high-low | TRAIN | 1005 | 47.4 [44.3, 50.5] | 50.8 | -0.067 [-0.143, +0.017] |
| LEVEL_REJECT | prev day/week high-low | TEST | 698 | 47.1 [43.5, 50.8] | 51.0 | -0.077 [-0.168, +0.011] |
| LEVEL_REJECT | prev day/week high-low | LATE | 602 | 47.2 [43.2, 51.2] | 50.8 | -0.073 [-0.144, -0.004] |
| LEVEL_REJECT | prev day/week high-low | ALL | 2305 | 47.2 [45.2, 49.3] | 50.9 | -0.071 [-0.117, -0.024] |
| LEVEL_BREAK_RETEST | respected swing band (>=2 reversals) | TRAIN | 365 | 47.7 [42.6, 52.8] | 50.1 | -0.047 [-0.149, +0.057] |
| LEVEL_BREAK_RETEST | respected swing band (>=2 reversals) | TEST | 239 | 48.1 [41.9, 54.4] | 50.7 | -0.052 [-0.175, +0.070] |
| LEVEL_BREAK_RETEST | respected swing band (>=2 reversals) | LATE | 238 | 49.6 [43.3, 55.9] | 50.2 | -0.012 [-0.131, +0.090] |
| LEVEL_BREAK_RETEST | respected swing band (>=2 reversals) | ALL | 842 | 48.3 [45.0, 51.7] | 50.3 | -0.039 [-0.102, +0.026] |
| LEVEL_BREAK_RETEST | prev day/week high-low | TRAIN | 933 | 48.1 [44.9, 51.3] | 50.7 | -0.050 [-0.109, +0.012] |
| LEVEL_BREAK_RETEST | prev day/week high-low | TEST | 617 | 48.3 [44.4, 52.2] | 50.6 | -0.044 [-0.112, +0.035] |
| LEVEL_BREAK_RETEST | prev day/week high-low | LATE | 539 | 45.6 [41.5, 49.9] | 50.9 | -0.103 [-0.211, +0.005] |
| LEVEL_BREAK_RETEST | prev day/week high-low | ALL | 2089 | 47.5 [45.4, 49.7] | 50.7 | -0.062 [-0.107, -0.017] |

## 4. Placebo: matched and seeded?

| trigger | real n | placebo n per seed (1..5) | long % real / placebo | TRAIN/TEST/LATE % real vs placebo | hour-of-day distribution distance | median risk pips real / placebo | median distance ATR real / placebo | time-exit % real / placebo | from respected-level parent % real / placebo |  |
|---|---|---|---|---|---|---|---|---|---|---|
| LEVEL_REJECT | 3129 | 3152 3060 3101 3107 3208 | 50.2 / 54.8 | 42 / 31 / 27  vs  42 / 30 / 28 | 6.4% | 19.7 / 20.2 | 0.36 / 0.35 | 0.1 / 0.1 | 26.3 / 27.1 |  |
| LEVEL_BREAK_RETEST | 2931 | 2982 2957 2876 2938 3045 | 55.5 / 52.8 | 44 / 29 / 27  vs  42 / 31 / 26 | 4.4% | 19.6 / 20.1 | 0.29 / 0.28 | 0.0 / 0.1 | 28.7 / 28.3 |  |
| LINE_TOUCH | 1858 | 1572 1585 1592 1584 1585 | 49.8 / 50.2 | 42 / 32 / 26  vs  43 / 31 / 26 | 8.3% | 13.5 / 14.0 | 0.39 / 0.40 | 0.0 / 0.1 | - |  |
| LINE_BREAK_RETEST | 680 | 603 596 611 588 628 | 52.6 / 52.1 | 43 / 33 / 25  vs  42 / 34 / 24 | 10.5% | 15.1 / 15.7 | 0.52 / 0.51 | 0.0 / 0.0 | - |  |
| PATTERN_NECK | 151 | 0 (no placebo exists) | - | - | - | - | - | - | - | - |

Placebo level signals whose fake band overlaps a REAL alive level band at the previous bar: 3274 of 32729 = 10.0% (contamination: these fakes sit on a real level).
Seed: rec.py SEED=20261223, one generator per (pair, placebo group); a second full run gave identical triggers (table 1, last row per pair).

## 5. Charts

- README lists 40 charts; re-running the sampler (seed 20261223) gives the same 40 cases in the same order: True
- PNG files present: 40; every README case has its file: True
- geometry drawn = geometry recorded by the recogniser in my independent re-run (same dict): 40 of 40
- sampled pairs: {'EURUSD': 10, 'AUDUSD': 10, 'GBPUSD': 8, 'USDJPY': 6, 'EURJPY': 6}; periods: {'TRAIN': 16, 'TEST': 15, 'LATE': 9}
- sampling rule (charts.py pick): per trigger, 4 winners and 4 losers; for each outcome the pair order is a random permutation, one case drawn uniformly at random from each of the first 4 pairs. No sorting by result size or looks.

| trigger | population n | median distance ATR: all / sample | median touches: all / sample | respected share: all / sample |
|---|---|---|---|---|
| LEVEL_REJECT | 3129 | 0.36 / 0.25 | 1.0 / 1.0 | 26% / 25% |
| LEVEL_BREAK_RETEST | 2931 | 0.29 / 0.37 | 1.0 / 1.5 | 29% / 50% |
| LINE_TOUCH | 1858 | 0.39 / 0.41 | 4.0 / 4.0 | - |
| LINE_BREAK_RETEST | 680 | 0.52 / 0.41 | 5.0 / 4.0 | - |
| PATTERN_NECK | 151 | 0.34 / 0.28 | nan / nan | - |

