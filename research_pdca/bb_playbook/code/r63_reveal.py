"""ボリンジャー第 63 回(r62 と同じ決まりで、別の 35 回)(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入って 2 時間後までの絵で「持つ・降りる」を先に書き(先にコミット)、ここで結果を開く。0.5 pips 引く。
"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R63_BLIND_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r63_key.csv", comment="#"); P = pd.read_csv(T + "r61_path.csv", comment="#")
assert len(L) == 35 and L.note.nunique() == 35 and all(os.path.exists(B + p) for p in L.picture)
P["sg"] = np.where(P.side == "buy", 1, -1); P["hold"] = (P.out_price - P.entry_price) * P.sg * 100 - 0.5; P["ex"] = P.pl_120 - 0.5
P["rr"] = (P.target - P.entry_price) * P.sg * 100 / P.stop_pips
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 35
def line(p, r): return f"{len(p):3d} 回 {(p>0).sum():2d} 勝 {100*(p>0).mean():3.0f}% {p.sum():+6.0f} pips {(p/r).sum():+6.1f} 倍" if len(p) else "0 回"
print("絵 35 枚のうち 35 枚を見て、先に書いた")
h = d[d.call == "hold"]; e = d[d.call == "exit"]
print("持つと書いた回  : 最後まで持つ", line(h.hold, h.stop_pips), "| 2 時間で降りる", line(h.ex, h.stop_pips))
print("降りると書いた回: 最後まで持つ", line(e.hold, e.stop_pips), "| 2 時間で降りる", line(e.ex, e.stop_pips))
mine = pd.concat([h.hold, e.ex]); r = pd.concat([h.stop_pips, e.stop_pips])
print("私の答えどおり  :", line(mine, r)); print("全部持つ        :", line(d.hold, d.stop_pips)); print("全部降りる      :", line(d.ex, d.stop_pips))
print("降りると書いて、持てば勝った回:", ", ".join(f"{n}({p:+.0f})" for n, p in zip(e.name[e.hold > 0], e.hold[e.hold > 0])))
print("持つと書いて負けた回:", ", ".join(f"{n}({p:+.0f})" for n, p in zip(h.name[h.hold <= 0], h.hold[h.hold <= 0])))
print(d[["name","call","stop_pips","pl_120","hold"]].round(1).to_string(index=False))
