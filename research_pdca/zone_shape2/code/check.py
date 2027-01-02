"""python -B check.py : 20 random trades rebuilt with later data removed (../PREREG.md). EXPERIMENT."""
from z2 import *
import own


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


lab = Lab(); X = lab.X
V = variants(lab)
pool = [(name, wave, frame, mode, u) for name, (wave, frame, zone, mode, tr) in V.items() if not name.startswith("ref") for u in inzone(tr, zone)]
m1 = own.load(); assert m1.t.max() < pd.Timestamp("2024-02-01")
lines, bad = [], 0
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    name, wave, frame, mode, u = pool[q]; s = u["sig"]; F = lab.F[frame]; T = pd.Timestamp(F.b["end"][s["i"]])
    mc = {k: v[:s["i"] + 1] for k, v in F.b.items()}
    got = {(x["side"], x["t"], x["i1"], x["i2"]): x for x in detect(mc, u["kind"])}
    key = (s["side"], s["t"], s["i1"], s["i2"])
    shape = key in got and bool(np.isclose(got[key]["stop"], s["stop"]) and np.isclose(got[key]["neck"], s["neck"]))
    Cb = cut_bars(m1, T)
    tf = "H1" if wave == "H1" else "H4"
    k_ = {"R3x": 3.0, "k2.5": 2.5, "k3.5": 3.5, "H1": 3.0}[wave]
    g, pct, info = group(Cb[tf], live_x(Cb[tf], k_, []), mc, s, s["side"])
    wv = g.startswith("with") and bool(np.isclose(pct, u["pct"])) and info == u["wave"]
    # exit: nothing after the exit minute
    j = u["j"]; hi = lab.E[u["year"] - 1][1]
    keep = int(np.searchsorted(F.b["end"], lab.t[j], side="right"))
    G = copy.copy(F); G.W = copy.copy(F.W)
    for nm in ("t", "ao", "bo", "bh", "al", "bl", "ah", "bc", "ac"): setattr(G.W, nm, getattr(F.W, nm)[:j + 1])
    b2 = {k: v[:keep] for k, v in F.b.items()}
    G.W.B = dict(F.W.B, M15=b2); G.ev = events(b2, 2.0)
    v = lab.exit(G, s, u["kind"], "RC" if mode == "rc" else "RC+N", min(hi, j + 1), u.get("tdist"))
    ex = v["j"] == j and bool(np.isclose(v["pips"], u["pips"])) and v["how"] == u["how"]
    if mode in ("wave_end", "measured"):
        low = min(s["p1"], s["p2"]) if s["side"] > 0 else max(s["p1"], s["p2"])
        tg = info["E"] if mode == "wave_end" else s["neck"] + (s["neck"] - low)
        ex &= bool(np.isclose(s["side"] * (tg - u["entry"]), u["tdist"]))
    ok = shape and wv and ex
    bad += not ok
    lines.append(f"{name} | {T} shape {shape} wave {wv} exit {ex}")
lines.append(f"mismatches: {bad} of 20")
print("\n".join(lines))
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")

base = {u["i"] for u in inzone(*[V["base (R3x, 50-61.8, M5, RC+N)"][k] for k in (4, 2)])}
for name, (wave, frame, zone, mode, tr) in V.items():
    z = inzone(tr, zone)
    print("overlap with base entries:", name, sum(u["i"] in base for u in z), "of", len(z))
