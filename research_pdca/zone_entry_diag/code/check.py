"""python -B check.py : 20 random trades rebuilt with later data removed (../PREREG.md). EXPERIMENT."""
import copy
from zd import *
from zs import events, hist_of, trade, group, compute, band_of
import own

lab = Lab(); X = lab.X
sys.path.insert(0, str(ROOT / "research_pdca/zone_shape/code"))


def cut_bars(mm, T):
    """zone_shape zs_check.cut_bars (copied; importing it would run it)"""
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


pool = lab.lists["E2a"] + lab.lists["E2"]
m1 = own.load(); assert m1.t.max() < pd.Timestamp("2024-02-01")
lines, bad = [], 0
cut = lambda n: {k: v[:n] for k, v in X.m.items()}
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    u = pool[q]; s = u["sig"]; e = u["kind"]; t = s["i"]; T = pd.Timestamp(X.m["end"][t])
    mc = cut(t + 1)
    got = {KEY(x): x for x in detect(mc, "LS" if e == "E2" else "E2a")}
    shape = KEY(s) in got and np.isclose(got[KEY(s)]["neck"], s["neck"]) and np.isclose(got[KEY(s)]["stop"], s["stop"])
    Cb = cut_bars(m1, T)
    g, pct, info = group(Cb["H4"], compute(Cb)["R3x"], mc, s, s["side"])
    wave = g.startswith("with") and np.isclose(pct, u["pct"]) and info == u["wave"]
    v = dict(u, wave=info)
    f = part1_flags(mc, Cb["H4"], v); f.update(entry_splits(mc, v))
    flags = all(f[k] == u[k] for k in ("d1", "d2a", "d2b", "S1", "S4", "S5", "S6"))
    later = next_bar(cut(br_of(u) + 2), u) == u["S2"] and retest(cut(t + 13), u) == u["S7"]
    W2 = copy.copy(X.W); j = u["j"]; hi = X.E[u["year"] - 1][1]
    for nm in ("t", "ao", "bo", "bh", "al", "bl", "ah", "bc", "ac"): setattr(W2, nm, getattr(X.W, nm)[:j + 1])
    mm = cut(int(np.searchsorted(X.m["end"], X.t[j], side="right")))
    W2.B = dict(X.W.B, M15=mm)
    w = trade(W2, s, e, "RC+N", events(mm, 2.0), hist_of(mm), min(hi, j + 1))
    ex = w["j"] == j and np.isclose(w["pips"], u["pips"]) and w["how"] == u["how"]
    ok = shape and wave and flags and later and ex
    bad += not ok
    lines.append(f"{e} {T} {u['band']} shape {shape} wave {wave} flags {flags} later-labels {later} exit {ex}")
lines.append(f"mismatches: {bad} of 20")
print("\n".join(lines))
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
