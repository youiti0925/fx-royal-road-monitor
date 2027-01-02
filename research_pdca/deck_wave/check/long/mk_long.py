"""long(辺を離れた山どうしで引く三角)を自分で作り直す部品。study のコードは使わない。足・向き・押しの始まりは ../slant/mk.py。
判断の足より後は見ない。勝ち負けは計算しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True; sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "slant"))
from mk import *


class Lines:
    """片側の線すべて(値段は「上の線」の向き)。直近K個の山のどの2つでも。"""
    def __init__(self, val, c, a, piv, K, width=.6, gap=3):
        n = len(c); self.val, self.piv, self.K, self.n = val, piv, K, n; m = len(piv); z = -np.ones((m, K), int); self.dead, self.loose, self.t, self.tp = (z.copy() for _ in range(4)); self.g = np.zeros((m, K))
        for i in range(m):
            top = min(piv[i + K] + 3, n - 1) if i + K < m else n - 1; x1 = piv[i]; full = np.arange(x1, top + 1)
            for d in range(1, K):
                if i + d >= m: break
                x2 = piv[i + d]
                if x2 + 4 > top: continue
                g = (val[x2] - val[x1]) / (x2 - x1); y = val[x1] + g * (full - x1); over = np.nonzero(c[full[1:]] > y[1:])[0]; death = int(full[1 + over[0]]) if len(over) else top + 1
                self.g[i, d] = g; o3 = np.nonzero(c[full] > y + .3 * a[full])[0]; self.loose[i, d] = full[o3[0]] if len(o3) else top + 1
                near = np.nonzero(val[full[:x2 - x1 + 1]] >= y[:x2 - x1 + 1] - width * a[full[:x2 - x1 + 1]])[0]; near = np.unique(np.r_[0, near, x2 - x1]); self.t[i, d] = max(int((np.diff(near) >= gap).sum()) - 1, 0)
                k = near[(near > 3) & (near < x2 - x1 - 3)]; self.tp[i, d] = int(1 + (np.diff(k) > 3).sum()) if len(k) else 0
                self.dead[i, d] = death if death > x2 else -1
    def at(self, b, loose=False):
        """足 b で引ける線 (i, d)。点が全部 b-4 までに確定。"""
        e = int(np.searchsorted(self.piv, b - 4, side="right")); s = max(0, e - self.K); return [(i, j - i) for i in range(s, e) for j in range(i + 1, e) if (self.loose[i, j - i] > self.piv[j] if loose else self.dead[i, j - i] >= 0)]
    def pts(self, r): return int(self.piv[r[0]]), int(self.piv[r[0] + r[1]])


def need(T, r, span=20, touch=2, probe=False): p, q = T.pts(r); return q - p >= span and (T.tp if probe else T.t)[r] >= touch
def score(T, r, how):
    p, q = T.pts(r); return (T.t[r], T.val[p], q - p, q) if how == "study" else (abs(T.g[r]), T.val[p], q - p, q) if how == "slope" else (T.val[p], abs(T.g[r]), q - p, q)


def pair(L, U, D, u, d, b, shrink=.7, flat=False, inside=True):
    """2本で形になるか。戻り値: 形(名前, 関数2つ, 始まり, 終わりの点)か、だめだった理由。"""
    x1, x2 = U.pts(u); y1, y2 = D.pts(d)
    if not (x1 < y2 and y1 < x2): return "かさならない"
    g, k = U.g[u], -D.g[d]; up, dn = (lambda i: L.h[x1] + g * (i - x1)), (lambda i: L.l[y1] + k * (i - y1)); s0, xe = min(x1, y1), max(x2, y2); w0, w1 = up(s0) - dn(s0), up(xe) - dn(xe); a, z, t = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1], .5 * L.a[b]
    if not (w0 > 0 and 0 < w1): return "線が交わる"
    if not w1 <= shrink * w0: return "縮みが足りない"
    kind = "SYM" if a < -t and z > t else "WEDGE" if (a < -t and z < -t) or (a > t and z > t) else "FLAT" if a < -t and abs(z) <= t else ("FLAT_TOP" if abs(a) <= t and z > t else "")
    if kind == "" or (kind == "FLAT_TOP" and not flat): return "形の名前がつかない"
    if not up(b) > dn(b): return "線が交わる"
    return kind, up, dn, s0, xe


def scan(S, U, D, broken="best", partner="best", pq=True, loose=False, shrink=.7, order="study", span=20, touch=2, probe=False, flat=False, funnel=None, why=None, inside=True):
    """抜けの足ごとに。broken/partner: best=一番の線だけ / any=全部試す。pq=相手の側も M039。loose=相手の線は ATR×0.3 まで越えてよい。"""
    L = S.L; n = len(L.c); c, o, a = L.c, L.o, L.a; go = np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False]; ii, dd = np.nonzero(U.dead >= 0); ok = np.array([need(U, (i, d), span, touch, probe) for i, d in zip(ii, dd)]); ii, dd = ii[ok], dd[ok]; dead = U.dead[ii, dd]; rows, seen = [], set(); by = {}
    first = int(np.searchsorted(L.t, START))
    if funnel is not None:
        lo = np.array([U.pts((i, d))[1] + 4 for i, d in zip(ii, dd)]); hi = np.array([min(U.piv[i + U.K] + 3, n - 1) if i + U.K < len(U.piv) else n - 1 for i in ii]); funnel[0] += int(((lo < n - 1) & (hi >= first)).sum())
    for i, d, b in zip(ii.tolist(), dd.tolist(), dead.tolist()):
        if first <= b < n - 1 and go[b] and U.pts((i, d))[1] + 4 <= b and not (i + U.K < len(U.piv) and b > U.piv[i + U.K] + 3): by.setdefault(b, []).append((i, d))
    for b in sorted(by):
        cand = [r for r in by[b] if c[b] > L.h[U.pts(r)[0]] + U.g[r] * (b - U.pts(r)[0]) + .3 * a[b]]
        if broken == "best":
            live = [r for r in U.at(b) if U.dead[r] >= b and need(U, r, span, touch, probe)]; w = max(live, key=lambda r: score(U, r, order)); cand = [w] if w in cand else []
        if not cand: continue
        if funnel is not None: funnel[1] += len(cand)
        ps = [r for r in D.at(b, loose) if (D.loose if loose else D.dead)[r] > b and (not pq or need(D, r, span, touch, probe))]
        if partner == "best" and ps: ps = [max(ps, key=lambda r: score(D, r, order))]
        if not ps: continue
        if funnel is not None: funnel[2] += len(cand)
        for u in cand:
            for d in ps:
                f = pair(L, U, D, u, d, b, shrink, flat)
                if isinstance(f, str):
                    if why is not None: why[f] = why.get(f, 0) + 1
                    continue
                if funnel is not None: funnel[3] += 1
                k, up, dn, s0, xe = f; st = int(S.st[S.J[b]]); q = (*U.pts(u), *D.pts(d)); j = np.arange(s0, b)
                if st == 0 or q in seen or b - xe > xe - s0 or (c[j] > up(j) + .3 * a[j]).any() or (c[j] < dn(j) - .3 * a[j]).any(): continue
                seen.add(q)
                if funnel is not None: funnel[4] += 1
                if st == 1: rows += enter(S, b, q, up, dn, s0, xe, dict(kind=k, brk_i=b, q=q))
    return pd.DataFrame(rows)


def enter(S, b, q, U, D, s0, xe, more):
    """抜けの次の足で1回、戻りで1回(組A)。"""
    L = S.L; h, l, c, o, a = L.h, L.l, L.c, L.o, L.a; n = len(c); floor = min(D(b), l[q[3]:b + 1].min()); top = S.pull_start(b); rows = []
    def make(e, et):
        if (l[q[3] + 1:e + 1] <= floor - .5 * a[e]).any() or top < 0 or e <= top: return
        r = S.finish(e, floor, top, dict(more, etype=et)); rows.append(r) if r else None
    make(b + 1, "break"); left = False
    for u in range(b + 1, min(b + xe - s0 + 1, n)):
        y = U(u)
        if l[u] <= floor - .5 * a[b + 1] or c[u] < y - .3 * a[u] or S.st[S.J[u]] != 1 or (top >= 0 and h[u] > h[top]): break
        if left and u > b + 1 and l[u] <= y + .3 * a[u] and c[u] > y and c[u] > o[u] and c[u] > c[u - 1]: make(u, "return"); break
        if l[u] > y + .3 * a[u]: left = True
    return rows


def count(d, rr=2):
    if not len(d): return 0, 0
    x = d[d.ok & (d.rr >= rr)].sort_values("time", kind="stable").drop_duplicates(["side", "time"]); return len(x), len(x.drop_duplicates(["side", "opp"]))


def sides(W, lt, K=6, width=.6, gap=3):
    """入る足ごとに、上の線と下の線の表。向き -1 は鏡なので入れ替えるだけ。"""
    L = R.flip(W.F[lt], 1); up = Lines(L.h, L.c, L.a, M.peaks(L.h, 3), K, width, gap); dn = Lines(-L.l, -L.c, L.a, M.peaks(-L.l, 3), K, width, gap); return {1: (up, dn), -1: (dn, up)}
