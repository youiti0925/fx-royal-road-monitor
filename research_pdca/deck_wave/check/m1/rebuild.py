"""入りの一覧を1分足から作り直して全部比べ、くじの60件を点ごとに確かめる。使い方: python rebuild.py c2のフォルダ 作業フォルダ"""
import sys, time
from base import *
from collections import Counter
C, TMP = sys.argv[1:3]; m, F, ST = get(TMP); cal = R.news_times()


def flags(F, ST, ht, lt):
    """旗・片側が平らな三角。自分の作り。"""
    H0, L0 = F[ht], F[lt]; J = np.searchsorted(H0.end, L0.end, side="right") - 1; n = len(L0.c); out = {}
    for s in (1, -1):
        H, L = R.flip(H0, s), R.flip(L0, s); pk = lambda v, k: np.array([i for i in np.nonzero(np.r_[False, (v[1:-1] > v[:-2]) & (v[1:-1] >= v[2:]), False])[0] if R.is_peak(v, i, k)])
        hp, PH, PL = pk(H.h, 5), pk(L.h, 3), pk(-L.l, 3); h, l, c, o, a = L.h, L.l, L.c, L.o, L.a
        go = np.nonzero(np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False] & (L.t >= START) & (ST[ht][J[np.minimum(np.arange(n) + 1, n - 1)]] == s))[0]
        for t in go:
            q = np.searchsorted(hp, J[t] - 5, side="right")
            if not q or not a[t] > 0: continue
            x = int(np.searchsorted(L.t, H.t[hp[q - 1]])); hs = list(PH[np.searchsorted(PH, max(x, t - 3000)):np.searchsorted(PH, t - 3, side="right")][-2:]); ls = PL[max(0, np.searchsorted(PL, t - 3, side="right") - 40):np.searchsorted(PL, t - 3, side="right")]
            top = x + int(np.argmax(h[x:t + 1]))
            hs = [u for u in hs if u >= top]
            if top < t - 3 and top not in hs: hs = [top] + hs
            ls = ls[ls > top]
            if len(hs) < 2 or len(ls) < 2: continue
            x1, x2, y2 = int(hs[-2]), int(hs[-1]), int(ls[-1]); b = ls[ls < x2]
            if not len(b): continue
            y1 = int(b[-1])
            if not x1 < y1 < x2 < y2: continue
            up, dn = (h[x2] - h[x1]) / (x2 - x1), (l[y2] - l[y1]) / (y2 - y1); f = lambda i: h[x1] + up * (i - x1); g = lambda i: l[y1] + dn * (i - y1); tol = .5 * a[t]
            w0, w1 = f(x1) - g(x1), f(y2) - g(y2)
            if w0 <= 0 or w1 <= 0: continue
            dh, dl = h[x2] - h[x1], l[y2] - l[y1]; kind = "TRI" if abs(dh) <= tol and dl > tol else "FLAG" if dh < -tol and dl < -tol and .7 <= w1 / w0 <= 1.3 else None
            if not kind or t - y2 > y2 - x1 or not (c[t] > f(t) + .3 * a[t] and c[t - 1] <= f(t - 1) + .3 * a[t - 1]): continue
            if any(c[u] > f(u) + .3 * a[u] and c[u + 1] > c[u] and c[u + 1] > o[u + 1] for u in range(x2 + 1, t)): continue
            if any(h[u] > f(u) + tol for u in range(x1, y2 + 1)) or any(c[u] < g(u) - .3 * a[u] for u in range(y1, t + 1)): continue
            hi, lo = max(h[x1], h[x2]), min(l[y1], l[y2]); d = hi - lo; prior = "none"
            for u in range(x1 - 1, max(0, x1 - 4000) - 1, -1):
                A, B = h[u] > hi + d, l[u] < lo - d
                if A or B: prior = "none" if A and B else "above" if A else "below"; break
            meth = "cont" if prior == "below" else "cont_pull"; ref = min(g(t), l[y2:t + 1].min()); e = t + 1; st0 = ref - .5 * a[e]
            def add(u, et):
                sp = ref - .5 * a[u]
                if l[y2 + 1:u + 1].min() <= sp or not c[u] > sp: return False
                out[("long" if s > 0 else "short"), str(pd.Timestamp(L.end[u])), et, meth, kind] = (round(s * c[u], 5), round(s * sp, 5), round(s * h[top], 5)); return True
            if not add(e, "break"): continue
            left = False
            for u in range(t + 1, min(t + (y2 - x1) + 1, n)):
                if l[u] <= st0 or c[u] < f(u) - .3 * a[u] or h[u] > h[top] or ST[ht][J[u]] != s: break
                if left and l[u] <= f(u) + .3 * a[u] and c[u] > f(u) and c[u] > o[u] and c[u] > c[u - 1]: add(u, "return"); break
                if l[u] > f(u) + .3 * a[u]: left = True
    return out


src = (HERE.parent / "my.py").read_text()
for a, b in (("Rr+rsw<=t)", "Rr+rsw<=t+1)"), ("if not A<N1<Hd or not PH[N1]", "if A<N1<Hd and L.l[Hd]>L.l[N1:N2+1].min(): continue\n                        if not A<N1<Hd or not PH[N1]")): assert a in src; src = src.replace(a, b)
g = dict(__name__="mine", __file__=str(HERE.parent / "my.py")); exec(compile(src, "mine", "exec"), g); m0 = g["load"]()
allmine = {}
for ht, lt in (("M15", "M1"), ("M5", "M1")):
    b = pd.read_pickle(Path(C) / f"USDJPY_{ht}-{lt}_base.pkl"); t0 = time.time(); mine = {}
    d, _ = g["reversal"](m0, htf=ht, ltf=lt, rsw=2)
    for x in d.itertuples(): mine[x.side, str(x.time), x.etype, "reversal", x.pattern] = (x.entry, x.stop, x.target)
    for s in (1, -1):
        for (sd, t, et), v in R.my_line_rows(F[ht], F[lt], ST[ht], s, 2).items(): mine[sd, t, et, "line_htf", "LINE"] = (v["entry"], v["stop"], v["target"])
    mine.update(flags(F, ST, ht, lt)); allmine[ht] = mine
    b = b[b.method != "line_ltf"]; their = {(x.side, x.time, x.etype, x.method, x.pattern): (x.entry, x.stop, x.target) for x in b.itertuples()}
    for me in ("reversal", "line_htf", "cont", "cont_pull"):
        A, B = {k for k in mine if k[3] == me}, {k for k in their if k[3] == me}; k = A & B; print(ht, lt, me, "自分", len(A), "一覧", len(B), "同じ", len(k), "値段の違い", sum(max(abs(p - q) for p, q in zip(mine[z], their[z])) > 2e-5 for z in k), "自分だけ", sorted(A - B)[:3], "一覧だけ", sorted(B - A)[:3], [(z[:3], mine[z], their[z]) for z in k if max(abs(p - q) for p, q in zip(mine[z], their[z])) > 2e-5], round(time.time() - t0), "秒", flush=True)

print("\nくじの60件(乱数2027)。1分足だけから、点ごとに見る"); dd = []
for l in ("M15>M1", "M5>M1"): dd.append(gated(C, l, F, ST, cal)[0])
v = pd.DataFrame(union(dd[:1])).assign(src="M15>M1"); w = pd.DataFrame(union(dd[1:])).assign(src="M5>M1"); sm = pd.concat([v.sample(40, random_state=2027), w.sample(20, random_state=2027)]); bad = Counter(); kinds = Counter()
M = m0.set_index("t")
for x in sm.itertuples():
    s = 1 if x.side == "long" else -1; T = pd.Timestamp(x.time); z = M.loc[T - pd.Timedelta("10D"):T - pd.Timedelta("1min")]; assert z.index[-1] < T
    o, h, l, c = (z.o.values, z.h.values, z.l.values, z.c.values) if s > 0 else (-z.o.values, -z.l.values, -z.h.values, -z.c.values); off = int(x.i) - (len(z) - 1); at = lambda k: int(getattr(x, k)) - off; e = len(z) - 1
    tr = np.maximum(h, np.r_[c[0], c[:-1]]) - np.minimum(l, np.r_[c[0], c[:-1]]); a = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values; kinds[x.src, x.pattern] += 1; E = lambda n, ok: bad.update([n] if not ok else [])
    E("入る値段", abs(s * c[e] - x.entry) < 1e-6); top = at("top_i"); E("利確", abs(s * h[top] - x.target) < 1e-6); E("押しの高値を越えていない", h[top + 1:e + 1].max() <= h[top]); E("底", s * 1 and l[top + 1:e + 1].min() == l[at("low_i")])
    if x.method == "reversal":
        A, N, Q = at("p_A"), at("p_N"), at("p_R"); br = at("break_i"); H_ = at("p_Hd") if x.pattern == "IHS" else None
        if x.pattern == "IHS":
            N2 = at("p_N2"); f = lambda u: h[N] + (h[N2] - h[N]) / (N2 - N) * (u - N); E("順番", top < A < N < H_ < N2 < Q < br <= e); E("頭が一番先", l[H_] == l[A:e + 1].min()); E("頭と肩の差", l[H_] < l[A] - .5 * a[A] and l[H_] < l[Q] - .5 * a[Q]); ref = l[Q]
        else: f = lambda u: h[N]; E("順番", top < A < N < Q < br <= e); E("2つの底の差", abs(l[A] - l[Q]) <= .5 * a[Q]); E("首が一番高い", h[A + 1:br].max() <= h[N]); ref = min(l[A], l[Q])
        E("抜け", c[br] > f(br) + .3 * a[br] and c[br - 1] <= f(br - 1) + .3 * a[br - 1]); E("次の足", c[br + 1] > c[br] and c[br + 1] > o[br + 1])
        if x.etype == "return": E("戻り", l[e] <= f(e) + .3 * a[e] and c[e] > f(e))
    elif x.method == "line_htf": ref = min(l[top + 1:e + 1].min(), s * x.line); E("線の上で閉じた", c[e] > s * x.line)
    else: A, B1, N, Q = at("p_A"), at("p_B1"), at("p_N"), at("p_R"); br = at("break_i"); E("順番", A < B1 < N < Q < br <= e); g2 = l[B1] + (l[Q] - l[B1]) / (Q - B1) * (br - B1); ref = min(g2, l[Q:br + 1].min())
    E("損切り", abs(s * (ref - .5 * a[e]) - x.stop) < 2e-5); E("損の2倍", (h[top] - c[e]) / (c[e] - s * x.stop) >= 1.9995)
print("内訳", dict(kinds), "| 違い", dict(bad) or "0")
