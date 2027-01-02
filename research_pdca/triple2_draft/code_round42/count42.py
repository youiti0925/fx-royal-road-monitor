"""直しの前と後の入りと、別々の機会の数(週に)。資料の決まりの部分は 38・40回目の作りのまま。成績は計算しない。
python count42.py <直し>   -> scratch に入りの表    python count42.py table -> counts.csv"""
import os
import sys
import lib42 as Z
from lib42 import B, F, N, Q, T, np, pd

NAMES = {"none": "前(今の作りのまま)", "alt": "直し1だけ(山と谷を交互に。首は水平)", "alt+line": "後(直し1+直し2 斜めの首)",
         "alt+line+right": "参考: 後+右の肩は一番高い山", "alt+line+k5": "参考: 後+山谷を左右5本(所有者が○の絵と同じ)"}
WHAT = {"big_M5": "大きい波(波全体、5分足)", "leg_M5": "最後の波(5分足)", "big_M15": "大きい波(波全体、15分足)", "big_M15_old": "大きい波(15分足、38回目の点検の22回と同じ決まり)"}


def one(name):
    d15 = pd.read_pickle(Z.SCR / f"rows_M15_{name}.pkl")
    big, leg = (pd.read_pickle(Z.SCR / f"rows_{w}_{name}.pkl") for w in ("M5", "leg"))
    out = {}
    B.use_pair("USDJPY")
    P = F.Params(None, "M15")
    J = Q.Judge(P, F.load_bars(P), d15)
    out["big_M15"], out["big_M15_old"] = J.choose(), J.choose(**Q.OLD)
    d = Z.SCR / f"v_{name}"
    d.mkdir(exist_ok=True)
    if not (d / "cache_USDJPY").exists():
        os.symlink(Z.SCR / "cache_USDJPY", d / "cache_USDJPY")
    B.SCR = d
    pd.to_pickle((big, leg), d / "rows_USDJPY.pkl")
    K = N.Kit("USDJPY")
    out["big_M5"] = K.J.choose()
    build = N.build
    N.build = lambda K, kinds=("T0", "T2"): build(K, ("T0", "T2"))
    _, t = N.table(K)
    N.build = build
    out["leg_M5"] = t[(t.type == "T2") & (t.part == "main") & (t.target == "far")].reset_index(drop=True)
    out["leg_M5_near"] = t[(t.type == "T2") & (t.part == "main") & (t.target == "near")].reset_index(drop=True)
    pd.to_pickle(out, Z.SCR / f"sel_{name}.pkl")
    print(name, {k: len(v) for k, v in out.items()})


def table():
    rows = []
    sel = {n: pd.read_pickle(Z.SCR / f"sel_{n}.pkl") for n in NAMES if (Z.SCR / f"sel_{n}.pkl").exists()}
    n = len(B.WEEKS)
    for w in list(WHAT) + ["leg_M5_near"]:
        base = {(r.side, r.time, r.kind) for r in sel["none"][w].itertuples()}
        for v, s in sel.items():
            d = s[w]
            key = {(r.side, r.time, r.kind) for r in d.itertuples()}
            g = T.groups(d)
            hs = d.form.eq("hs")
            rows.append(dict(版=WHAT.get(w, "最後の波(5分足。利確は近い線)"), 直し=NAMES[v], 入り=len(d), うち三尊=int(hs.sum()), 別々の機会=g, 週に=round(g / n, 3), 週1回に対して=f"{100 * g / n:.0f}%",
                             三尊だけの機会=T.groups(d[hs]), 消えた入り=len(base - key), 増えた入り=len(key - base)))
    d = pd.DataFrame(rows)
    d.to_csv(Z.OUT / "counts.csv", index=False, encoding="utf-8-sig")
    print(n, "週")
    print(d.to_string())
    r = []
    for w in ("M5", "M15", "leg"):
        for v in NAMES:
            f = Z.SCR / f"rows_{w}_{v}.pkl"
            if f.exists():
                q = pd.read_pickle(f)
                r.append(dict(足=w, 直し=NAMES[v], **{f"{k}_{form or '旗など'}": int(x) for (k, form), x in q.groupby(["kind", "form"]).size().items()}))
    pd.DataFrame(r).to_csv(Z.OUT / "candidates.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(r).to_string())


if __name__ == "__main__":
    table() if sys.argv[1] == "table" else one(sys.argv[1])
