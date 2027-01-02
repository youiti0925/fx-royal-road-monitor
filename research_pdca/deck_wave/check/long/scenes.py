"""両側の場面の作り直し、平行に近いか、2つの予約の間。使い方: python scenes.py studyの出力/long 作業フォルダ"""
from mk_long import *
G, TMP = Path(sys.argv[1]), sys.argv[2]; W = M.World(TMP); HT = dict(M15="H4", M5="H1", M1="M15")
def scenes(L, U, D, sets):
    c, a = L.c, L.a; found = {}
    for b in range(int(np.searchsorted(L.t, START)), len(c)):
        us = [r for r in U.at(b) if U.dead[r] > b]; ds = [r for r in D.at(b) if D.dead[r] > b] if us else []
        if not ds: continue
        for pu, pd_ in sets:
            x = [r for r in us if not pu or need(U, r)]; y = [r for r in ds if not pd_ or need(D, r)]
            if not x or not y: continue
            u, d = max(x, key=lambda r: score(U, r, "study")), max(y, key=lambda r: score(D, r, "study")); q = (*U.pts(u), *D.pts(d))
            if found.get(q, (b + 1,))[0] <= b: continue
            f = pair(L, U, D, u, d, b, flat=True)
            if isinstance(f, str): continue
            k, up, dn, s0, xe = f; j = np.arange(s0, b + 1)
            if not dn(b) <= c[b] <= up(b) or b - xe > xe - s0 or (c[j] > up(j) + .3 * a[j]).any() or (c[j] < dn(j) - .3 * a[j]).any(): continue
            found[q] = (b, k, up(b), dn(b))
    return {(v[0], *q): v for q, v in found.items()}
qt = lambda v: " / ".join(f"{x:.2f}" for x in np.quantile(v, [.1, .25, .5, .75, .9]))
def ratios(L, h1, h2, l1, l2, b):
    up = lambda i: L.h[h1] + (L.h[h2] - L.h[h1]) / (h2 - h1) * (i - h1); dn = lambda i: L.l[l1] + (L.l[l2] - L.l[l1]) / (l2 - l1) * (i - l1); w = lambda i: up(i) - dn(i); s0, xe, cs = min(h1, l1), max(h2, l2), max(h1, l1); return w(xe) / w(s0), w(xe) / w(cs), (cs - s0) / (xe - s0), w(b) / w(s0)
def par(name, R4):
    r = np.array(R4); print(f"  {name}: 数 {len(r)} | 決まりの比(最後の点の幅÷形の始まりの幅。始まりは延ばした線) {qt(r[:, 0])} | 0.6以上 {(r[:, 0] >= .6).mean():.0%} 0.5以上 {(r[:, 0] >= .5).mean():.0%} || 2本とも始まった所から測った比 {qt(r[:, 1])} | 0.7より大きい {int((r[:, 1] > .7).sum())} ({(r[:, 1] > .7).mean():.0%}) 0.8より大きい {int((r[:, 1] > .8).sum())} ({(r[:, 1] > .8).mean():.0%})")
for lt in ("M15", "M5", "M1"):
    T = sides(W, lt)[1]; L = R.flip(W.F[lt], 1)
    for nd in ("both", "one"):
        g = pd.read_pickle(G / f"USDJPY_{HT[lt]}-{lt}_06_{nd}_scenes.pkl"); Q = list(zip(g.b, g.q_h1, g.q_h2, g.q_l1, g.q_l2)); print(f"## {lt} {nd}")
        if not (lt == "M1" and nd == "one"): m = scenes(L, *T, [(1, 1)] if nd == "both" else [(1, 0), (0, 1)]); print("  場面 自分", len(m), "study", len(g), "違い", len(set(m) ^ set(Q)), "線の値の違い", int(sum(abs(m[q][2] - u) > 1e-6 or abs(m[q][3] - l) > 1e-6 for q, u, l in zip(Q, g.upper, g.lower) if q in m)))
        g = g.drop_duplicates(["b", "kind"]); par("場面", [ratios(L, *map(int, x[1:]), int(x[0])) for x in zip(g.b, g.q_h1, g.q_h2, g.q_l1, g.q_l2)])
        for rd in ("spread", "atr03", "widest"):
            d = (g[f"{rd}_buy_trigger"] - g[f"{rd}_sell_trigger"]) * 100; x = d / g.spread_pips; b5, s5 = g[f"{rd}_buy_spread_over_stop_opp"] > .2, g[f"{rd}_sell_spread_over_stop_opp"] > .2; bm, sm = g[f"{rd}_buy_spread_over_stop_mid"] > .2, g[f"{rd}_sell_spread_over_stop_mid"] > .2
            print(f"  {rd}: 買いの予約−売りの予約 pips {qt(d)} | 差の何倍 {qt(x)} | 10倍より近い {int((x < 10).sum())} | 損の幅が差の5倍より狭い 反対の線: 買い {int(b5.sum())} 売り {int(s5.sum())} 両方 {int((b5 & s5).sum())} / 真ん中: 買い {int(bm.sum())} 売り {int(sm.sum())} 両方 {int((bm & sm).sum())} (全部 {len(g)})")
print("## 入り(組A・利益2倍)")
for nd in ("both", "one"):
    for nm, lads in (("大2組", ("H4-M15", "H1-M15")), ("小3組", ("H1-M5", "M15-M5", "M15-M1"))):
        out = []
        for l in lads:
            g = pd.read_pickle(G / f"USDJPY_{l}_06_{nd}.pkl"); g = g[(g.group == "A") & (g.pull_over == 0) & (g.news == 0) & (g.fall == 0) & (g.band == 0) & (g.rr_top >= 2)]
            for r in g.itertuples(): out.append((r.side, r.time, ratios(R.flip(W.F[l.split("-")[1]], 1 if r.side == "long" else -1), int(r.q_h1), int(r.q_h2), int(r.q_l1), int(r.q_l2), int(r.brk_i))))
        x = {o[:2]: o[2] for o in out}; par(f"{nd} {nm}", list(x.values()))
