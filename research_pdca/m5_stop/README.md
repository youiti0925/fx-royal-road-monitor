# m5_stop (実験; study_gate not passed; observation only; READY通知不可 / 売買未使用)

State 2026-12-29: PICTURES ONLY. No outcome, win/loss or trade table exists. Nothing after the fill is drawn.
USDJPY 2022-02-11..2024-01-31 (development years, used many times).
Conditions: of 45 required items, 5 in, 13 half, 27 not in (CONDITIONS_USED.csv). Not the royal-road verification.
The system looks at: H4 (big) or H1 (small) Dow direction, pullback >= 1 ATR, M5 double bottom/top or (inverse) H&S, K28 neck break, return to the neck.
It does not look at: weekly/daily, events, lines other than the neck, indicators, confirmation candle, reward/risk filter.

Run: `python -B code/m5.py`. Pictures: docs/research/m5_stop/sample_*.png. Numbers: tables/samples.csv, tables/counts.csv.

Stops (buffer = spread at fill + 1 pip, AI): A = outside the last M5 swing (2 bars each side) before the fill; B = outside the neckline;
C = outside the deepest point of the pattern (H&S: head); D = outside the right shoulder (double: the second bottom/top) - the slides' shape.

## Counts (two years, K28 break, order within 12 bars; counts only)
- BIG: 37 patterns, 19 filled (13 buys). H&S 3 patterns, 3 fills (1 sell).
- SMALL: 79 patterns, 49 filled (31 buys). H&S 2 patterns, 2 fills; both are the same events as BIG H&S fills, so 3 distinct H&S in all.
- Far below the owner's target (M200: small several a day, big weekly or 3 a week).
- Pictures show filled orders only. 18 (BIG) and 30 (SMALL) patterns that never filled are not drawn.

## Fixed while checking the pictures
- Last candle included the whole fill minute, so it showed price after the entry (small 3 ran past stop A). Now it ends at the entry price.
- Sell label wording; right-hand labels cut off; leader lines through labels; ratio text over the H1 date axis.

## Per picture
Q1 fill at the line: YES in all 16 (entry = neckline, 0.0 pips; true by construction, no reversal sign: conflicts with K24).
Columns below: stops A/B/C/D in pips (x pattern height). MM = measured-move distance; MM/stop for D is the slide's ratio. PE = previous extreme.
"Slide" = entry at neck, stop at right shoulder (D), measured-move target farther than the stop. Entry and D are drawn that way in all 16.

- big1 buy double. A 27.1 (1.05) B 1.4 (0.05) C 27.1 D 27.1 (1.05). MM 25.7, PE 64.3.
  Farther: MM no (A,C,D), yes B; PE yes all. Eye: yes. Late: no. A: yes (second bottom). Slide: NO, MM/D 0.95.
- big2 buy double. A 15.5 (1.10) B 1.4 (0.10) C 15.5 D 15.5. MM 14.1, PE 130.1.
  Farther: MM no (A,C,D); PE yes. Eye: yes, small W inside a long fall. Late: no. A: yes. Slide: NO, 0.91.
- big3 buy double. A 32.5 (0.98) B 1.7 (0.05) C 34.7 D 34.7 (1.05). MM 33.0, PE 49.0.
  Farther: MM only than A (1.02, about equal) and B; PE yes. Eye: yes, middle is messy. Late: no, but break was one big bar.
  A: yes, roughly (foot of the break bar, about the second bottom). Slide: NO, 0.95.
- big4 buy double. A 24.8 (0.99) B 1.5 (0.06) C 26.6 D 26.6 (1.06). MM 25.1, PE 136.8.
  Farther: MM about equal to A (1.01), not C/D; PE yes. Eye: yes, but it is a base with several lows. Late: no. A: yes. Slide: NO, 0.94.
- big5 buy inverse H&S. A 27.9 (0.70) B 1.7 (0.04) C 41.4 D 22.2 (0.56). MM 39.7, PE 125.7.
  Farther: MM than A, B, D; not C (0.96). PE yes. Eye: shoulders and head yes; the neck is one wick of one bar.
  Late: YES - price ran 52.9 pips past the neck (beyond the MM target) before coming back. The break is a news-like spike.
  A: NO (wick of the spike bar; a person would point at the right shoulder). Slide: yes, 1.79 (below 2).
- big6 buy double. A 20.4 (1.07) B 1.4 (0.07) C 20.4 D 20.4. MM 19.0, PE 55.0.
  Farther: MM no (A,C,D); PE yes. Eye: yes. Late: no. A: yes. Slide: NO, 0.93.
- big7 sell double (extra). A 7.6 (0.38) B 1.4 (0.07) C 21.2 D 21.2 (1.07). MM 19.8, PE 40.5.
  Farther: MM than A, B only; PE yes. Eye: yes. Late: no. A: doubtful (a tiny bump in the fall). Slide: NO, 0.93.
- big8 sell double (extra). A 29.1 (0.97) B 2.0 (0.07) C 32.0 D 32.0 (1.07). MM 30.0, PE 496.0.
  Farther: MM about equal to A (1.03), not C/D; PE yes. Eye: yes, clear. Late: no. A: yes. Slide: NO, 0.94.
  WRONG-LOOKING: H1 shows a clear 5-yen rise; calling it a "pullback in a downtrend" does not match the eye.
- big9 buy inverse H&S (extra). A 9.6 (0.91) B 2.5 (0.24) C 13.0 D 9.6 (0.91). MM 10.5, PE 14.1.
  Farther: MM than A, B, D; not C. PE yes. Eye: NO - 10 pips, spans the weekend (Sat morning to Mon 07:00).
  Late: no. A: yes. Slide: barely, 1.09. Should not be an entry.
- big10 sell H&S (extra). A 22.4 (0.48) B 1.5 (0.03) C 48.5 D 22.4 (0.48). MM 47.0, PE 388.1.
  Farther: MM than A, B, D; C about equal (0.97). PE yes. Eye: yes locally (higher highs than the left shoulder exist further left).
  Late: no. A: yes (right shoulder). Slide: yes, 2.10. Same direction doubt as big8 (H1 is rising).
- small1 buy double. A 17.8 (0.95) B 1.4 (0.07) C 20.2 D 20.2 (1.07). MM 18.8, PE 92.0.
  Farther: MM than A (1.06), not C/D; PE yes. Eye: weak (bottoms 3 bars apart, first is a single wick).
  Late: YES (ran 19.3 past the neck, already at the MM target). A: yes. Slide: NO, 0.93.
- small2 buy double. A 14.8 (1.29) B 8.9 (0.77) C 20.4 D 20.4 (1.77). MM 11.5, PE 26.2.
  Farther: MM only than B; PE than A, B, C, D (1.28). Eye: weak (flat box, bottoms 4.5 h apart). Late: no.
  A: NO (wick of the break bar itself). Slide: NO, 0.56. Friday close, spread 7.9 pips: should not be an entry.
- small3 sell double. A 20.8 (1.02) B 1.4 (0.07) C 21.7 D 21.7. MM 20.3, PE 101.2.
  Farther: MM no (A,C,D); PE yes. Eye: yes. Late: YES (ran 33.3 past the neck, beyond the MM target). A: yes. Slide: NO, 0.94.
- small4 buy double. A 15.4 (1.05) B 1.5 (0.10) C 16.1 D 16.1. MM 14.6, PE 18.6.
  Farther: MM no; PE yes (1.16-1.21, barely). Eye: yes, small, second bottom is one wick. Late: no. A: yes. Slide: NO, 0.91.
- small5 buy double. A 26.1 (1.06) B 1.4 (0.06) C 26.1 D 26.1. MM 24.7, PE 99.1.
  Farther: MM no; PE yes. Eye: yes. Late: no. A: yes. Slide: NO, 0.95.
- small6 buy double. A 9.9 (0.46) B 1.4 (0.06) C 23.1 D 23.1 (1.06). MM 21.7, PE 16.7.
  Farther: MM than A, B only; PE than A, B only (C/D no, 0.72). Eye: yes, clear. Late: no, but the prior high is just above.
  A: yes (small higher low before the break). Slide: NO, 0.94.

## What the pictures say
- Double bottom/top with entry at the neck and stop beyond the pattern: the measured move is about the SAME size as the stop
  (all 13 doubles D: 0.56-0.95). This is built into the shape, not a bug. It clashes with M342 (equal = do not enter) and the slide's 1:2.
- Only H&S with a high right shoulder gives a ratio above 1 with stop D (1.09, 1.79, 2.10).
- Stop A equals the pattern end in most doubles, so A does not shorten the stop there. It is shorter only when a later small swing exists,
  and in 2 pictures that swing is not one a person would point at.
- Stop B (1.4-2.5 pips) is noise-sized; as a "body close" rule the real loss is unknown from a picture.
- Not fixed (left as is): late fills after the target was already reached (big5, small1, small3); weekend / Friday-close patterns
  (big9, small2); direction rule that sells into large rises (big8, big10). No cut-off (look-ahead) re-run was done for this code.
