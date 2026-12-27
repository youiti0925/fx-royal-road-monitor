"""python -B notes.py : AI's one line per card (by eye, after looking at every sheet) -> tables/g_cards_y1.csv"""
from pathlib import Path
import pandas as pd
K = {"A": "stopped, then reached the target within 48 bars", "B": "sold late after a big fall; market came back",
     "C": "bought a rising chart; turned down after entry", "D": "bought although a sharp fall or lower high was already on screen",
     "E": "went sideways for days, then stopped"}
L = """A|37-pip dip to the stop, 75 SMA held, then ran past the target
D|spike top a day earlier, entry at a lower high; fell and the trend turned
A|one large down candle took the stop, then went above the target
C|same move as loss 3 one hour later: one large candle down; rallied to just short of the target
A|small 30-pip dip took the stop, then a very strong rise
A|stopped on the next bar as the pullback went on, then 75 SMA held and it passed the target
E|sideways for 5 days; stopped after 115 bars (beyond the card)
C|jumped halfway to the target, then faded and broke the 75 SMA
B|sold near the low after a big drop; drifted back up to the stop
C|got 85% of the way, then one large fall next day
C|same episode as loss 10, 3 hours later, stop further away
A|big entry candle; next bar's wick took the stop, then far past the target
A|next bar's long lower wick took the stop, then rose to near the target and beyond
A|15-pip stop at a flat top, taken by noise; then rose (crash a day later)
A|same as loss 14, four hours later, 29-pip stop
D|price had already fallen from the top to under the 75 SMA; one rebound candle failed
A|bounce took the stop in 5 bars; the fall resumed and reached the target later
B|sold at the end of a long fall; market turned up (137 pips)
B|same episode as loss 18, one hour later (166 pips)
B|same episode, third sell (193 pips)
B|same episode, fourth sell (215 pips)
B|sold after a 5-yen one-day crash; drifted back to the stop
B|sold at the low of a long fall; bounced to the stop in 7 bars
B|same fall, sold again half a day later; bounced to the stop
D|huge fall from the top just before entry; next bar kept falling
D|entry candle spiked at the earlier highs and reversed at once
D|same spike as loss 26, one hour later, stop 170 pips""".splitlines()
W = """flat above the 20 SMA, broke out, target in 3 bars
steady trend, target in 14 bars
strong trend went straight on
same move as win 3, two hours later
dip then strong continuation
steady staircase continued
two days sideways, target only at bar 48
dip, then jumped in 2 bars
pause, then rally
went on after a big spike bar
flat top broke upward; crashed after the target was hit
sharp fall just before entry (looks like loss 25); hit the target, then collapsed""".splitlines()
p = Path(__file__).resolve().parents[1] / "tables/g_cards_y1.csv"
C = pd.read_csv(p)
C["kind"] = [K[x.split("|")[0]] for x in L] + [""] * len(W)
C["what"] = [x.split("|")[1] for x in L] + W
C.to_csv(p, index=False)
lose = C[C.card.str.startswith("g_loss")]
print(lose.groupby("kind").pips.agg(["size", "sum"]).round().to_string())
ep = lose.iloc[17:21]; print("Dec 2-5 sells", round(ep.pips.sum()), "year-1 net without them", round(-644 - ep.pips.sum()))
