"""ボリンジャー第 72 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入り 152 回(絵は 152 回のうち 152 回開いた。r72 の 48 枚は入った後まで描いた絵=後から見た感想)。
「勢いが無い時に早く降りる」決まりを、入った後の表(r72_after.csv)で数える。0.5 pips 引く。
降りる値段は T 分の 1 分足の終値(表の close_T × 損切り幅)。T より前に元の出口が来た回は元のまま。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
P = pd.read_csv(T + "r68_all.csv", comment="#"); A = pd.read_csv(T + "r72_after.csv", comment="#"); C = pd.read_csv(T + "r71_turn.csv", comment="#")
L = pd.read_csv(T + "LOOK_R72_BY_DESIGNER.csv", comment="#"); assert len(L) == 48 and all(os.path.exists(B + p) for p in L.picture) and L.note.nunique() == 48
d = P.merge(A, on=k).merge(C, on=k); assert len(d) == 152
sg = np.where(d.side == "buy", 1, -1); d["元"] = (d.out_price - d.entry_price) * sg * 100 - 0.5
mins = (pd.to_datetime(d.out_utc) - pd.to_datetime(d.entry_utc)).dt.total_seconds() / 60
def rule(t, cond):
    alive = mins >= t; ex = alive & cond; return np.where(ex, d[f"close_{t}"] * d.stop_pips - 0.5, d["元"]), int(ex.sum())
def line(name, p, g=None, n=None):
    m = np.ones(len(d), bool) if g is None else g; q = pd.Series(p)[m]; s = d.stop_pips[m]
    print(f"  {name}: {m.sum()} 回 {(q>0).sum()} 勝 {(q<=0).sum()} 敗 {100*(q>0).mean():.0f}% {q.sum():+.0f} pips({(q/s).sum():+.1f} 倍)" + (f" 早く降りた {n} 回" if n is not None else ""))
ta = (d.turn_a.astype(str).str.lower().isin(["yes", "true", "1"])).values
R = {"元の降り方": (d["元"].values, None)}
for t in (15, 30, 60):
    R[f"{t} 分で負けていたら降りる"] = rule(t, d[f"close_{t}"] <= 0)
    R[f"{t} 分で +0.5 倍に届いていなければ降りる"] = rule(t, d[f"close_{t}"] < 0.5)
    R[f"{t} 分で +1 倍に届いていなければ降りる"] = rule(t, d[f"close_{t}"] < 1)
R["30 分で新しい高値・安値が無ければ降りる"] = rule(30, d.new_extreme_30.astype(str).str.lower().isin(["no", "false", "0"]))
R["60 分で 5 分足の切り上げ(切り下げ)が無ければ降りる"] = rule(60, d.first_5m_swing_ok.astype(str).str.lower().isin(["no", "false", "0"]))
print("絵 152 回のうち 152 回を開いた。全部 152 回"); [line(n, p, None, c) for n, (p, c) in R.items()]
print("5 分足に反転の形(turn_a)がある 109 回だけ"); [line(n, p, ta, None) for n, (p, c) in R.items()]
print("入った後の 15・30 分の位置と、元の降り方の結果(全部 152 回)")
for t in (15, 30):
    for lab, m in (("負けている", d[f"close_{t}"] <= 0), ("0〜+1 倍", (d[f"close_{t}"] > 0) & (d[f"close_{t}"] < 1)), ("+1 倍以上", d[f"close_{t}"] >= 1)): line(f"{t} 分で{lab}", d["元"].values, m.values)
m = L.merge(pd.read_csv(T + "r72_key.csv", comment="#"), on="name").merge(d, on=k); print("私の目(後から見た感想。48 枚)")
for v, g in m.groupby("early"): print(f"  勢い {v}: {len(g)} 回 {(g['元']>0).sum()} 勝 {g['元'].sum():+.0f} pips")
