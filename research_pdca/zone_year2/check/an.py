import sys, pickle
sys.dont_write_bytecode = True
from pathlib import Path
from own import *
S = Path(sys.argv[1])
D, vis = pickle.load(open(S / "vis.pkl", "rb"))
W = Walk(D)
def both(t, cost=0.0): return " | ".join(f"Y{y} {line(t[t.year==y], cost)}" for y in (1, 2))
base = {}
for read in ("s786", "sstart"):
    d = rows_for(vis, "E2", read)
    print("\n=====", read)
    for nm, kw in (("close fill (theirs)", dict(mode="close")), ("next 1m open", {}), ("next open +1min", dict(delay=1)), ("+5min", dict(delay=5)), ("+15min", dict(delay=15))):
        t = W.table(d, **kw); print(f"{nm:22s}", both(t))
        if nm == "next 1m open": base[read] = t
    t = base[read]
    for c in (0.5, 1.0): print(f"next open, extra {c}", both(t, c))
    for f in (1.0, 2.0): print(f"spread floor {f} ", both(Walk(D, f).table(d)))
    s = d.s; sd = (d.close - d.stop) * d.s / PIP; td = (d.target - d.close) * d.s / PIP
    spread = [(W.ask[3][i-1] - W.bid[3][i-1]) / PIP for i in np.searchsorted(D.t, d.time.values.astype("datetime64[ns]"))]
    for y in (1, 2):
        m = d.year == y
        print(f"Y{y} stop pips median {sd[m].median():.1f} (q10 {sd[m].quantile(.1):.1f} q90 {sd[m].quantile(.9):.1f}) target median {td[m].median():.1f} (q10 {td[m].quantile(.1):.1f} q90 {td[m].quantile(.9):.1f}) spread med {np.median(np.array(spread)[m]):.1f}")
        x = t[t.year == y]
        p = (sd / (sd + td))[m]
        print(f"Y{y} no-edge (random-walk) win rate implied by geometry {100*p.mean():.1f}%  actual {100*(x.pips>0).mean():.1f}%;  unresolved {x.pips.isna().sum()}")

t = base["s786"].copy()
t["month"] = t.time.dt.strftime("%y-%m")
print("\n== concentration (next open)")
g = t.groupby("month").pips.agg(["size", "sum", lambda v: (v <= 0).sum()]); g.columns = ["n", "pips", "losses"]; print(g.round(0).T.to_string())
print("months negative", int((g.pips < 0).sum()), "of", len(g))
for y in (1, 2):
    x = t[t.year == y]
    for k, v in (("long", x[x.s > 0]), ("short", x[x.s < 0]), ("H4", x[x.htf == "H4"]), ("H1", x[x.htf == "H1"])): print(f"Y{y} {k:5s} {line(v)}")
    v = x.pips.dropna().sort_values()
    print(f"Y{y} without best5 {v[:-5].sum():+.0f}  without best10 {v[:-10].sum():+.0f}")
    key = x.groupby(["s", "wstart"])
    first = key.head(1)
    print(f"Y{y} distinct waves (same side+wave start) {key.ngroups} of {len(x)} trades; first per wave: {line(first)}; max trades in one wave {key.size().max()}")
    mc = [sum((x.time <= r.time) & (x.exit_time > r.time)) for r in x.itertuples()]
    print(f"Y{y} max concurrent open {max(mc)}, entries made while another open {sum(q>1 for q in mc)}; hold hours median {((x.exit_time-x.time).dt.total_seconds()/3600).median():.1f} max {((x.exit_time-x.time).dt.total_seconds()/3600).max():.0f}")
    free = pd.Timestamp("2000-01-01"); keep = []
    for r in x.sort_values("time").itertuples():
        if r.time >= free: keep.append(r.Index); free = r.exit_time
    print(f"Y{y} one position at a time: {line(x.loc[keep])}")
print("\n== tail")
for read in ("s786", "sstart"):
    t = base[read]
    for y in (1, 2):
        x = t[t.year == y]; y_ = x.pips.dropna()
        two = y_.nsmallest(2).sum()
        sd = (x.close - x.stop) * x.s / PIP
        w = x[x.pips > 0]
        wsd = (w.close - w.stop) * w.s / PIP
        print(f"{read} Y{y}: losses {[round(v) for v in y_[y_<=0]]} sum {y_[y_<=0].sum():+.0f}; two worst doubled total {y_.sum()+two:+.0f}; winners' MAE pips median {w.mae.median():.0f} q90 {w.mae.quantile(.9):.0f} max {w.mae.max():.0f}; MAE/stopdist max {(w.mae/wsd).max():.2f}; stop dist max {sd.max():.0f}")
t = base["s786"]
print(t[t.pips <= 0][["time", "s", "htf", "pips", "res", "exit_time"]].to_string(index=False))
