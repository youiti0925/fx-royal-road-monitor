"""python -B check.py : 20 random times (waves) and 20 random trades (labels) with later data removed."""
from part3 import *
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


B = bars(); W = compute(B); m1 = own.load()
assert m1.t.max() < pd.Timestamp("2024-02-01")
lines, bad = [], 0
rng = np.random.default_rng(123)
for j in sorted(rng.choice(np.arange(500, len(B["H1"]["c"])), 20, replace=False)):
    T = pd.Timestamp(B["H1"]["end"][j]); Cb = cut_bars(m1, T); V = compute(Cb)
    assert Cb["H1"]["end"][-1] == B["H1"]["end"][j]
    for r in RULES:
        same = seen(B, W, r, int(j)) == seen(Cb, V, r, len(Cb["H1"]["c"]) - 1)
        bad += not same; lines.append(f"{T} {r} {'same' if same else 'DIFFERENT'}")
lines.append(f"wave mismatches: {bad} of {len(lines)}")
print(lines[-1])

pool, ms = [], {}
for size in ax.SIZES:
    C, got, _ = ax.build(size)
    ms[size] = {k: v.copy() for k, v in C.m.items()}
    pool += [(size, x["entry"], x["u"]["sig"], x["u"]["side"]) for x in got]
bad = 0
for q in sorted(np.random.default_rng(123).choice(len(pool), 20, replace=False)):
    size, e, s, side = pool[q]; m = ms[size]; T = pd.Timestamp(m["end"][s["i"]])
    Cb = cut_bars(m1, T); V = compute(Cb); mc = {k: v[:s["i"] + 1] for k, v in m.items()}
    for r in RULES3:
        a = group(B["H4"], W[r], m, s, side); b = group(Cb["H4"], V[r], mc, s, side)
        same = a[0] == b[0] and np.isclose(a[1], b[1], equal_nan=True) and a[2] == b[2]
        bad += not same; lines.append(f"{size} {e} {T} {r} {a[0]} {a[1]:.1f} {'same' if same else 'DIFFERENT'}")
lines.append(f"trade label mismatches: {bad} of 40 (20 trades x 2 rules)")
print(lines[-1])
(HERE / "tables/check.txt").write_text("\n".join(lines) + "\n")
