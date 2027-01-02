import sys, pickle
sys.dont_write_bytecode = True
from pathlib import Path
from own import *
import own
S = Path(sys.argv[1])
D, vis = pickle.load(open(S / "vis.pkl", "rb"))
W = Walk(D)
byid = {id(v): v for v in vis}
# rows_for stores id(v); ids change on unpickle but are stable within this process
d = rows_for(vis, "E2", "s786"); real = W.table(d)
def R(t): 
    sd = (t.close - t.stop) * t.s / PIP
    return (t.pips / sd).sum()
for y in (1, 2):
    x = real[real.year == y]; sd = (x.close - x.stop) * x.s / PIP; td = (x.target - x.close) * x.s / PIP
    p = (sd / (sd + td)).values
    rng = np.random.default_rng(1)
    sim = (rng.random((200000, len(p))) < p).sum(1)
    print(f"Y{y} E2: total in R (pips/stop dist) {R(x):+.2f}, mean stop {sd.mean():.0f} pips; P(random-walk wins >= {int((x.pips>0).sum())}) = {(sim >= (x.pips>0).sum()).mean():.4f}")
# null 1/2: random moment inside the same visit
rng = np.random.default_rng(3)
for y in (1, 2):
    x = real[real.year == y]
    for mode in ("levels rebuilt at that bar", "same stop/target distances"):
        pools = []
        for r in x.itertuples():
            v = byid[r.visit]; out = []
            for b in v["bars"][1:]:
                if not b["ok"] or b["time"] >= np.datetime64(YEARS[y][1]): continue
                q = entry_row(v, b)
                if not q: continue
                if mode.startswith("same"):
                    sd = abs(r.close - r.stop); td = abs(r.target - r.close)
                    q.update(stop=q["close"] - r.s * sd, target=q["close"] + r.s * td)
                o = W.one(q["time"], r.s, q["stop"], q["target"])
                if np.isfinite(o["pips"]): out.append(o["pips"])
            pools.append(np.array(out))
        dr = np.array([[p[rng.integers(len(p))] for p in pools] for _ in range(5000)])
        tot, win = dr.sum(1), (dr > 0).mean(1)
        T, Wn = x.pips.sum(), (x.pips > 0).mean()
        print(f"Y{y} null same visit, {mode}: median pool {np.median([len(p) for p in pools]):.0f} bars; random total mean {tot.mean():+.0f} p95 {np.quantile(tot,.95):+.0f} p={(tot>=T).mean():.3f}; win {100*win.mean():.1f}% p95 {100*np.quantile(win,.95):.1f}% p={(win>=Wn-1e-12).mean():.3f}; real {T:+.0f}/{100*Wn:.1f}%")
# null 3: fixed causal timing rules
print("\n== timing variants, same stop/target rule, all visits (own dedup)")
tabs = {}
for k in ("E2", "E1", "k1", "k2", "k4", "k8", "down"):
    t = W.table(rows_for(vis, k)); tabs[k] = t
    out = []
    for y in (1, 2):
        x = t[t.year == y]; sd = (x.close - x.stop) * x.s / PIP; td = (x.target - x.close) * x.s / PIP
        out.append(f"Y{y} {line(x)} perTrade {x.pips.mean():+5.1f} R {R(x):+5.2f} implied {100*(sd/(sd+td)).mean():.0f}% medTgt {td.median():.0f}")
    print(f"{k:5s}", " | ".join(out))
print("\n== paired on the visits E2 traded (E1 or k bars on the same visit)")
for k in ("E1", "k1", "k4", "down"):
    for y in (1, 2):
        rows = []
        for r in real[real.year == y].itertuples():
            v = byid[r.visit]; b = pick(v, k)
            q = entry_row(v, b) if b else None
            if q: o = W.one(q["time"], r.s, q["stop"], q["target"]); rows.append((o["pips"], r.pips, q["time"] == r.time))
        a = np.array(rows, float)
        print(f"{k:4s} Y{y} n {len(a)} same bar {int(a[:,2].sum())}: variant {np.nansum(a[:,0]):+.0f} ({100*np.nanmean(a[:,0]>0):.1f}%)  E2 {np.nansum(a[:,1]):+.0f} ({100*np.nanmean(a[:,1]>0):.1f}%)")
# rule-text sensitivity
print("\n== rule sensitivity (E2, next open)")
def variant(d0, stopm=1.5, tf=0.2, buf=0.5):
    d = d0.copy()
    atr = D.B["M15"]["a"][d.u.values]
    lvl = d.wtop - 0.786 * (d.wtop - d.wstart) - d.s * buf * atr
    d["stop"] = d.close - stopm * (d.close - lvl); d["target"] = d.close + tf * (d.wtop - d.close)
    return W.table(d)
def show(nm, t): print(f"{nm:34s}", " | ".join(f"Y{y} {line(t[t.year==y])}" for y in (1, 2)))
show("claim as coded", variant(d))
show("no 0.5ATR buffer (literal text)", variant(d, buf=0.0))
for m in (1.0, 1.25, 2.0): show(f"stop x{m}", variant(d, stopm=m))
for f in (0.1, 0.33, 0.5, 1.0): show(f"target {f}", variant(d, tf=f))
# without requiring the wave frame (H1) direction in the ok filter
src = Path(own.__file__).read_text().replace('for tf in {htf, "H4", "D"}:', 'for tf in {"H4", "D"}:')
ns = {"__file__": own.__file__, "__name__": "own2"}; exec(compile(src, "own2", "exec"), ns)
v2 = ns["all_visits"](D)
show("ok = D and H4 only (literal text)", W.table(rows_for(v2, "E2")))
