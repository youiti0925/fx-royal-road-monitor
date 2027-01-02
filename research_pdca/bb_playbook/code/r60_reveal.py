"""ボリンジャー第 60 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
先を隠した絵 51 枚で「入る・入らない」を先に書き(LOOK_R60_BLIND_BY_DESIGNER.csv を先にコミット)、ここで結果を開く。0.5 pips 引く。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R60_BLIND_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r60_key.csv", comment="#"); E = pd.read_csv(T + "r59_entries.csv", comment="#")
assert len(L) == 51 and L.note.nunique() == 51 and all(os.path.exists(B + p) for p in L.picture)
d = L.merge(K, on="name").merge(E, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 51
d["p"] = (d.out_price - d.entry_price) * np.where(d.side == "buy", 1, -1) * 100 - 0.5; d["R"] = d.p / d.stop_pips
print("絵 51 枚のうち 51 枚を見て、先に書いた")
def line(x): return f"{len(x):3d} 回 {(x.p>0).sum():2d} 勝 {(x.p<=0).sum():2d} 敗 {100*(x.p>0).mean():3.0f}% {x.p.sum():+6.0f} pips {x.R.sum():+6.1f} 倍" if len(x) else "0 回"
ok = d[d.rr >= 2]
print("全部(2 倍に届く回)  :", line(ok)); print("入ると書いた回       :", line(ok[ok.enter == "yes"])); print("入らないと書いた回   :", line(ok[ok.enter == "no"]))
print(d[d.enter == "yes"][["name", "side", "entry_utc", "stop_pips", "reason", "p"]].round(1).to_string(index=False))
print("入らないと書いて勝った回:"); print(d[(d.enter == "no") & (d.p > 0)][["name", "side", "entry_utc", "stop_pips", "reason", "p"]].round(1).to_string(index=False))
