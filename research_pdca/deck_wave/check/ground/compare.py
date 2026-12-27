"""study の列と自分の列を1列ずつ比べる。使い方: python compare.py 一覧(c3) studyの列(ground) 作業フォルダ"""
from mine import *
C, G, TMP = sys.argv[1:4]; W = World(TMP); print("向きの速い作りと遅い作りが同じ:", {k: bool((fast_trend(W.F[k]) == W.ST[k]).all()) for k in ("H4", "H1", "M15", "D", "W")})
for lad, key, meth, pick in (("H4>M15", "大4h", ("reversal", "line_htf"), None), ("M15>M1", "15m1m", ("reversal", "line_htf", "cont_pull"), 200)):
    d = entries(W, C, lad, meth); g = pd.read_pickle(Path(G) / f"ground_{key}.pkl"); print(lad, "行", len(d), len(g), "鍵が同じ", set(zip(d.side, d.time)) == set(zip(g.side, g.time)))
    if pick: d = d.iloc[np.sort(np.random.default_rng(20261227).choice(len(d), pick, replace=False))]
    t = table(W, d); t.to_pickle(Path(TMP) / f"my_{key}.pkl"); g = g.set_index(["side", "time"]).loc[list(zip(t.side, t.time))].reset_index(); bad = {}; cols = [c[3:] for c in t if c.startswith("my_")]
    for c in cols:
        if c not in g: print("study に無い", c); continue
        x, y = t["my_" + c], g[c]
        if not (pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y)): ne = x.astype(str).values != y.astype(str).values
        else: u, v = x.values.astype(float), y.values.astype(float); ne = ~((np.abs(u - v) <= 1e-6 * np.maximum(1, np.abs(v))) | (np.isnan(u) & np.isnan(v)))
        if ne.any(): bad[c] = int(ne.sum()); print("  違い", c, int(ne.sum()), [(t.time[i], x[i], y[i]) for i in np.nonzero(ne)[0][:3]])
    print(lad, "比べた列", len(cols), "行", len(t), "違う列", bad, "| 比べていない列", [c for c in g.columns[list(g.columns).index("atr_ltf"):] if c not in cols])
