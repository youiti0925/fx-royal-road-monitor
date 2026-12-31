"""別ルート dride43(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride41・dride42 で絵を全部開いた 96 回を、本当の売り買いの値段の差(買いは売り値で入る)で数え直す。入り方は同じ。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/v9_maride/tables/"
sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride41_blind"); pic_first.require("dride42_blind")
A = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); S = pd.read_csv(T + "dride43_spread.csv", comment="#")
k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]; k2 = ["side", "entry_utc", "stop_price"]
P = pd.read_csv(T + "dride41_entries.csv", comment="#")[k + ["stop_price"]].drop_duplicates(k); out = []
for nm in ("dride41", "dride42"):
    L = A[A["count"] == nm + "_blind"].copy(); L["name"] = L.picture.str[-7:-4]
    d = L.merge(pd.read_csv(T + nm + "_key.csv", comment="#"), on="name").merge(P, on=k)[["name", "enter"] + k2].merge(S, on=k2); assert len(d) == 48; out.append(d)
d = pd.concat(out); sg = np.where(d.side == "BUY", 1, -1); d["元(差なし)"] = (d.orig_out_price - d.entry_price) * sg * 100
d["半分ずつ"] = (d.real_h1_a_pips + d.real_h1_b_pips) / 2
def line(t, x, c): p = x[c]; print(f"  {t}: {len(x)} 回 {(p>0.05).sum()} 勝 {(p<=0.05).sum()} 敗 {100*(p>0.05).mean() if len(x) else 0:.0f}% {p.sum():+.0f} pips")
print("絵 96 枚のうち 96 枚を見た回だけ。値段の差の真ん中", d.entry_spread_pips.median(), "最大", d.entry_spread_pips.max())
thin = d.hour_utc.isin([21, 22])
for c, nm in (("元(差なし)", "差を払わない(前の数え方)"), ("real_orig_pips", "本当の差で、元の降り方"), ("real_x1_pips", "本当の差で、1 倍で全部降りる"), ("半分ずつ", "本当の差で、半分 1 倍・半分建値"), ("real_t5_pips", "本当の差で、5 分足の山谷へ追う"), ("real_q30_pips", "本当の差で、30 分で降りる")):
    print(nm); line("全部", d, c); line("UTC 21〜22 時台", d[thin], c); line("それ以外", d[~thin], c); line("私が「入る」", d[d.enter == "yes"], c); line("私が「入らない」", d[d.enter == "no"], c)
