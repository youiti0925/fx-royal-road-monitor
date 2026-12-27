"""まだ点検していない 5分>1分 の斜め・near・long2 を自分で作り直して比べる。使い方: python m5m1.py studyの出力 作業フォルダ"""
from part import *
G, TMP = Path(sys.argv[1]), sys.argv[2]; import rebuild2 as R2
W = R2.W; W.V.update({(s, "M5"): R.flip(W.F["M5"], s) for s in (1, -1)})
def rep(n, d, g, k, more=()):
    A, Z = d.set_index(k), g.set_index(k); i = A.index.intersection(Z.index); x, y = A.loc[i], Z.loc[i]; bad = {v: int((np.abs(x[v].astype(float) - y[w].astype(float)) > e).sum()) for v, w, e in (("entry", "entry", 2e-5), ("stop", "stop", 2e-5), ("target", "target", 2e-5), ("rr", "rr_top", 2e-3))}; bad.update(底=int((x.opp.values != y.opp.values).sum()), 決まり=int((((y.pull_over == 0) & (y.news == 0) & (y.fall == 0) & (y.band == 0)).values != x.ok.values.astype(bool)).sum()), **{c: int((x[c].values != y[c].values).sum()) for c in more}); print(n, "行 自分", len(d), "study", len(g), "両方", len(i), "違い", {a: b for a, b in bad.items() if b} or 0, flush=True)
m = G / "m51"; Sd = [Side(W, "M5", "M1", s) for s in (1, -1)]
T = sides(W, "M1", K=10, gap=2); d = pd.concat([R2.scan2(Sd[0 if s > 0 else 1], *T[s], True) for s in (1, -1)]).sort_values(["time", "side", "etype"], kind="stable").drop_duplicates(["etype", "side", "time"]); g = pd.read_pickle(m / "USDJPY_M5-M1_long2.pkl"); rep("long2 両側", d, g[g.group == "A"], ["etype", "side", "time"])
d = pd.concat([triangles(q) for q in Sd]).sort_values(["time", "side", "etype"], kind="stable").drop_duplicates(["etype", "side", "time"]); g = pd.read_pickle(m / "USDJPY_M5-M1_tri.pkl"); rep("near", d, g[g.group == "A"], ["etype", "side", "time"], ("brk_i", "kind"))
fun = [set() for _ in range(4)]; d = dedup(pd.concat([slant(q, fun) for q in Sd]), ["time", "side", "break_time", "line_a", "line_b"]); g = pd.read_pickle(m / "USDJPY_M5-M1_ltf.pkl"); rep("斜め first", d, g[(g.period == 60) & (g.reading == "first") & (g.group == "A")], ["side", "time"], ("a_i", "b_i", "brk_i"))
