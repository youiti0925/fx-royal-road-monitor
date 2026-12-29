# How to mark one scene (experiment; you never see what happened afterwards)

Each scene sNN is one candidate trade (side given in the title: 買い = buy, 売り = sell) shown as 4 picture parts sNN_1of4.png … sNN_4of4.png (weekly, daily, 4-hour, 1-hour, 5-minute charts, then a block of computed numbers). Everything shown was known at the decision time.

For each scene, open the 4 parts with the Read tool, LOOK at the charts yourself, and give every one of the 45 items in items.csv exactly one mark for THIS candidate:
- o  = the requirement is met here (for a "forbid" item: the forbidden thing is NOT happening, i.e. fine)
- x  = not met (for "forbid": the forbidden thing IS happening)
- h  = half / mixed / met on one timeframe and not on another
- q  = cannot be judged from the sheet (say what is missing). q is honest and expected for things the sheet says are 未取得 (not collected).
Rules: judge from what the charts show first; the computed numbers help but if your eye disagrees with a computed label (for example a "double top" that does not look like one, a level that is not really a level), mark by your eye and say so in the note. Never mark o because a number exists; mark o only if the requirement itself is satisfied for this trade. K59 (review after results) is always q here.
Also give one overall answer per scene by the method as a whole: take or pass ("if in doubt, stay out").

Output CSV, one row per scene x item (45 rows per scene) plus one row per scene with id=ALL:
scene,id,mark,note
s01,K01,h,"yield gap favours the buy; central bank stance not collected"
…
s01,ALL,pass,"wall 16 pips ahead, reward under 2x risk"
note: under 100 characters, a fact (number/place), no commas problems (quote it).
