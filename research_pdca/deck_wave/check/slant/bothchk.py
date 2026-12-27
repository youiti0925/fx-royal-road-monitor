"""両側の場面を作り直して比べる。重なりと、損の幅が差の5倍より狭い場面。使い方: python bothchk.py studyの出力 作業フォルダ"""
from mk import *
G = Path(sys.argv[1]); W = M.World(sys.argv[2]); T4 = ("SYM", "WEDGE", "FLAT_TOP", "FLAT_BOTTOM"); m = W.m; mt = m.t.values.astype("datetime64[ns]"); acol = "ac" if "ac" in m else None; print("1分足の列", list(m.columns))
for lt, lads in (("M15", ("H4-M15", "H1-M15")), ("M5", ("H1-M5", "M15-M5")), ("M1", ("M15-M1",))):
    g = [pd.read_pickle(G / f"both/USDJPY_{l}_base.pkl") for l in lads]; g = [x[x.kind.isin(T4)].reset_index(drop=True) for x in g]; x = g[0]; L = W.F[lt]
    same = all(len(x) == len(y) and (x.b.values == y.b.values).all() and np.allclose(x.upper, y.upper) and np.allclose(x.atr03_buy_trigger, y.atr03_buy_trigger) for y in g[1:]); d = scenes(W, lt); k = d.merge(x, on=["b", "kind"], suffixes=("", "_s")); a, u, l, h, w = k.a, k.upper, k.lower, k.high, k.low; bad = {}
    for c in ("upper", "lower", "high", "low", "s0", "first_plain"): bad[c] = int((np.abs(k[c] - k[c + "_s"]) > 1e-6).sum())
    q = np.searchsorted(mt, L.end[k.b.values]) - 1; sp = (m[acol].values - m.c.values)[q] if acol else k.spread_pips / 100; bad["spread"] = int((np.abs(sp * 100 - k.spread_pips) > .051).sum()); H = h - w; mid = (u + l) / 2
    for rd, bt, st in (("spread", u + sp, l), ("atr03", u + .3 * a, l - .3 * a), ("widest", h + sp, w)):
        for sd, s, t, far in (("buy", 1, bt, l), ("sell", -1, st, u)):
            for sn, z in (("opp", far), ("mid", mid)):
                risk = s * (t - z); p = f"{rd}_{sd}_"
                for c, v in ((f"{p}trigger", t), (f"{p}stop_{sn}", z), (f"{p}target_{sn}_height", t + s * H), (f"{p}target_{sn}_2r", t + 2 * s * risk)): bad[c] = int((np.abs(v - k[c]) > 2e-5).sum())
    sys.stdout.write(f"{lt} 自分 {len(d)} study {len(x)} 両方 {len(k)} 値の違い {({c: v for c, v in bad.items() if v}) or 0} | {lads} は同じ場面か {same}\n")
    for nm, y in (("asis", x), ("first", x[x.first_plain == 1])):
        o = y.sort_values("s0"); s0, b = o.s0.values, o.b.values; hit = np.array([((s0 <= b[i]) & (b >= s0[i])).sum() - 1 for i in range(len(o))]); r = np.sort(b); e = -1; n = 0
        for i, j in zip(s0, b):
            if i > e: n += 1
            e = max(e, j)
        print(f"   {nm} 場面 {len(y)} = {len(y) / 177:.2f}/週 {len(y) / 873:.2f}/日 | 別の場面と重なる {int((hit > 0).sum())} ({(hit > 0).mean():.0%}) | 重なりをまとめると {n} = {n / 177:.2f}/週 {n / 873:.2f}/日")
        for rd in ("spread", "atr03", "widest"): print("     ", rd, "損の幅が差の5倍より狭い(買い・売りのどちらか)", {sn: f"{int(((y[f'{rd}_buy_spread_over_stop_{sn}'] > .2) | (y[f'{rd}_sell_spread_over_stop_{sn}'] > .2)).sum())} ({((y[f'{rd}_buy_spread_over_stop_{sn}'] > .2) | (y[f'{rd}_sell_spread_over_stop_{sn}'] > .2)).mean():.0%})" for sn in ("opp", "mid")})
