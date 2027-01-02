"""python -B build.py : reproduce big, build small, funnels, cache. EXPERIMENT."""
from small import *


def funnel(W, tag):
    """line_shape/code/funnel.py on whatever is in the slots (counts only)."""
    b = W.B["M15"]; h4 = W.B["H4"]; S = W.S4
    h, l, c, a = (b[q] for q in "hlca"); opened = np.searchsorted(h4["end"], b["start"], side="right")
    F = {}
    def add(k, key): F.setdefault(k, set()).add(key)
    for t, P in enumerate(M["reversal"](b, K)):
        if len(P) < 3: continue
        typ, i2, p2, known = P[-1]; sg = 1 if typ == "L" else -1; i1, p1 = P[-3][1], P[-3][2]; neck = P[-2][2]
        key = (sg, i1, i2)
        add("0 M5/M15 three marks", key)
        if not abs(p1 - p2) <= 0.5 * a[i2]: continue
        add("1 double shape (two ends within 0.5 ATR)", key)
        k1 = int(opened[i1])
        if k1 < 14: continue
        A = h4["a"][k1 - 1]
        B = [x for x in S[k1] if x[3] == sg and x[1] - .25 * A <= p1 <= x[2] + .25 * A and x[1] - .25 * A <= p2 <= x[2] + .25 * A]
        if not B: continue
        add("2 at a band of right role", key)
        good = []
        for comp, lo, hi, _ in B:
            zl, zh = lo - .25 * A, hi + .25 * A; o = np.flatnonzero((c[:i1] > zh) | (c[:i1] < zl))
            if len(o) and sg * (c[o[-1]] - (zh if sg > 0 else zl)) > 0: good.append(comp)
        if not good: continue
        add("3 correct side", key)
        u = np.flatnonzero(sg * (c[i2 + 1:t + 1] - neck) > .3 * a[i2 + 1:t + 1])
        if len(u):
            add("4 broke neckline", key)
            if i2 + 1 + u[0] + 1 < known: add("x of which broke before the second end was known", key)
    r = {k: len(v) for k, v in sorted(F.items())}
    why = list(W.why["M15"].values())
    r["5 entry signal (next close, stop untouched, band alive)"] = len(W.ls["M15"])
    r["6 came back to the neckline and bounced (retest signal)"] = why.count("ok")
    for k in ("no_return", "no_bounce", "stop_first"): r["retest " + k] = why.count(k)
    return pd.Series(r, name=tag)


def bands(W):
    h = W.B["H4"]; n, wid = [], []
    for k in range(200, len(h["c"])):
        n.append(len(W.S4[k])); wid += [(hi - lo) / h["a"][k - 1] for _, lo, hi, _ in W.S4[k]]
    return dict(lines=len(W.L), bands_median=float(np.median(n)), width_atr_median=float(np.median(wid)),
                width_atr_p90=float(np.percentile(wid, 90)), width_atr_max=float(np.max(wid)), atr_pips_median=float(np.nanmedian(h["a"]) / PIP))


if __name__ == "__main__":
    big, small = big_and_small()
    f = pd.concat([funnel(big, "big (H4/D lines, M15)"), funnel(small, "small (H1/H4 lines, M5)")], axis=1)
    f.to_csv(HERE / "tables/funnel.csv"); print(f.to_string())
    d = pd.DataFrame([bands(big), bands(small)], index=["big", "small"]); d.to_csv(HERE / "tables/bands.csv"); print(d.to_string())
    with open(CACHE, "wb") as fh: pickle.dump(small, fh)
