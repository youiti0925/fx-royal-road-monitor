"""Direction by the rule the owner confirmed (M166): swings 5 bars each side; a trend lasts until a BODY CLOSE breaks the last pullback
low / rally high before the extreme. Same logic as zone_year2/check/own.py direction(), also returning the flow origin and the base."""
import numpy as np

K = 5


def pivots(x, i_end=None):
    h, l = x.h.values, x.l.values; n = len(x)
    T = {j for j in range(K, n - K) if h[j] > h[j-K:j].max() and h[j] >= h[j+1:j+K+1].max()}
    L = {j for j in range(K, n - K) if l[j] < l[j-K:j].min() and l[j] <= l[j+1:j+K+1].min()}
    return T, L


def direction(x):
    """per bar: state (+1/-1/0), origin (bar where the current flow started), base (pullback bar that must hold), flip (bar of the last flip)."""
    h, l, c = x.h.values, x.l.values, x.c.values; n = len(x)
    T, L = pivots(x); z = []; st, e, org, flip = 0, -1, -1, -1
    out = np.zeros((4, n), dtype=int)
    for i in range(n):
        j = i - K
        for kind, S, p in ((1, T, h), (-1, L, -l)):
            if j in S:
                if z and z[-1][0] == kind:
                    if p[j] > p[z[-1][1]]: z[-1] = (kind, j)
                else: z.append((kind, j))
        base = -1
        if st == 0:
            H = [q for k, q in z if k == 1]; Lo = [q for k, q in z if k == -1]
            if H and c[i] > h[H[-1]]: st, e, org, flip = 1, i, int(np.argmin(l[:i+1])), i
            elif Lo and c[i] < l[Lo[-1]]: st, e, org, flip = -1, i, int(np.argmax(h[:i+1])), i
        else:
            if (h[i] > h[e]) if st == 1 else (l[i] < l[e]): e = i
            q = next((q for k, q in reversed(z) if k == -st and q < e), None)
            if q is not None and (c[i] < l[q] if st == 1 else c[i] > h[q]):
                org = e
                e += int(np.argmin(l[e:i+1]) if st == 1 else np.argmax(h[e:i+1])); st = -st; flip = i
        if st:
            q = next((q for k, q in reversed(z) if k == -st and q < e), None)
            base = -1 if q is None else q
        out[:, i] = st, org, base, flip
    return dict(state=out[0], origin=out[1], base=out[2], flip=out[3])


def describe(x):
    """same shape as sheet20 gen.dow() at the last bar, so the drawing helpers can use it."""
    d = direction(x); T, L = pivots(x); n = len(x)
    P = sorted([("H", j, float(x.h.iloc[j])) for j in T] + [("L", j, float(x.l.iloc[j])) for j in L], key=lambda p: p[1])
    out, last = [], {}
    for s, j, v in P:
        lab = "" if s not in last else (("HH" if v > last[s] else "LH") if s == "H" else ("HL" if v > last[s] else "LL"))
        last[s] = v; out.append((s, j, v, lab))
    sg = int(d["state"][-1]) if n else 0; b = int(d["base"][-1]) if n else -1
    H = [p for p in out if p[0] == "H" and p[3]]; Lo = [p for p in out if p[0] == "L" and p[3]]
    base = None if sg == 0 or b < 0 else ("L" if sg > 0 else "H", b, float((x.l if sg > 0 else x.h).iloc[b]), "")
    return dict(P=out, sign=sg, base=base, state={1: "上", -1: "下", 0: "判定できない"}[sg], broke=None,
                lastH=H[-1][3] if H else "—", lastL=Lo[-1][3] if Lo else "—", flip=int(d["flip"][-1]) if n else -1)


def text(x, r):
    if r["sign"] == 0: return "ダウ: 判定できない（山と谷が足りない）"
    f = x.t.iloc[r["flip"]]
    tail = "" if r["base"] is None else f"{'押し安値' if r['sign'] > 0 else '戻り高値'} {r['base'][2]:.3f} は実体で" + ("割れていない" if r["sign"] > 0 else "超えていない") + "。"
    return f"ダウ: {r['state']}（{tail}{f.month}/{f.day}の足の実体で向きが変わってから。最後の山={r['lastH']} 谷={r['lastL']}）"
