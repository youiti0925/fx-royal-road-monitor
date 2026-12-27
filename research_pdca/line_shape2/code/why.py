"""python -B why.py : how far the other M15 shapes are from a band / an H4 swing point. Description only, no trading. EXPERIMENT."""
from ls2 import *

W = L0.LSWorld(); h4 = W.B["H4"]; b = W.B["M15"]; S = W.S4
c, a = b["c"], b["a"]
opened = np.searchsorted(h4["end"], b["start"], side="right")
for Pk in L0.M["reversal"](h4, L0.K): pass
pts = [(typ, i, p, kn) for typ, i, p, kn in Pk]
assert all(kn >= i for _, i, _, kn in pts)


def near_pt(p1, p2, A, k1, last=None):
    known = [p for _, _, p, kn in pts if kn < k1]                # confirmed on an H4 bar closed before the L1 bar opened
    if last: known = known[-last:]
    return any(abs(p1 - p) <= .25 * A and abs(p2 - p) <= .25 * A for p in known)


shapes_, seen = [], set()
for t, P in enumerate(L0.M["reversal"](b, L0.K)):
    if len(P) < 3: continue
    typ, i2, p2, known = P[-1]; sg = 1 if typ == "L" else -1
    i1, p1 = P[-3][1], P[-3][2]
    if (sg, i1, i2) in seen or not abs(p1 - p2) <= L0.TOL * a[i2]: continue
    seen.add((sg, i1, i2))
    k1 = int(opened[i1])
    if k1 < 14: shapes_.append(dict(early=True)); continue
    A = h4["a"][k1 - 1]
    dist = lambda lo, hi: max(max(lo - p, p - hi, 0.0) for p in (p1, p2)) / A
    right = [dist(lo, hi) for _, lo, hi, r in S[k1] if r == sg]
    anyr = [dist(lo, hi) for _, lo, hi, r in S[k1]]
    d = dict(early=False, side=sg, at_band=bool(right) and min(right) <= .25,
             d_right=min(right) if right else np.inf, d_any=min(anyr) if anyr else np.inf, H4_ATR_pips=A / L0.PIP)
    for name, last in (("all", None), ("last6", 6)):
        d["pt_" + name] = near_pt(p1, p2, A, k1, last)
        d["ch_" + name] = (near_pt(p1 + 2 * A, p2 + 2 * A, A, k1, last) + near_pt(p1 - 2 * A, p2 - 2 * A, A, k1, last)) / 2
    shapes_.append(d)

D = pd.DataFrame(shapes_); D.to_csv(HERE / "tables/shapes_distance.csv", index=False)
E = D[~D.early.astype(bool)].copy()
print("shapes", len(D), "too early (H4 ATR not ready)", int(D.early.sum()), "at band", int(E.at_band.astype(bool).sum()))
N = E[~E.at_band.astype(bool)]
print("not at band", len(N), "median H4 ATR pips", round(float(E.H4_ATR_pips.median()), 1), "known H4 swing points at end", len(pts))
edges = [-1, 0.25, 0.5, 1, 2, 3, 5, np.inf]
out = []
for col in ("d_right", "d_any"):
    n = pd.cut(N[col], edges).value_counts(sort=False)
    none = int(np.isinf(N[col]).sum())
    print(col, {str(k): int(v) for k, v in n.items()}, "of which no band at all", none, "median", round(float(N[col].replace(np.inf, 1e9).median()), 2))
    for k, v in n.items(): out.append(dict(measure=col, bin_H4ATR=str(k), shapes=int(v)))
for g, x in (("not at band", N), ("at band", E[E.at_band.astype(bool)])):
    for name in ("all", "last6"):
        r = dict(measure=f"{g}: at H4 swing point ({name})", shapes=int(x["pt_" + name].astype(bool).sum()), of=len(x), chance=round(float(x["ch_" + name].sum()), 1))
        print(r); out.append(r)
pd.DataFrame(out).to_csv(HERE / "tables/why_so_few.csv", index=False)
