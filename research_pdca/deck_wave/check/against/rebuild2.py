"""long2 を自分で作り直して比べる。使い方: python rebuild2.py studyの出力 作業フォルダ"""
from part import *
G, TMP = Path(sys.argv[1]), sys.argv[2]; W = M.World(TMP)


def shape2(L, U, D, u, d, b, shrink=.7, old=False):
    """2本の形。幅は2本とも始まった所(old=True は先に始まった所まで延ばす)と、遅い方の2つ目の端。"""
    x1, x2 = U.pts(u); y1, y2 = D.pts(d)
    if not (x1 < y2 and y1 < x2): return None
    g, k = U.g[u], -D.g[d]; up, dn = (lambda i: L.h[x1] + g * (i - x1)), (lambda i: L.l[y1] + k * (i - y1)); s0 = min(x1, y1); z = s0 if old else max(x1, y1); xe = max(x2, y2); w0, w1 = up(z) - dn(z), up(xe) - dn(xe); a, c, t = L.h[x2] - L.h[x1], L.l[y2] - L.l[y1], .5 * L.a[b]
    if not (w0 > 0 and 0 < w1 <= shrink * w0) or not up(b) > dn(b): return None
    kind = "SYM" if a < -t and c > t else "WEDGE" if (a < -t and c < -t) or (a > t and c > t) else "FLAT" if a < -t and abs(c) <= t else "FLATBREAK" if abs(a) <= t and c > t else ""
    return (kind, up, dn, s0, xe, w1 / w0) if kind else None


def scan2(S, U, D, both, old=False):
    L = S.L; m = len(L.c); c, o, a = L.c, L.o, L.a; go = np.r_[(c[1:] > c[:-1]) & (c[1:] > o[1:]), False]; ii, dd = np.nonzero(U.dead >= 0); by = {}; first = int(np.searchsorted(L.t, START)); rows = []
    for i, d in zip(ii.tolist(), dd.tolist()):
        b = int(U.dead[i, d])
        if first <= b < m - 1 and go[b] and need(U, (i, d)) and U.pts((i, d))[1] + 4 <= b and not (i + U.K < len(U.piv) and b > U.piv[i + U.K] + 3): by.setdefault(b, []).append((i, d))
    for b in sorted(by):
        live = [r for r in U.at(b) if U.dead[r] >= b and need(U, r)]; u = max(live, key=lambda r: score(U, r, "slope")); p, _ = U.pts(u)
        if u not in by[b] or not c[b] > L.h[p] + U.g[u] * (b - p) + .3 * a[b] or int(S.st[S.J[b]]) != 1: continue
        ps = sorted([r for r in D.at(b, True) if D.loose[r] > b and (not both or need(D, r))], key=lambda r: score(D, r, "slope"), reverse=True); f = d = None
        for d in ps:
            f = shape2(L, U, D, u, d, b, old=old)
            if f: break
        if not f or b - f[4] > f[4] - f[3]: continue
        q = (*U.pts(u), *D.pts(d)); rows += enter(S, b, q, *f[1:5], dict(kind=f[0], q=q, ratio=f[5], back=abs(q[0] - q[2])))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    for lt, hs in (("M15", ("H4", "H1")), ("M5", ("H1", "M15")), ("M1", ("M15",))):
        T = sides(W, lt, K=10, gap=2); big = {}
        for ht in hs:
            for nd in ("both", "one"):
                d = pd.concat([scan2(Side(W, ht, lt, s), *T[s], nd == "both") for s in (1, -1)], ignore_index=True).sort_values(["time", "side", "etype"], kind="stable").drop_duplicates(["etype", "side", "time"]); g = pd.read_pickle(G / f"long2/USDJPY_{ht}-{lt}_{nd}_m039_07.pkl"); g = g[g.group == "A"]
                k = ["etype", "side", "time"]; A, Z = d.set_index(k), g.set_index(k); i = A.index.intersection(Z.index); x, y = A.loc[i], Z.loc[i]; bad = {v: int((np.abs(x[v].astype(float) - y[w].astype(float)) > e).sum()) for v, w, e in (("entry", "entry", 2e-5), ("stop", "stop", 2e-5), ("target", "target", 2e-5), ("rr", "rr_top", 2e-3), ("ratio", "shrink_ratio", 1e-3))}
                bad.update(決まり=int((((y.pull_over == 0) & (y.news == 0) & (y.fall == 0) & (y.band == 0)).values != x.ok.values.astype(bool)).sum()), 線の点=int(sum(q != (r.q_h1, r.q_h2, r.q_l1, r.q_l2) for q, r in zip(x.q, y.itertuples()))), 底=int((x.opp.values != y.opp.values).sum()), 形=int((x.kind.values != y.kind.values).sum()))
                print(f"{ht}>{lt} {nd} 組Aの行 自分 {len(d)} study {len(g)} 両方 {len(i)} 違い { {a: b for a, b in bad.items() if b} or 0} | 2倍の後 入り・機会 {count(d)}", flush=True); big.setdefault(nd, []).insert(0, d)     # 同じ時刻は1時間足の組が先(study と同じ)
        if lt != "M15": continue
        for nd, z in big.items():
            d = pd.concat(z); e, o = count(d); u = d[d.ok & (d.rr >= 2)].drop_duplicates(["side", "time"]); print(f"大2組 long2 {nd}: 入り {e} 機会 {o} = {o / WEEKS:.2f}/週 | 形 {u.kind.value_counts().to_dict()} | 幅の比 真ん中 {u.ratio.median():.2f} 0.5以下 {(u.ratio <= .5).mean():.0%} | 2本の始まりの差(本) 真ん中 {u.back.median():.0f}")
            d2 = pd.concat([scan2(Side(W, ht, "M15", s), *T[s], nd == "both", old=True) for ht in hs[::-1] for s in (1, -1)]); e, o = count(d2); print(f"   幅を先に始まった所まで延ばす(前の測り方)なら 入り {e} 機会 {o} = {o / WEEKS:.2f}/週")
