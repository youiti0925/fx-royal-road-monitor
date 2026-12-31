"""別ルート dride44(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
横ばいの端で反転を確かめて入る形の、幅が大きい組(損切り約 12 pips)。絵 48 枚を先に答えてから開く。
本当の売り買いの値段の差を引いた数字(real_*)で数える。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride44_blind"); pic_first.require("dride45_blind")
A = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = A[A["count"].isin(["dride44_blind", "dride45_blind"])].copy(); L["name"] = L.picture.str[-7:-4]
k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
d = L.merge(pd.concat([pd.read_csv(T + "dride44_key.csv", comment="#"), pd.read_csv(T + "dride45_key.csv", comment="#")]), on="name").merge(pd.read_csv(T + "dride44_exits.csv", comment="#"), on=k, suffixes=("", "_e")); assert len(d) == 128, len(d)
sg = np.where(d.side == "BUY", 1, -1); d["差なし"] = (d.orig_out_price - d.entry_price) * sg * 100; d["半分ずつ"] = (d.real_h1_a_pips + d.real_h1_b_pips) / 2
def line(t, x, c): p = x[c]; print(f"  {t}: {len(x)} 回 {(p>0.05).sum()} 勝 {(p<=0.05).sum()} 敗 {100*(p>0.05).mean() if len(x) else 0:.0f}% {p.sum():+.0f} pips({(p/x.stop_pips).sum():+.1f} 倍)")
print("128 回の絵を 128 枚とも先に答えた(dride44 の 48 + dride45 の 80)")
thin = d.hour_utc.isin([21, 22])
for c, nm in (("差なし", "差を払わない(参考)"), ("real_orig_pips", "本当の差で、元の降り方"), ("real_x1_pips", "1 倍で全部降りる"), ("半分ずつ", "半分 1 倍・半分建値"), ("real_t5_pips", "5 分足の山谷へ追う"), ("real_q30_pips", "30 分で降りる")):
    print(nm); line("全部", d, c); line("私が「入る」", d[d.enter == "yes"], c); line("私が「入らない」", d[d.enter == "no"], c); line("UTC 21〜22 時台を除く", d[~thin], c)
print("元の降り方の出口:", d.orig_reason.value_counts().to_dict() if "orig_reason" in d else [c for c in d.columns if "reason" in c])
for g, x in d.groupby(d["count"]): line(g + " 元", x, "real_orig_pips"); line(g + " 1 倍", x, "real_x1_pips")
for g, x in d.groupby("side"): line(g + " 元", x, "real_orig_pips"); line(g + " 1 倍", x, "real_x1_pips")
for g, x in d.groupby(pd.to_datetime(d.entry_utc).dt.year): line(str(g) + " 年 元", x, "real_orig_pips"); line(str(g) + " 年 1 倍", x, "real_x1_pips")
