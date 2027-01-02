"""python -B why.py : for every old-only trade, the first cumulative step that removes it and old pips. Data < 2024-02-01."""
import v2, pandas as pd
W = v2.World(); Eo, T = W.trades(v2.OLD); En = W.entries(v2.V2)
kn = set(zip(En.s, En.time)); L = {s: __import__("own").mirror(W.D.B["M15"], s) for s in (1, -1)}
cum = [set(zip(d.s, d.time)) for d in (W.entries(frozenset(v2.STEPS[:i+1])) for i in range(len(v2.STEPS)))]
rows = []
for r in Eo.sort_values("time").itertuples():
    if (r.s, r.time) in kn: continue
    step = next((v2.STEPS[i] for i, k in enumerate(cum) if (r.s, r.time) not in k), "?")
    p = T[(T.time == r.time) & (T.s == r.s)].set_index("exit").pips.round().to_dict()
    low = L[r.s]["l"][r.ti+1:r.u+1].min()
    rows.append(dict(time_jst=r.time + pd.Timedelta("9h"), htf=r.htf, removed_by=step, below_start=bool(low < r.bar["a"]), **p))
d = pd.DataFrame(rows); d.to_csv(v2.HERE / "tables/old_only_reason.csv", index=False)
print(d.to_string(index=False)); print(d.groupby("removed_by")[["X0", "X1", "X2"]].agg(["size", "sum"]))
