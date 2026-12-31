"""別ルート dride52(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
224 回を「入る前の状況」の列で分けて、元の形(合図ですぐ入って持つ)の結果と、「30 分以内に思った方へ 0.3 倍動いた回」の割合を並べる。
止める条件にはしない。後から分けた物で、別のデータでは確かめていない。入る所の絵は 224 回のうち 224 回開いてある。実際の売り買いの差を引いた pips。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride51_look")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
r = pd.read_csv(T + "dride51_timeexit.csv", comment="#"); r = r[(r.X == 0.3) & (r["T"] == 30)]
s = pd.read_csv(T + "dride52_state224.csv", comment="#"); d = r.merge(s, on=k, suffixes=("", "_s")); assert len(d) == 224
d["year"] = pd.to_datetime(d.entry_utc).dt.year; d["p"] = d.real_orig_pips; d["cf"] = d.confirmed == "yes"
def line(n, x): print(f"  {n}: {len(x)} 回 {(x.p>0).sum()} 勝 {(x.p<=0).sum()} 敗 {100*(x.p>0).mean() if len(x) else 0:.0f}% {x.p.sum():+.0f} pips / 確かめが出た {100*x.cf.mean() if len(x) else 0:.0f}% / 2022 年 {x[x.year==2022].p.sum():+.0f}・2023 年 {x[x.year==2023].p.sum():+.0f}")
line("全部", d)
num = [c for c in s.columns if c not in k + ["group"] and pd.api.types.is_numeric_dtype(s[c]) and not c.endswith("_signed_pips")]
print("列:", num)
for c in num:
    v = d[c].dropna()
    if v.nunique() < 4: continue
    print(c)
    for kk, x in d.groupby(pd.qcut(d[c], 3, duplicates="drop"), observed=True): line(str(kk), x)
for c in ("side", "group"):
    print(c); [line(str(v), x) for v, x in d.groupby(c)]
