"""ボリンジャー第 71 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入り 152 回の全部(絵は 152 回のうち 152 回開いた:W 48 は結果つき、X・Y・Z の 104 は入る所までで先に答え)。
「5 分足に反転の形」を機械の列 4 通り(r71_turn.csv)で分けて数える。0.5 pips 引く。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
P = pd.read_csv(T + "r68_all.csv", comment="#"); C = pd.read_csv(T + "r71_turn.csv", comment="#")
seen = []
for lk, ky in (("LOOK_R68_AFTER_BY_DESIGNER", "r68_key"), ("LOOK_R69_BLIND_BY_DESIGNER", "r69_key"), ("LOOK_R70_BLIND_BY_DESIGNER", "r70_key"), ("LOOK_R71_BY_DESIGNER", "r71_key")):
    L = pd.read_csv(T + lk + ".csv", comment="#"); assert all(os.path.exists(B + p) for p in L.picture)
    m = L.merge(pd.read_csv(T + ky + ".csv", comment="#"), on="name"); m["組"] = lk[5:8]; seen.append(m[k + ["組"] + [c for c in ("enter", "turn") if c in m]])
S = pd.concat(seen); d = S.merge(P, on=k).merge(C, on=k); assert len(d) == 152 and len(P) == 152, len(d)
sg = np.where(d.side == "buy", 1, -1); d["元"] = (d.out_price - d.entry_price) * sg * 100 - 0.5; d["120 分"] = (d.d120_out_price - d.entry_price) * sg * 100 - 0.5
def show(t, g):
    s = f"  {t}: {len(g)} 回"
    for nm in ("元", "120 分"): p = g[nm]; s += f" / {nm} {(p>0).sum()} 勝 {100*(p>0).mean() if len(g) else 0:.0f}% {p.sum():+.0f} pips({(p/g.stop_pips).sum():+.1f} 倍)"
    print(s)
print("絵 152 回のうち 152 回を開いた"); show("全部", d)
for c in ("turn_a", "turn_b", "turn_c", "turn_d"):
    print(c)
    for v, g in d.groupby(d[c].astype(str)): show(v, g)
b = d[d.組.isin(["R69", "R70", "R71"]) & d.turn.isin(["yes", "no"])]; print("私の目(先に答えた 104 回)")
for v, g in b.groupby("turn"): show("反転の形 " + v, g)
for v, g in b.groupby("enter"): show("入る " + v, g)
print("turn_b を組ごとに(同じ向きか)")
for (o, v), g in d.groupby(["組", d.turn_b.astype(str)]): show(o + " " + v, g)
