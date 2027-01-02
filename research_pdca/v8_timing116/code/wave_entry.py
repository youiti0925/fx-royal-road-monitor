"""別ルートの実験。王道の検証ではない。wave_halfyear.csv から、入る前の波形の数字 1 つずつを 5 つの組に分け、
前の 3 か月・後ろの 3 か月の両方で、勝率(±10)と 60 分後の動き(pips)が同じ向きにずれる組だけを出す。"""
import pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; d = pd.read_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv")
d["win"] = np.where(d.tf10 < d.ta10, 1.0, np.where(d.ta10 < d.tf10, 0.0, np.nan)); d["swing"] = pd.to_numeric(d.swing, errors="coerce"); d["min_nth"] = pd.to_numeric(d.min_nth, errors="coerce")
num = ["rng240", "sq30", "sq10", "act15", "run3", "run10", "run30", "run60", "run240", "eff240", "pos240", "far", "round", "dist", "body", "body_atr", "wick_back", "prev_body", "touch", "stair", "atr5", "upshare", "last1", "swing", "min_nth", "n_lines", "hour"]
out = []
for f in num:
    try: d["_q"] = pd.qcut(d[f].rank(method="first"), 5, labels=False)
    except Exception: continue
    for q, g in d.groupby("_q"):
        a, b = g[g.half == "前"], g[g.half == "後"]
        if min(len(a), len(b)) < 200: continue
        wa, wb = a.win.mean() - .5, b.win.mean() - .5; ca, cb = a.c60.mean(), b.c60.mean()
        out.append(dict(f=f, q=q, lo=g[f].min(), hi=g[f].max(), na=len(a), nb=len(b), wa=wa, wb=wb, ca=ca, cb=cb))
o = pd.DataFrame(out); o.to_csv(R + "research_pdca/v8_timing116/tables/wave_entry.csv", index=False)
k = o[(np.sign(o.wa) == np.sign(o.wb)) & (o[["wa", "wb"]].abs().min(axis=1) >= .03)].sort_values("wa")
print("勝率が両方の半分で 3% 以上、同じ向きにずれた組")
for r in k.itertuples(): print(f"  {r.f} {r.lo:.2f}〜{r.hi:.2f}: 前 {r.na}回 {50+100*r.wa:.0f}% 60分後{r.ca:+.1f} | 後 {r.nb}回 {50+100*r.wb:.0f}% 60分後{r.cb:+.1f}")
for f in ["types", "fresh", "t123", "h4_same", "d_same", "side"]:
    for v, g in d.groupby(f):
        a, b = g[g.half == "前"], g[g.half == "後"]
        if min(len(a), len(b)) >= 200 and np.sign(a.win.mean() - .5) == np.sign(b.win.mean() - .5) and min(abs(a.win.mean() - .5), abs(b.win.mean() - .5)) >= .03:
            print(f"  {f}={v}: 前 {len(a)}回 {a.win.mean():.0%} | 後 {len(b)}回 {b.win.mean():.0%}")
print("全体", f"{d.win.mean():.1%}", len(d))
