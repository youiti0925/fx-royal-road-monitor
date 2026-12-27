"""study の列・表と自分の数を比べる。使い方: python compare.py 一覧(c3) studyの列(ground2) 作業フォルダ"""
from own import *
C, G, TMP = sys.argv[1:4]; W = M.World(TMP); load = lambda k: pd.concat([pd.read_pickle(p) for p in sorted(Path(G).glob(f"ground_{k}*.pkl"))], ignore_index=True)
for lad, key, meth, pick in (("H4>M15", "大4h", ("reversal", "line_htf"), None), ("M15>M1", "15m1m", ("reversal", "line_htf", "cont_pull"), 300)):
    d = M.entries(W, C, lad, meth); g = load(key); print(lad, "行", len(d), len(g), "鍵が同じ", set(zip(d.side, d.time)) == set(zip(g.side, g.time)))
    if pick: d = d.iloc[np.sort(np.random.default_rng(271828).choice(len(d), pick, replace=False))]
    d = d.reset_index(drop=True).rename(columns={"shape": "shape_"}); rs = []
    for x in d.itertuples(): r = M.row(W, x, x.shape_); r.update(extra(W, x, r)); rs.append(r)
    t = pd.DataFrame(rs); t.insert(0, "side", d.side); t.insert(1, "time", d.time); t["opp"] = d.opp; t["method"] = d.method; t["etype"] = d.etype; t["entry"] = d.entry; t["ladder"] = d.ladder; t["i"] = d.i; t.to_pickle(Path(TMP) / f"own_{key}.pkl")
    y = g.set_index(["side", "time"]).loc[list(zip(t.side, t.time))].reset_index(); bad = {}; skip = []
    names = [c for c in t if c.startswith(("hi_", "line_", "ln", "item_", "struct_", "dir_", "axis", "wall_", "candle", "pin", "against", "ind_", "fib_", "swing_"))]
    for c in names:
        if c not in y: skip.append(c); continue
        u, v = t[c], y[c]
        if not (pd.api.types.is_numeric_dtype(u) and pd.api.types.is_numeric_dtype(v)): ne = u.astype(str).values != v.astype(str).values
        else: a, b = u.values.astype(float), v.values.astype(float); ne = ~((np.abs(a - b) <= 1e-6 * np.maximum(1, np.abs(b))) | (np.isnan(a) & np.isnan(b)))
        if c == "item_サポレジ" or c == "item_D_サポレジ": continue      # 線の読みが変わったので下の表で見る
        if ne.any(): bad[c] = int(ne.sum()); print("  違い", c, int(ne.sum()), [(t.side[i], t.time[i], u[i], v[i]) for i in np.nonzero(ne)[0][:3]])
    z = np.where(t.wall_r1_atrE == 1, -1, t.line_60_keep); print(" 比べた列", len(names) - len(skip), "行", len(t), "違い", bad, "無い列", skip, "| item_サポレジ の違い", int((z != y["item_サポレジ"]).sum()))
