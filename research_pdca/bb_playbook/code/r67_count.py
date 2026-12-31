"""ボリンジャー第 67 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
2 時間後に得している入りのうち、絵を開いた 32 回だけを数える(LOOK_R67_AFTER_BY_DESIGNER.csv。結果が見える絵)。0.5 pips 引く。
元=損切りを動かさない / A=損切りを入った値段へ / B=5 分足の押しへ追う / C=得の半分を守る / D=60 分足の平均の向こうで降りる。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R67_AFTER_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r67_key.csv", comment="#"); P = pd.read_csv(T + "r67_protect.csv", comment="#")
assert len(L) == 32 and L.note.nunique() == 32 and all(os.path.exists(B + p) for p in L.picture)
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 32, len(d)
sg = np.where(d.side == "buy", 1, -1); print("絵 32 枚のうち 32 枚を見た(結果が見える絵)")
for nm, c in (("元", "out_price"), ("A 入った値段へ", "be_out_price"), ("B 5 分足の押しへ", "sw_out_price"), ("C 得の半分", "half_out_price"), ("D 60 分足の平均", "sma_out_price")):
    p = (d[c] - d.entry_price) * sg * 100 - 0.5; d[nm] = p
    print(f"{nm}: 32 回 {(p>0).sum()} 勝 {100*(p>0).mean():.0f}% {p.sum():+.0f} pips({(p/d.stop_pips).sum():+.1f} 倍) 一番大きい負け {p.min():.0f} 一番大きい勝ち {p.max():.0f}")
print(d[["name", "stop_pips", "pl_120", "元", "A 入った値段へ", "B 5 分足の押しへ", "C 得の半分", "D 60 分足の平均"]].round(1).to_string(index=False))
