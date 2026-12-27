"""作り直して study の行と比べる。使い方: python rebuild.py studyの出力(dw_repair) 作業フォルダ 足の組,..."""
from mk import *
import importlib.util, time
def main():
    G, TMP = sys.argv[1:3]; W = M.World(TMP); lads = [tuple(x.split("-")) for x in sys.argv[3].split(",")]
    for ht, lt in lads:
        name = f"{ht}-{lt}"
        for mg, rd in ((0., "first"), (.3, "first_k28")):
            t0 = time.time(); fun = [set() for _ in range(4)]; d = pd.concat([slant(Side(W, ht, lt, s), fun, mg) for s in (1, -1)], ignore_index=True); d = dedup(d, ["time", "side", "break_time", "line_a", "line_b"]); d.to_pickle(Path(TMP) / f"sl_{name}_{rd}.pkl")
            g = pd.read_pickle(Path(G) / f"slant/USDJPY_{name}_ltf.pkl"); g = g[(g.period == 60) & (g.reading == rd) & (g.group == "A")]; report(name, rd, d, g, [len(x) for x in fun], round(time.time() - t0))
        d = pd.concat([triangles(Side(W, ht, lt, s)) for s in (1, -1)], ignore_index=True).sort_values(["time", "side", "etype"], kind="stable").drop_duplicates(["etype", "side", "time"]).reset_index(drop=True)
        d.to_pickle(Path(TMP) / f"tri_{name}.pkl"); g = pd.read_pickle(Path(G) / f"tri/USDJPY_{name}_base.pkl"); g = g[g.group == "A"]; report(name, "tri", d, g, [], 0)


def report(name, what, d, g, fun, sec):
    k = ["side", "time", "etype"] if what == "tri" else ["side", "time"]; A = d.set_index(k); Z = g.set_index(k); both = A.index.intersection(Z.index); x, y = A.loc[both], Z.loc[both]; bad = {}
    for u, v in (("entry", "entry"), ("stop", "stop"), ("target", "target"), ("rr", "rr_top")): bad[u] = int((np.abs(x[u].values.astype(float) - y[v].values.astype(float)) > (1.1e-3 if u == "rr" else 2e-5)).sum())
    bad["opp"] = int((x.opp.values != y.opp.values).sum()); bad["top_time"] = int((x.top_time.values != y.top_time.values).sum()); gate = (y.pull_over == 0) & (y.news == 0) & (y.fall == 0) & (y.band == 0); bad["決まり"] = int((gate.values != x.ok.values.astype(bool)).sum())
    for c in (("brk_i", "a_i", "b_i", "touch_i") if what != "tri" else ("brk_i", "kind")): bad[c] = int((x[c].values != y[c].values).sum())
    if what == "tri": bad["plain"] = int((x.plain.values != y.first_plain.values).sum())
    p = d[d.ok & (d.rr >= 2)]; q = g[(g.pull_over == 0) & (g.news == 0) & (g.fall == 0) & (g.band == 0) & (g.rr_top >= 2)]
    print(name, what, "段(線・抜け・戻り・反発)", fun, "| 行 自分", len(d), "study", len(g), "自分だけ", len(A.index.difference(Z.index)), "studyだけ", len(Z.index.difference(A.index)), "| 値の違い", {k: v for k, v in bad.items() if v} or 0, "| 決まりと2倍の後", len(p), len(q), sec, "秒", flush=True)


main()
