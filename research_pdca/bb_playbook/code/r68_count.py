"""ボリンジャー第 68 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入り全部(2 時間たつ前に切られた回も入れる)のうち、絵を開いた 48 回だけを数える(LOOK_R68_AFTER_BY_DESIGNER.csv。結果が見える絵)。0.5 pips 引く。
元 / 120 分(2 時間後に負けていれば降りる・得していれば 60 分足の平均線で降りる)/ 60 分(同じ事を 60 分後に)/ 平均線だけ / 半分ずつ(半分は 120 分の形、半分は元)。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R68_AFTER_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r68_key.csv", comment="#"); P = pd.read_csv(T + "r68_all.csv", comment="#")
assert len(L) == 48 and L.note.nunique() == 48 and all(os.path.exists(B + p) for p in L.picture)
d = L.merge(K, on="name").merge(P, on=["row", "N", "attempt", "side", "entry_utc"]); assert len(d) == 48, len(d)
sg = np.where(d.side == "buy", 1, -1); pp = lambda c: (d[c] - d.entry_price) * sg * 100 - 0.5
d["元"], d["120 分"], d["60 分"], d["平均線だけ"] = pp("out_price"), pp("d120_out_price"), pp("d60_out_price"), pp("d0_out_price")
d["半分ずつ"] = (pp("half_a_out_price") + pp("half_b_out_price")) / 2
print("絵 48 枚のうち 48 枚を見た(結果が見える絵)。2 時間後まで残った回:", int(d.alive_120.sum()))
for nm in ("元", "120 分", "60 分", "平均線だけ", "半分ずつ"):
    p = d[nm]; print(f"{nm}: 48 回 {(p>0).sum()} 勝 {(p<=0).sum()} 敗 {100*(p>0).mean():.0f}% {p.sum():+.0f} pips({(p/d.stop_pips).sum():+.1f} 倍) 一番大きい負け {p.min():.0f} 一番大きい勝ち {p.max():.0f} 負けの真ん中 {p[p<=0].median():.1f}")
print(d[["name", "stop_pips", "pl_60", "pl_120", "元", "120 分", "60 分", "平均線だけ", "半分ずつ"]].round(1).to_string(index=False))
