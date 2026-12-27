"""python -B check.py : 20 random new-period trades rebuilt with later data removed (as zs_check.py, without the band flag, not used here)."""
import copy
from collections import Counter
from common import *
from part3 import group

X = Env("new")
pool = []
for name, rule, e, row in LISTS:
    if row != "RC+N": continue
    pool += X.take(rule, e, signals(X, e), Counter())
lines, bad = [], 0
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    u = pool[q]; s = u["sig"]; e = u["entry_type"]; r = u["rule"]; T = pd.Timestamp(X.m["end"][s["i"]])
    mc = {k: v[:s["i"] + 1] for k, v in X.m.items()}
    got = {zs.KEY(x): x for x in zs.detect(mc, zs.KIND[e])}
    shape = zs.KEY(s) in got and np.isclose(got[zs.KEY(s)]["stop"], s["stop"]) and np.isclose(got[zs.KEY(s)]["neck"], s["neck"])
    mm_ = X.minutes[X.minutes.t < T].reset_index(drop=True)
    Cb = bars_for("new", mm_)(("H4", "H1")); V = zs.compute(Cb)
    g, pct, info = group(Cb["H4"], V[r], mc, s, s["side"])
    wave = g.startswith("with") and zs.band_of(pct) == u["band"] and np.isclose(pct, u["pct"]) and info == u["wave"]
    W2_ = copy.copy(X.W); hi = X.E[u["year"] - 1][1]; j = u["j"]
    for nm in ("t", "ao", "bo", "bh", "al", "bl", "ah", "bc", "ac"): setattr(W2_, nm, getattr(X.W, nm)[:j + 1])
    keep = int(np.searchsorted(X.m["end"], X.t[j], side="right"))
    mm = {k_: v[:keep] for k_, v in X.m.items()}
    W2_.B = dict(X.W.B, M15=mm)
    v = zs.trade(W2_, s, e, "RC+N", zs.events(mm, 2.0), X.hist, min(hi, j + 1))
    ex = v["j"] == j and np.isclose(v["pips"], u["pips"]) and v["how"] == u["how"]
    bad += not (shape and wave and ex)
    lines.append(f"{r} {e} {T} {u['band']} shape {shape} wave {wave} exit {ex}")
lines.append(f"mismatches: {bad} of 20")
print("\n".join(lines))
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
