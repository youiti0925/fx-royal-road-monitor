"""Round 2: first-minute(s) adverse move as a 'no follow-through' sign (TRAIN only).  State = exit-side open quote N minutes after the fill, in R."""
from common2 import *
mkt = train_market(); ctx = Context(mkt)
for method in ("SWEEP", "ORB"):
    tr = current(mkt, ctx, method); tr["year"] = tr.entry_time.dt.year
    for N in (1, 5):
        mv = []
        for t in tr.itertuples(index=False):
            i = int(t.i_entry); j = int(np.searchsorted(mkt.ts, mkt.ts[i] + np.timedelta64(N, "m"))); side = int(t.side)
            mv.append(side * ((mkt.bo[j] if side > 0 else mkt.ao[j]) - t.entry) / PIP if j <= t.i_exit else np.nan)
        tr[f"mv{N}"] = mv; tr[f"mvR{N}"] = tr[f"mv{N}"] / tr.risk_pips
        for col, bins in ((f"mv{N}", [-99, -4, -2, -1, 0, 1, 2, 99]), (f"mvR{N}", [-9, -.2, -.1, -.05, 0, .05, .1, 9])):
            g = tr.groupby(pd.cut(tr[col], bins), observed=True)
            print(f"\n{method}: open result {N} min after the fill ({'pips' if col.startswith('mv') and 'R' not in col else 'R'}) -> final R of the trade as taken")
            print(pd.DataFrame({"n": g.size(), "win%": g.R.apply(lambda x: (x > 0).mean() * 100), "meanR": g.R.mean(), "R22": g.apply(lambda x: x.R[x.year == 2022].mean()), "R23": g.apply(lambda x: x.R[x.year == 2023].mean())}).round(3).to_string())
    if method == "ORB":
        tf = tr[tr.entry_time.dt.weekday != 0]
        print("\nORB Tue-Fri: as is", round(tf.R.mean(), 3), len(tf))
