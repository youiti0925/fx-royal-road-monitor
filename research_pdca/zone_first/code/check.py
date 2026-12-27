"""python -B check.py : 20 random F / Fwide trades rebuilt with later data removed (../PREREG.md). EXPERIMENT."""
import copy
from zf import *
from zs import band_of, events, compute
import own

X = Env()
pool = []
for rule in RULES:
    for e, det in ENT:
        C = candidates(X, rule, sorted(detect(X.m, det), key=lambda s: s["end"]))
        for name in ("F", "Fwide"):
            pool += [dict(u, det=det, list=name) for u in build(X, C, e, name, rule)]
m1 = own.load(); assert m1.t.max() < pd.Timestamp("2024-02-01")


def cut_bars(mm, T):
    """as zone_shape/code/zs_check.py"""
    mm = mm[(mm.t >= pd.Timestamp("2022-02-11")) & (mm.t < T)].reset_index(drop=True)
    out = {}
    for tf in ("H4", "H1"):
        b = own.bars(mm, tf)
        keep = np.asarray(pd.DatetimeIndex(b["end"]) <= T)
        if tf == "H4":
            ny = pd.DatetimeIndex(b["start"]).tz_localize("UTC").tz_convert("America/New_York")
            keep &= ~np.asarray((ny.dayofweek == 4) & (ny.hour >= 17))
        out[tf] = {k: v[keep] for k, v in b.items()}
    return out


lines, bad = [], 0
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    u = pool[q]; s = u["sig"]; e = u["entry_type"]; r = u["rule"]; T = pd.Timestamp(X.m["end"][s["i"]])
    mc = {k: v[:s["i"] + 1] for k, v in X.m.items()}
    got = {KEY(x): x for x in detect(mc, u["det"])}
    shape = KEY(s) in got and np.isclose(got[KEY(s)]["stop"], s["stop"]) and np.isclose(got[KEY(s)]["neck"], s["neck"])
    Cb = cut_bars(m1, T)
    g, pct, info = group(Cb["H4"], compute(Cb)[r], mc, s, s["side"])
    wave = g.startswith("with") and np.isclose(pct, u["pct"]) and info == u["wave"]
    fl = False
    if wave:
        ee, ii, iii, _ = flags(mc, s, info, pct)
        fl = ee == u["e"] and ii and iii
    W2 = copy.copy(X.W); hi = X.E[u["year"] - 1][1]; j = u["j"]
    for nm in ("t", "ao", "bo", "bh", "al", "bl", "ah", "bc", "ac"): setattr(W2, nm, getattr(X.W, nm)[:j + 1])
    keep = int(np.searchsorted(X.m["end"], X.t[j], side="right"))
    mm = {k_: v[:keep] for k_, v in X.m.items()}
    W2.B = dict(X.W.B, M15=mm)
    v = trade(W2, s, e, "RC+N", events(mm, 2.0), X.hist, min(hi, j + 1))
    ex = v["j"] == j and np.isclose(v["pips"], u["pips"]) and v["how"] == u["how"]
    bad += not (shape and wave and fl and ex)
    lines.append(f"{r} {e} {u['list']} {T} shape {shape} wave {wave} flags {fl} exit {ex}")
lines.append(f"mismatches: {bad} of 20 (pool {len(pool)})")
print("\n".join(lines))
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
