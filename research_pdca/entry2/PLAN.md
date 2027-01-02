# Second entry (M259): plan, written before any outcome of these candidates was computed

Experiment, not a study of record; `study_gate.py` not passed, pictures not approved.
USDJPY, entries 2022-02-11..2024-01-31, data < 2024-02-01 (`own.load()`). y1 to 2023-01-31, y2 from 2023-02-01.

## Common (written for buys; sells = the same rules on mirrored bars)
- Frames, direction rule, 5/5 swings, Friday-17:00 bar drop, spread floor 0.4: clean_v2/code/v2.py and own.py, unchanged.
- "D and H4 up" is read at the signal bar (closed bars only). A swing is used only after its 5 right bars closed.
- "M15 trigger" = a bar after the touch bar that closes above its open and above the previous M15 close. If the direction
  filter or the stop check fails on a trigger bar, the next trigger bar is tried. One entry per setup.
- Invalidation place = the price named below. Stop place = it minus (spread + 1 pip). No entry if close <= stop place.
- Target (previous extreme) = highest high from the start of the named swing to the signal bar.

## Candidates
- A1 / A4 (H1 / H4): a frame bar is the first to close above the latest confirmed swing high of that frame. Price later
  touches that broken high (M15 low <= it); buy on the M15 trigger. Dead when a frame bar closes below the lowest low
  made between that high and the breaking bar (= invalidation). A newer break on the same frame replaces the setup.
  Target from the broken high's bar.
- B1: H1 direction flips from down to up while D and H4 are up; buy at that H1 close. Invalidation = lowest low of the
  H1 pullback. Target from the top the pullback started at.
- B2: same flip; wait for price to return to the broken return high, M15 trigger. Dead on an H1 close below the pullback
  low; a newer flip replaces it.
- C: the first H1 close of a trading day above yesterday's high (NY-close days). First return to yesterday's high the
  same day, M15 trigger. Invalidation = the day's low up to the breaking bar; dead on an H1 close below it; the setup
  ends with the day. Target from the day's start.
- D1 / D4 (H1 / H4): D, H4 and the line's frame up. Line through the last two confirmed swing lows of the frame, the
  second higher. Dead when a frame bar closes below the line (checked from the first low on). After confirmation, price
  first above the line, then an M15 low <= line (the third touch), M15 trigger closing above the stop place. A new pair
  is a new line. Invalidation = the line's value at the signal. Target from the second low.
- E: an H1 bar trades below the latest confirmed H1 swing low for the first time; that bar or one of the next 3 closes
  above it; buy at that close. D, H4 up. Invalidation = lowest low of the failed break. Target from the swing low's bar.
- F1: only D up. First daily close above the latest confirmed daily swing high; price returns to that high (H1 low);
  buy at the first later H1 bar closing above its open and the previous H1 close. Dead / invalidation / target as A.
- F2: only D up. Daily wave as clean v2 (protected low -> highest high). An H1 low reaches 50% of it; buy as F1.
  Invalidation = wave start (dead if traded below); target = wave end. One entry per (start, end).
- G (control): clean v2 entries (World.entries(V2)); invalidation = wave start, target = wave end.

## AI assumptions (the request does not fix them)
A invalidation = low of the breaking leg; setups replaced by newer ones and otherwise live until dead. C expires at day
end; its invalidation = day low. D requires the line's frame up; line measured on frame bar count; dead check starts at the
first low. E: the breaking bar counts as one of the 4. F: touch and trigger on H1 bars. No de-overlap across setups
except identical (side, signal bar).

## Readings (1m delay, +0.5 pip, bid/ask, stop first in a shared minute, open at data end closed at last price)
1. Symmetric: stop = target = d, d = fill - stop place; also d = 20 and 40 pips. Win = pips > 0.
2. Chart-place: stop place, target = previous extreme. No trade if the fill is not between them.
3. Excursion: best / worst move from fill in pips within 4 / 24 / 72 clock hours, medians.
Random: for each entry, 1000 M15 bars of the same side and year drawn (seed 3) from all bars where the candidate's direction
filter holds (A, B, C, E: D+H4; D: D+H4+frame; F: D; G: D+H4+the entry's wave frame); same distances in pips as the entry.
p = share of draws >= real.

## Flags
Candidate cells = 10 candidates x 2 years x 4 money/win readings (sym own, sym 20, sym 40, chart).
Flag = symmetric (own d) win share above the random mean in BOTH years AND chart-place pips > 0 in BOTH years.
Chance = share of random draws meeting the same rule, summed over candidates. Strict flag: also p <= 0.05 both years.
Best 2 for cards = flagged first, then by the smaller of the two years' (symmetric win - random mean). Cards: 6 each,
seed 89, before-picture only. No parameter is changed after results are seen.
