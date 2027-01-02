# "MSA" as an entry-timing tool (2026-12-27)

Observation only. Counts and pictures; no trade outcomes, no win/loss. Not a study result, no owner approval.

**Bottom line: no source was found that uses "MSA" as the name of an FX entry signal. The ranking below is AI judgement.**

## Ranking
Clues: 1 simple/common, 2 times the entry, 3 "a certain cycle", 4 with the trend, 5 screen-bound, small quick trades. (4 and 5 fit nearly every candidate, so they do not separate them.)

| rank | candidate | 1 | 2 | 3 | 4 | 5 | name | sure |
|---|---|---|---|---|---|---|---|---|
| 1 (A) | Moving average (SMA) pullback and rebound | yes | yes | partly: price keeps coming back to the line | yes | yes | "SMA" with two letters swapped (guess) | low-medium |
| 2 (B) | Market structure: lower-frame break (MSS/BOS; "market structure analysis") | partly (popular on SNS, more to judge) | yes | partly: waves repeat | yes | yes | initials fit; abbreviation "MSA" not seen | low |
| 3 (C) | MACD cross after the pullback | yes | yes | yes, crosses back and forth | yes, with a higher-frame filter | yes | shares M, A only | low |
| 4 | Stochastic (or RSI) cross, two frames | yes | yes | best "cycle" picture | yes | yes | no letter match | low |
| 5 | MAS (MA method, one note page) | unknown | yes (20 above 80) | no | yes | partly | anagram; one personal page | very low |
| 6 | GMMA / perfect order / MTF analysis (MTA) | yes | partly | no | yes | partly | no | very low |
| 7 | MESA / Ehlers sine wave | no | yes | yes | only as a switch | yes | one letter off | very low |
| 8 | Session-time cycle (Tokyo/London/NY) | yes | partly | "time cycle" | yes | yes | no | very low |
| 9 | Momentum Structural Analysis (M. Oliver) | no | no rule seen | no | - | no (long term) | exact letters | very low |

Previous first place (MMA cycle theory, low-to-low counting) is dropped: the owner said it is about entry timing (M316).

## Rules built
Common: direction = last closed H4 bar's big-wave state (research_pdca/scene3 V2, imported read-only). Signals only in that direction; judged at bar close. Mirrored for down.
- A: low <= SMA10 or SMA25, close back above it, bullish bar, SMA25 rising, previous 3 lows above that line.
- B: last confirmed swing high is lower than the one before (pullback), bar closes above it for the first time.
- C: MACD(8,17,9) crosses above its signal line. The source's "histogram expanding" is automatically true at the cross bar.

### AI assumptions (not in any source or from the owner)
- Using H4 (not the source's 15m/1H) for direction on all three; the scene3 wave-state constants.
- A: "rebound" = bullish close above the line; "first return" = 3 bars clear; "rising" = SMA25 above previous bar; SMA (not EMA).
- B: swing width 6 is from the Dow page, not the MSS page; strict/tie handling; once per swing.
- C: no requirement that the cross is below zero; first 50 bars dropped.
- Applying M5 rules unchanged to M15 and M1.
- Pullback (description only): highest high of the 40 bars before the signal to the lowest low after it.

## Counts, USDJPY bid 2022-02-11..2024-01-31 (507 trading days)
Big-wave direction is known 67% of the time; about 65-70% of signals are buys.
Owner's targets: small waves several a day; big waves about once a week.

| frame | | signals | per week | per day (mean / median) | days with none | bars between, median (25-75%) | bars after pullback low, median (25-75%) | pips from the low, median |
|---|---|---|---|---|---|---|---|---|
| M15 | A | 402 | 4.0 | 0.79 / 0 | 52% | 49 (17-98) | 3 (0-13) | 16.0 |
| M15 | B | 343 | 3.4 | 0.68 / 1 | 48% | 73 (47-108) | 15 (6-21) | 37.5 |
| M15 | C | 1593 | 15.7 | 3.14 / 4 | 27% | 18 (11-27) | 5 (3-10) | 23.3 |
| M5 | A | 1071 | 10.6 | 2.11 / 2 | 31% | 59 (21-123) | 2 (0-12) | 7.9 |
| M5 | B | 1049 | 10.3 | 2.07 / 2 | 27% | 77 (52-114) | 14 (7-21) | 20.4 |
| M5 | C | 4962 | 48.9 | 9.79 / 12 | 24% | 18 (10-26) | 5 (3-10) | 12.4 |
| M1 | A | 5067 | 50.0 | 9.99 / 11 | 24% | 64 (23-133) | 3 (0-12) | 3.4 |
| M1 | B | 5177 | 51.1 | 10.21 / 13 | 24% | 78 (51-118) | 14 (7-20) | 9.1 |
| M1 | C | 24914 | 245.7 | 49.12 / 67 | 24% | 18 (11-26) | 5 (3-9) | 5.1 |

- Against "several a day": M5 A and B give about 2 a day; M5 C and all M1 give about 10 or more; M15 A and B are under 1.
- Against "once a week" for big waves: none of these is a big-wave tool; even M15 gives 3 to 16 a week.
- The three rarely point at the same bar (within 3 bars: A with B or C 4-19%; B with C about 40-47%). They are different entries.

## Is there "a certain cycle"? Not seen.
Same triggers on fake prices (each 1-minute move flipped up/down by coin, seed 100) give practically the same spacing (tables/spacing_real_vs_fake.csv; no direction filter).
M5 median gap real / fake: A 62 / 60, B 79 / 79, C 18 / 18. Spread (sd/mean): A 1.04 / 1.04 (as irregular as chance), B 0.63 / 0.62, C 0.59 / 0.61.
So B and C look regular because of how the tool is built, not because the market has a cycle there. This says nothing about other definitions of cycle, or about win rate.

## Pictures (docs/research/round100/)
A_4scenes.png, B_4scenes.png, C_4scenes.png: M5, random (seed 100), cut at the signal. compare_ABC.png: one pullback, random (seed 100) out of 335 where all three fired close together; a filtered pick, not typical.
Limits seen on the pictures: A also fires in flat chop (scene 3); C can fire against a still-running pullback (scene 1: sells after a steep rise); the yellow "pullback" is a mechanical mark and sometimes marks a small or odd stretch.

## Uncertain
- What the owner means by MSA. It may be none of these.
- Japanese YouTube/X usage was not read.
- The wave-direction code (scene3) is itself unapproved.

## Read / not read
Read: CLAUDE.md, LESSONS.md, msa_meaning.md, owner_decisions.md (MSA entries, latest entries), pages in SOURCES.md. Not read: the owner's original materials and owner_messages.txt this round, CORE.csv.

Code: code/common.py, counts.py, fake.py, pics.py. Tables: tables/.
