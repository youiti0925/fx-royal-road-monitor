"""斜めの線の戻り(first)、三角の斜めの側、両側の場面を自分で作り直す。study と src の code は import しない。
足・向き・線の作りは ../ground2/own.py(点検役の物)。判断の足より後は見ない。勝ち負けは計算しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "ground2"))


from own import *
START = R.START; CAL = R.news_times()
BIG = (("H4", "M15"), ("H1", "M15")); SMALL = (("H1", "M5"), ("M15", "M5"), ("M15", "M1"))
utc = lambda t: str(pd.Timestamp(t))


class Side:
    """足の組と向き1つ。H・L は買いの向き。"""
    def __init__(self, W, ht, lt, s):
        self.W, self.s, self.ht, self.lt = W, s, ht, lt; self.H, self.L = R.flip(W.F[ht], s), R.flip(W.F[lt], s); self.name = f"{ht}>{lt}"
        self.J = np.searchsorted(W.F[ht].end, W.F[lt].end, side="right") - 1; self.st = W.ST[ht] * s; self.hp = M.peaks(self.H.h, 5); self.ph, self.pl = M.peaks(self.L.h, 3), M.peaks(-self.L.l, 3)
        self.m = W.m; self.mt = W.m.t.values.astype("datetime64[ns]"); self.mv = W.m.l.values if s > 0 else -W.m.h.values

    def pull_start(self, t):
        """上の足で最後に確定した山から後の一番高い所。閉じていない上の足の分は入る足の高値。"""
        j = int(self.J[t]); q = int(np.searchsorted(self.hp, j - 5, side="right"))
        if j < 0 or not q: return -1
        f = int(self.hp[q - 1]); k = f + int(np.argmax(self.H.h[f:j + 1])); x, y = np.searchsorted(self.L.t, [self.H.t[k], self.H.end[k]])
        if y <= x: return -1
        b = x + int(np.argmax(self.L.h[x:y])); z = int(np.searchsorted(self.L.t, self.H.end[j]))
        if z <= t: g = z + int(np.argmax(self.L.h[z:t + 1])); b = g if self.L.h[g] > self.L.h[b] else b
        return b

    def minute(self, i):
        x, y = np.searchsorted(self.mt, [self.L.t[i], self.L.end[i]]); return utc(self.mt[x + int(np.argmin(self.mv[x:y]))])

    def finish(self, e, stop_ref, top, more):
        """入りの値段・損切り・利確と、入らない決まり。"""
        L, s, W = self.L, self.s, self.W; en, sp = L.c[e], stop_ref - .5 * L.a[e]
        if not en > sp: return None
        T = L.end[e]; low = top + 1 + int(np.argmin(L.l[top + 1:e + 1])); k = np.searchsorted(CAL, T - np.timedelta64(60, "m")); news = k < len(CAL) and CAL[k] <= T + np.timedelta64(60, "m")
        ok = not L.h[top + 1:e + 1].max() > L.h[top] and not news and not R.spike(W.F[self.lt], e, 4, s) and not R.spike(W.F[self.ht], int(self.J[e]), 6, s) and not (s > 0 and 158 <= en <= 162)
        return dict(ladder=self.name, side="long" if s > 0 else "short", time=utc(T), entry=s * en, stop=s * sp, target=s * L.h[top], rr=(L.h[top] - en) / (en - sp), ok=ok, opp=self.minute(low), top_time=utc(L.t[top]), i=e, **more)


def fast_pivots(b):
    """own2.turns と同じ山(買いの向きの高値)。系列で先に作る。"""
    r = []
    for k in (2, 5, 10):
        n = len(b.h); w = np.lib.stride_tricks.sliding_window_view(b.h, 2 * k + 1); lo = np.lib.stride_tricks.sliding_window_view(b.l, 2 * k + 1).min(1); c = b.h[k:n - k]; m = np.zeros(n, bool); a = np.zeros(n); m[k:n - k] = (w.max(1) <= c) & (w.min(1) < c); a[k:n - k] = c - lo; r.append((k, m, a))
    return r


def slant(S, fun, margin=0.):
    """線は入る足・60本。前に終値が越えていない線を急な順に3本。抜け(終値 ATR×0.3 と次の足)→離れる→触れる→反転の足。"""
    A = S.L; n = len(A.c); h, l, c, o, a = A.h, A.l, A.c, A.o, A.a; PV = fast_pivots(A); rows = []; tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]
    go = np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False]; cand = np.nonzero(go & (S.st[S.J] == 1) & np.isfinite(a) & (A.t >= START))[0]; cand = cand[cand < n - 1]
    for b in cand.tolist():
        f = max(0, b - 60)
        if b - f < 14: continue
        x = (h[f] - l[f] + tr[f + 1:f + 14].sum()) / 14
        for v in tr[f + 14:b].tolist(): x = (13 * x + v) / 14
        d = {}
        for k, m, am in PV: d.update({i: k == 2 for i in (np.nonzero(m[f + k:b - k] & (am[f + k:b - k] >= .5 * x))[0] + f + k).tolist()})
        if len(d) < 2: continue
        p = np.array(sorted(d)); micro = np.array([d[i] for i in p]); q = int(p[int(np.argmax(h[p]))]); far = p[p >= q + 20]
        if not len(far): continue
        g = (h[far] - h[q]) / (far - q); w, w1 = h[q] + g * (b - q), h[q] + g * (b - 1 - q)
        if not (c[b] > w.min() + .3 * a[b] and c[b - 1] <= w1.max() + .3 * a[b - 1]) or len(p) < 3: continue
        tol = max(.005, .6 * x); L3 = []
        for t, gg in zip(far.tolist(), g.tolist()):
            if not gg < 0: continue
            z = (p > q) & (p < t); gap = h[p] - (h[q] + gg * (p - q)); near = z & (np.abs(gap) <= tol + 1e-12)
            if np.where(micro[near], .7, 1.).sum() < 1.5 - 1e-12: continue
            i = np.arange(q + 1, b)
            if (c[i] > h[q] + gg * (i - q) + margin * a[i]).any(): continue
            L3.append((-gg, int(near.sum()), t, gg, p[near]))
        L3.sort(key=lambda z: (z[0], z[1]), reverse=True)
        for _, _, t, gg, tp in L3[:3]:
            line = lambda i: h[q] + gg * (i - q); fun[0].add((S.s, q, t))
            if not (c[b] > line(b) + .3 * a[b] and c[b - 1] <= line(b - 1) + .3 * a[b - 1]): continue
            if any(c[u] > line(u) + .3 * a[u] and c[u - 1] <= line(u - 1) + .3 * a[u - 1] and go[u] for u in range(t + 1, b)): continue
            key = (S.s, q, t, b); fun[1].add(key); left = max(h[b] - line(b), h[b + 1] - line(b + 1)) >= a[b]; peak = b + int(np.argmax(h[b:b + 2])); inside = done = False; no = 0; lt = pk = 0
            for u in range(b + 2, min(b + 50, n)):
                y = line(u)
                if c[u] < y - .3 * a[b]: break
                near = l[u] <= y + .3 * a[u]
                if not inside:
                    if h[u] > h[peak]: peak = u
                    if left and near: inside, done, lt, pk, no = True, False, u, peak, no + 1; fun[2].add(key)
                    elif h[u] - y >= a[b]: left = True
                if not inside: continue
                if near: lt = u
                if h[u] > h[pk]: inside, left, peak = False, True, u; continue
                if not done and no <= 2 and u - lt <= 3 and c[u] > y and u > pk and S.st[S.J[u]] == 1 and R.candle(A, u):
                    fun[3].add(key); top = S.pull_start(u)
                    if 0 <= top < u:
                        lo = pk + 1 + int(np.argmin(l[pk + 1:u + 1])); r = S.finish(u, l[lo], top, dict(a_i=q, b_i=t, brk_i=b, touch_i=lt, y0=S.s * h[q], slope=S.s * gg, opp_ret=S.minute(lo), break_time=utc(A.end[b]), line_a=utc(A.t[q]), line_b=utc(A.t[t]), piv=[int(v) for v in tp], etype=f"touch{no}"))
                        if r: rows.append(r); done = True
                if h[u] - y >= a[b] and u != lt: inside, left = False, True
    d = pd.DataFrame(rows)
    return d


def dedup(d, keys): return d.sort_values(keys, kind="stable").drop_duplicates(["side", "time"]).reset_index(drop=True) if len(d) else d


def quad(ph, pl, t):
    i, j = np.searchsorted(ph, t - 4, side="right"), np.searchsorted(pl, t - 4, side="right")
    if i < 2 or j < 2: return None
    x1, x2, y1, y2 = int(ph[i - 2]), int(ph[i - 1]), int(pl[j - 2]), int(pl[j - 1]); return (x1, x2, y1, y2) if x1 < y1 < x2 < y2 or y1 < x1 < y2 < x2 else None


def shape(L, q, a):
    x1, x2, y1, y2 = q; g, k = (L.h[x2] - L.h[x1]) / (x2 - x1), (L.l[y2] - L.l[y1]) / (y2 - y1); U, D = (lambda i: L.h[x1] + g * (i - x1)), (lambda i: L.l[y1] + k * (i - y1)); s0, xe = min(x1, y1), max(x2, y2); w0, w1 = U(s0) - D(s0), U(xe) - D(xe); u, d = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1]; t = .5 * a
    if not (w0 > 0 and 0 < w1 <= .7 * w0): return None
    k2 = "SYM" if u < -t and d > t else "WEDGE" if (u < -t and d < -t) or (u > t and d > t) else "FLAT_TOP" if abs(u) <= t and d > t else "FLAT_BOTTOM" if abs(d) <= t and u < -t else ""
    return k2, U, D, s0, xe


def triangles(S):
    L = S.L; n = len(L.c); h, l, c, o, a = L.h, L.l, L.c, L.o, L.a; rows = []; seen = set(); go = np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False]
    for b in np.nonzero(go & (L.t >= START) & (S.st[S.J] == 1))[0].tolist():
        q = quad(S.ph, S.pl, b)
        if not q or q in seen: continue
        z = shape(L, q, a[b])
        if not z or z[0] in ("", "FLAT_TOP"): continue
        k, U, D, s0, xe = z
        if not (c[b] > U(b) + .3 * a[b] and c[b - 1] <= U(b - 1) + .3 * a[b - 1] and U(b) > D(b)): continue
        seen.add(q); i = np.arange(s0, b)
        if (c[i] > U(i) + .3 * a[i]).any() or (c[i] < D(i) - .3 * a[i]).any() or b - xe > xe - s0: continue
        floor = min(D(b), l[q[3]:b + 1].min()); top = S.pull_start(b); i = np.arange(q[0], b); more = dict(kind="FLAT" if k == "FLAT_BOTTOM" else k, brk_i=b, plain=int(not (c[i] > U(i)).any()), q=q)
        def make(e, et):
            if (l[q[3] + 1:e + 1] <= floor - .5 * a[e]).any() or top < 0 or e <= top: return
            r = S.finish(e, floor, top, dict(more, etype=et)); rows.append(r) if r else None
        make(b + 1, "break"); left = False
        for u in range(b + 1, min(b + xe - s0 + 1, n)):
            y = U(u)
            if l[u] <= floor - .5 * a[b + 1] or c[u] < y - .3 * a[u] or S.st[S.J[u]] != 1 or (top >= 0 and h[u] > h[top]): break
            if left and u > b + 1 and l[u] <= y + .3 * a[u] and c[u] > y and c[u] > o[u] and c[u] > c[u - 1]: make(u, "return"); break
            if l[u] > y + .3 * a[u]: left = True
    return pd.DataFrame(rows)


def scenes(W, tf):
    """両側の場面: 4点がそろい、値段が2本の線の中にある最初の足。足の組の上の足は関係ない。"""
    L = W.F[tf]; ph, pl = M.peaks(L.h, 3), M.peaks(-L.l, 3); seen = set(); out = []; c, a = L.c, L.a
    for b in range(max(1, int(np.searchsorted(L.t, START))), len(c)):
        q = quad(ph, pl, b)
        if not q or q in seen: continue
        z = shape(L, q, a[b])
        if not z or not z[0]: continue
        k, U, D, s0, xe = z
        if not (D(b) <= c[b] <= U(b) and U(b) > D(b)): continue
        seen.add(q); i = np.arange(s0, b + 1)
        if b - xe > xe - s0 or (c[i] > U(i) + .3 * a[i]).any() or (c[i] < D(i) - .3 * a[i]).any(): continue
        u, v = np.arange(q[0], b + 1), np.arange(q[2], b + 1); out.append(dict(b=b, kind=k, s0=s0, upper=U(b), lower=D(b), high=L.h[s0:b + 1].max(), low=L.l[s0:b + 1].min(), first_plain=int(not (c[u] > U(u)).any() and not (c[v] < D(v)).any()), time=utc(L.end[b]), a=a[b]))
    return pd.DataFrame(out)
