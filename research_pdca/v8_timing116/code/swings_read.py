"""別ルートの実験。王道の検証ではない。swings.csv.gz を、形の組ごとに「前の端を越える割合 − でたらめの期待」と 1 回 pips で読む。4 つの期間すべてで同じ向きの組に ★。"""
import pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; d = pd.read_csv(R + "research_pdca/v8_timing116/tables/swings.csv.gz", parse_dates=["time"])
d["per"] = pd.cut(d.time, pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"])
d["rb"] = pd.cut(d.r, [0, .25, .382, .5, .618, .8, 1, 1.5, 99], labels=["〜25%", "25〜38%", "38〜50%", "50〜62%", "62〜80%", "80〜100%", "100〜150%", "150%〜"])
d["nb"] = d.n.clip(upper=3); d["sp"] = pd.cut(d.tB / d.tA.clip(lower=1), [-1, .5, 1, 2, 9999], labels=["押しが速い(半分以下)", "同じくらいまで", "2 倍まで", "押しが遅い(2 倍超)"])
def show(keys, minn=150):
    for k, g in d.groupby(keys, observed=True):
        p = g.groupby("per", observed=True).agg(n=("win", "size"), w=("win", "mean"), e=("exp", "mean"), pp=("pips", "mean"))
        if len(p) < 4 or p.n.min() < minn: continue
        edge = (p.w - p.e) * 100; star = " ★" if (np.sign(p.pp) == np.sign(p.pp.iloc[0])).all() and p.pp.abs().min() >= .3 else ""
        print(f"  {k}: 回数 {p.n.tolist()} 越える% {(p.w*100).round(0).astype(int).tolist()} 期待との差 {edge.round(1).tolist()} 1回pips {p.pp.round(2).tolist()}{star}")
for th in (5, 10, 20, 40):
    globals()["d"] = dd = d  # noqa
    sub = d[d.th == th]; print(f"=== θ={th} pips 全体 {len(sub)} 回、1回 {sub.pips.mean():+.2f} pips、越える {sub.win.mean():.0%}(期待 {sub.exp.mean():.0%})")
    d = sub
    print(" 押しの深さ"); show("rb", 100 if th >= 20 else 150)
    print(" 段の数"); show("nb", 100 if th >= 20 else 150)
    print(" 押しの速さ"); show("sp", 100 if th >= 20 else 150)
    if th <= 10: print(" 深さ × 段"); show(["rb", "nb"])
    d = dd
