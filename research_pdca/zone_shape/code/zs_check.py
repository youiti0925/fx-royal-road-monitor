"""python -B zs_check.py : 20 random trades rebuilt with later data removed (../PREREG.md). EXPERIMENT."""
import copy
from collections import Counter
from zs import *
import own


def cut_bars(mm, T):
    """copied from wave_pick/code/check.py"""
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


X = Env()
pool = []
sigs = {e: sorted(detect(X.m, KIND[e]), key=lambda s: s["end"]) for e in ENTRIES}
for r in RULES:
    for e in ENTRIES: pool += X.take(r, e, sigs[e], Counter())
m1 = own.load(); assert m1.t.max() < pd.Timestamp("2024-02-01")
lines, bad = [], 0
import small as SM
from e3 import signals as old_signals
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    u = pool[q]; s = u["sig"]; e = u["entry_type"]; r = u["rule"]; T = pd.Timestamp(X.m["end"][s["i"]])
    mc = {k: v[:s["i"] + 1] for k, v in X.m.items()}
    got = {KEY(x): x for x in detect(mc, KIND[e])}
    shape = KEY(s) in got and np.isclose(got[KEY(s)]["stop"], s["stop"]) and np.isclose(got[KEY(s)]["neck"], s["neck"])
    Cb = cut_bars(m1, T); V = compute(Cb)
    g, pct, info = group(Cb["H4"], V[r], mc, s, s["side"])
    wave = g.startswith("with") and band_of(pct) == u["band"] and np.isclose(pct, u["pct"]) and info == u["wave"]
    line = X.W.B["H4"]; k = int(np.searchsorted(line["end"], T.to_datetime64(), side="right"))
    lc = {kk: v[:k] for kk, v in line.items()}
    old = old_signals(lc, mc, X.W.S4, KIND[e])
    band = (KEY(s) in {KEY(x) for x in old}) == u["withband"]
    W2_ = copy.copy(X.W); hi = X.E[u["year"] - 1][1]; j = u["j"]
    for nm in ("t", "ao", "bo", "bh", "al", "bl", "ah", "bc", "ac"): setattr(W2_, nm, getattr(X.W, nm)[:j + 1])
    keep = int(np.searchsorted(X.m["end"], X.t[j], side="right"))
    mm = {k_: v[:keep] for k_, v in X.m.items()}
    W2_.B = dict(X.W.B, M15=mm)
    v = trade(W2_, s, e, "RC+N", events(mm, 2.0), X.hist, min(hi, j + 1))
    ex = v["j"] == j and np.isclose(v["pips"], u["pips"]) and v["how"] == u["how"]
    ok = shape and wave and band and ex
    bad += not ok
    lines.append(f"{r} {e} {T} {u['band']} shape {shape} wave {wave} band-flag {band} exit {ex}")
lines.append(f"mismatches: {bad} of 20")
print("\n".join(lines))
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
