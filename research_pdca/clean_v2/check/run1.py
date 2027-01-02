import sys, pickle
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from mine import *
D = Data(load())
S = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
for inc in (False, True):
    V, kept = base(D, close_incl=inc)
    rows = []
    for v, e in kept:
        r = dict(T=pd.Timestamp(e["T"]), s=e["s"], tf=v["tf"], year=year(e["T"]), C=e["s"]*e["C"], start=e["s"]*v["a"], end=e["s"]*v["z"])
        for X in ("X0", "X1", "X2"):
            t = trade(D, e, X); r[X] = t["pips"] if t else np.nan
        rows.append(r)
    d = pd.DataFrame(rows).sort_values("T")
    d.to_csv(Path(__file__).parent / f"my_trades{'_incl' if inc else ''}.csv", index=False)
    print("close_incl", inc, "visits", len(V))
    for y in (1, 2):
        z = d[d.year == y]
        for X in ("X0", "X1", "X2"):
            p = z[X].dropna(); eq = p.cumsum()
            print(y, X, "n", len(p), "win %.0f" % (100*(p > 0).mean()), "pips %.0f" % p.sum(), "worst %.0f" % p.min(),
                  "dd %.0f" % (np.maximum.accumulate(np.maximum(eq, 0)) - eq).max(), "wo5 %.0f" % p.sort_values().iloc[:-5].sum())
