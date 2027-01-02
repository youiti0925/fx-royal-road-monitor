"""ボリンジャー第 69 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
入る所までの絵 48 枚に先に書いた答え(LOOK_R69_BLIND_BY_DESIGNER.csv)と結果(r68_all.csv)を合わせる。0.5 pips 引く。
元=動かさない / 120 分=2 時間後に負けていれば降りる・得していれば 60 分足の平均線で降りる。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"
L = pd.read_csv(T + "LOOK_R69_BLIND_BY_DESIGNER.csv", comment="#"); K = pd.read_csv(T + "r69_key.csv", comment="#")
P = pd.read_csv(T + "r68_all.csv", comment="#"); C = pd.read_csv(T + "r69_cols.csv", comment="#")
assert len(L) == 48 and L.note.nunique() == 48 and all(os.path.exists(B + p) for p in L.picture)
k = ["row", "N", "attempt", "side", "entry_utc"]
d = L.merge(K, on="name").merge(P, on=k).merge(C, on=k); assert len(d) == 48, len(d)
sg = np.where(d.side == "buy", 1, -1)
d["元"] = (d.out_price - d.entry_price) * sg * 100 - 0.5; d["120 分"] = (d.d120_out_price - d.entry_price) * sg * 100 - 0.5
d["伸びた先"] = np.where(d.ext_ratio >= 1, "損切り幅より伸びた", "伸びていない")
def show(t, g):
    for nm in ("元", "120 分"):
        p = g[nm]; print(f"  {t} / {nm}: {len(g)} 回 {(p>0).sum()} 勝 {(p<=0).sum()} 敗 {100*(p>0).mean() if len(g) else 0:.0f}% {p.sum():+.0f} pips({(p/g.stop_pips).sum():+.1f} 倍)")
print("絵 48 枚のうち 48 枚を見て先に答えを書いた"); show("全部", d)
for col, ttl in (("enter", "私の答え"), ("flow", "私が見た流れ"), ("turn", "私が見た反転の形"), ("sma_side", "プログラム:平均線の側(1=流れの側)"), ("sma_slope", "プログラム:平均線の向き(1=同じ向き)"), ("伸びた先", "プログラム:入る前 30 分の伸び")):
    print(ttl)
    for v, g in d.groupby(col): show(str(v), g)
print(d[["name", "enter", "flow", "turn", "sma_side", "sma_slope", "ext_ratio", "stop_pips", "元", "120 分"]].round(1).to_string(index=False))
