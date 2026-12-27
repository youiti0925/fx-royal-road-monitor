"""study の行・段と比べる。使い方: python rebuild.py studyの出力/long 作業フォルダ 入る足,..."""
from mk_long import *
G, TMP = Path(sys.argv[1]), sys.argv[2]; W = M.World(TMP); LAD = dict(M15=("H4", "H1"), M5=("H1", "M15"), M1=("M15",)); 
for lt in sys.argv[3].split(","):
    for w, wd in (("06", .6), ("03", .3)):
        T = sides(W, lt, width=wd)
        for ht in LAD[lt]:
            for nd in ("both", "one"):
                f = [0] * 5; why = {}; d = pd.concat([scan(Side(W, ht, lt, s), *T[s], pq=nd == "both", funnel=f, why=why) for s in (1, -1)], ignore_index=True); d = d.sort_values(["time", "side", "etype"], kind="stable").drop_duplicates(["etype", "side", "time"]); g = pd.read_pickle(G / f"USDJPY_{ht}-{lt}_{w}_{nd}.pkl"); g = g[g.group == "A"]; k = ["etype", "side", "time"]; A, Z = d.set_index(k), g.set_index(k); i = A.index.intersection(Z.index); x, y = A.loc[i], Z.loc[i]
                bad = {u: int((np.abs(x[u].astype(float) - y[v].astype(float)) > 2e-5 * (50 if u == "rr" else 1)).sum()) for u, v in (("entry", "entry"), ("stop", "stop"), ("target", "target"), ("rr", "rr_top"))}; ok = (y.pull_over == 0) & (y.news == 0) & (y.fall == 0) & (y.band == 0); bad["決まり"] = int((ok.values != x.ok.values.astype(bool)).sum()); bad["opp"] = int((x.opp.values != y.opp.values).sum()); bad["線の点"] = int(sum(q != (r.q_h1, r.q_h2, r.q_l1, r.q_l2) for q, r in zip(x.q, y.itertuples())))
                s = pd.read_pickle(G / f"USDJPY_{ht}-{lt}_{w}_{nd}_funnel.pkl").tolist(); print(f"{ht}>{lt} {w} {nd} 段 自分 {f} study {s} 同じ {f == s} | 組Aの行 自分 {len(d)} study {len(g)} 両方 {len(i)} 値の違い { {a: b for a, b in bad.items() if b} or 0} | 2倍の後 入り・場面 {count(d)} | 形にならない理由 {why}", flush=True)
