"""Round 3: ORB profit-lock grid (TRAIN only): once the trade has been +aR in profit, from the next minute the stop moves to entry + lock R."""
from common3 import *
mkt = train_market(); ctx = Context(mkt); tr = current3(mkt, ctx, "ORB")
rows = []
for a, lock in ((None, 0), (0.5, 0.1), (0.6, 0.1), (0.6, 0.25), (0.7, 0.25), (0.75, 0.1), (0.75, 0.25), (0.75, 0.4), (0.8, 0.25), (0.8, 0.4), (0.9, 0.25), (0.9, 0.5)):
    for cost in (0.3, 0.8):
        s, R = apply(mkt, tr, f"lock: after +{a}R stop to +{lock}R" if a else "as is", cost=cost, **({} if a is None else dict(be_at=a, be_lock=lock)))
        if cost == 0.3:
            w = R > 0; b = c = 0
            for x in w: c = 0 if x else c + 1; b = max(b, c)
            s["maxLS"] = b; s["margin"] = s["win%"] - s["BE%"]; keep = s
        else: keep["c0.8"] = R.mean(); keep["win0.8"] = (R > 0).mean() * 100
    rows.append(keep)
show(rows)
