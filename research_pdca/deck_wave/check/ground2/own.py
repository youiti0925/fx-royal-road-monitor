"""受け取った線の作りを、study と src の code を使わずに自分で書いた物。足・向き・ほかの項目は ../ground/mine.py(点検役の物)。
判断の足より後は見ない。勝ち負けは計算しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "ground"))
import mine as M
from mine import np, pd, R, B
PER = (60, 120, 250); CH = ("M1", "M5", "M15", "H1", "H4", "D", "W")


def window_atr(o, h, l, c):
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]; x = sum(tr[:14]) / 14
    for v in tr[14:]: x = (x * 13 + v) / 14
    return x


def turns(v, w, a):
    """v の谷。w は反対側の値(高値)。左右2・5・10本。同じ値は可、全部同じは不可。(位置, 小さい山谷か)"""
    out = {}
    for k in (2, 5, 10):
        for i in range(k, len(v) - k):
            z = v[i - k:i + k + 1]
            if v[i] <= z.min() and z.max() > v[i] and w[i - k:i + k + 1].max() - v[i] >= .5 * a: out[i] = k == 2
    return sorted(out.items())


def lines(b, n, p, kind, need=1.5, micro=.7, mult=.6, strict=False, aware=True):
    """kind=1 安値の線、-1 高値の線。strict=True は、線を少しでも抜けた山谷を数えない(M042 の説明文どおり)。急な順に全部。"""
    f = max(0, n - p); o, h, l, c = (x[f:n] for x in (b.o, b.h, b.l, b.c))
    if len(c) < 14: return [], f
    a = window_atr(o, h, l, c); v, w = (l, h) if kind > 0 else (-h, -l); tol = max(.005, a * mult); q = turns(v, w, a)
    if a <= 0 or len(q) < 3: return [], f
    x0 = min(q, key=lambda z: v[z[0]])[0]; out = []
    for i, _ in q:
        if abs(i - x0) < 20: continue
        s, t = min(i, x0), max(i, x0); g = (v[t] - v[s]) / (t - s); sc = 0.; k = 0
        for u, m in q:
            d = v[u] - (v[s] + g * (u - s))
            if s < u < t and abs(d) <= tol + 1e-12 and not (strict and d < 0): sc += micro if m else 1.; k += 1
        if sc >= need - 1e-12: out.append((abs(g), k, s, t, g, v[s], x0))
    out.sort(key=lambda z: (z[0], z[1]), reverse=True); return out, f


def line_info(b, n, p, kind, en, **kw):
    """en は元の値段。上から3本。"""
    z, f = lines(b, n, p, kind, **kw); c = kind * b.c[f:n]; x = np.arange(n - f); r = []
    for _, k, s, t, g, y0, x0 in z[:3]:
        y = y0 + g * (x - s); th = (c < y) & (x > s); beyond = kind * en < y[-1]
        r.append(dict(beyond=beyond, through=bool(th.any()), before2=bool(th[:t].any()), g=g, a=s, b=t, now=y[-1], extreme_last=t == x0,
                      edge=(b.l[f:n].min() if kind > 0 else -b.h[f:n].max()) in (y0, y0 + g * (t - s)) or np.isclose((b.l[f:n].min() if kind > 0 else -b.h[f:n].max()), y[t], atol=1e-9, rtol=0) or np.isclose((b.l[f:n].min() if kind > 0 else -b.h[f:n].max()), y0, atol=1e-9, rtol=0)))
    return r, z


def extra(W, x, r):
    s = 1 if x.side == "long" else -1; ht, lt = x.ladder.split(">"); T = W.F[lt].end[int(x.i)]; N = {k: int(np.searchsorted(W.F[k].end, T, side="right")) for k in CH}; o = {}
    d = {k: int(W.ST[k][N[k] - 1]) * s if N[k] else 0 for k in CH}
    for nm, base in (("hi_up_entry", lt), ("hi_up_pair", ht)): u = CH[CH.index(base) + 1]; o[nm] = 0 if u == ht else d[u]
    o["hi_D"] = d["D"]; o["hi_WD"] = -1 if min(d["W"], d["D"]) < 0 else int(d["W"] == d["D"] == 1)
    o["item_上位足方向"] = 0 if d["W"] == 0 and r["item_上位足方向"] == 1 else r["item_上位足方向"]
    for p in PER:
        for tag, tf in (("htf", ht), ("ltf", lt)):
            i, z = line_info(W.F[tf], N[tf], p, s, x.entry); k = f"ln{p}_{tag}"
            o.update({k + "_n": len(i), k + "_beyond": sum(q["beyond"] for q in i), k + "_broken": sum(q["beyond"] or q["through"] for q in i), k + "_before2": sum(q["before2"] for q in i), k + "_not_edge": sum(not q["edge"] for q in i),
                      k + "_sup_keep": int(any(not q["beyond"] for q in i)), k + "_sup_drop": int(any(not (q["beyond"] or q["through"]) for q in i))})
            al = ev = tp = 0; lf = lt3 = 0
            for kd in (1, -1):
                A = {(q[2], q[3]) for q in lines(W.F[tf], N[tf], p, kd, need=2., micro=1.)[0]}; E = [(q[2], q[3]) for q in lines(W.F[tf], N[tf], p, kd)[0]]; al += len(A); tp += len(E[:3]); lf += len(A - set(E)); lt3 += len((A & set(E)) - set(E[:3]))
            o.update({k + "_alone": al, k + "_final": tp, k + "_lost_filter": lf, k + "_lost_top3": lt3})
        for t in ("keep", "drop"): o[f"line_{p}_{t}"] = int(bool(r["axis_c"] or o[f"ln{p}_htf_sup_{t}"] or o[f"ln{p}_ltf_sup_{t}"]))
    return o


def items5(d, hi, wall, line):
    return pd.DataFrame({"上": d[hi], "ダウ": d["item_ダウ構造"], "サポレジ": np.where(d[wall] == 1, -1, np.where(d[line] == 1, 1, 0)), "足": d["item_ローソク足反応"], "指標": d["item_インジケーター"]})
