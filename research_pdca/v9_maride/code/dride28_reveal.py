"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride28:dride27 で出た差「損切りの幅が、60 分足 1 本の平均の値幅(直前 14 本)より広いと得が多い」を、別の回で確かめる。
先に書く見込み(数える前):損切りの幅 ÷ 60 分足の平均の値幅 が 1.33 以上(atr60_R <= 0.75)の回は、それ未満の回より得の割合が高い。
 確かめる回:遠い損切りで 1 回だけ入る形(入り直し無し)の全場面。dride27 で使っていない「元の損切り 30 未満」の場面を分けて出す。
絵:これらの場面の絵は dride21〜24 で見た(LOOKED_ALT の dride23_27・dride24_39)。60 分足の値幅そのものを絵に描いて見てはいない。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride24_39"); pic_first.require("dride23_27")
ALT = "bb" not in sys.argv; V = R + ("research_pdca/v9_maride/tables/" if ALT else "research_pdca/bb_playbook/tables/")
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].set_index("t").sort_index()
h = m1.resample("60min", label="left", closed="left").agg({"BidHigh": "max", "BidLow": "min"}).dropna(); rng = (h.BidHigh - h.BidLow).rolling(14).mean(); ends = h.index.values + np.timedelta64(60, "m")
def atr60(t): j = np.searchsorted(ends, np.datetime64(pd.Timestamp(t)), side="right") - 1; return rng.values[j] * 100
if ALT:
    d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); S, cost = "C", 0.0
    d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2) & d.N.isin([8, 12])].sort_values(["row", "N"]).groupby("row").head(1); cut = 30
else:
    d = pd.concat([pd.read_csv(V + "r33_late.csv", comment="#"), pd.read_csv(V + "r35_late.csv", comment="#")]); S, cost = "A", 0.5
    d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].sort_values(["row", "N"]).groupby("row").head(1); cut = 40
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["sp"] = d["stop_pips_" + S]; d["p"] = (d["out_price_" + S] - d.late_price) * d.sg * 100 - cost
d["a60"] = [atr60(t) for t in d.late_utc]; d["k"] = d.a60 / d.sp; d["w"] = d.p > 0; d["u"] = d.p / d.sp
d["h"] = pd.to_datetime(d.late_utc).map(lambda t: 0 if t < pd.Timestamp("2022-08-01") else 1 if t < pd.Timestamp("2023-02-01") else 2 if t < pd.Timestamp("2023-08-01") else 3)
def line(z, t): print(f"  {t}: {len(z):>3} 回 得 {z.w.mean() if len(z) else 0:>4.0%} {z.p.sum():>+6.0f} pips 金額をそろえて {z.u.sum():>+6.1f} 倍 損切りのまん中 {z.sp.median() if len(z) else 0:.0f}")
for t, z in ((f"全部の場面", d), (f"元の損切り {cut} 未満(dride27・r52 で使っていない場面)", d[d.sp < cut]), (f"元の損切り {cut} 以上", d[d.sp >= cut])):
    print(t); line(z[z.k <= 0.75], "損切りが 60 分足の 1.33 倍以上"); line(z[(z.k > 0.75) & (z.k <= 1.0)], "1〜1.33 倍              "); line(z[z.k > 1.0], "60 分足 1 本より狭い     ")
print("半年ごと(全部の場面)得の割合:1.33 倍以上 / それ未満"); print("  " + " | ".join(f"{(z[z.k <= 0.75].w.mean() if (z.k <= 0.75).any() else 0):.0%}({(z.k <= 0.75).sum()}) / {(z[z.k > 0.75].w.mean() if (z.k > 0.75).any() else 0):.0%}({(z.k > 0.75).sum()})" for _, z in d.groupby("h")))
d["q"] = pd.qcut(d.k, 4, labels=False)
for q, z in d.groupby("q"): line(z, f"4 つ分け {q}(60 分足÷損切り {z.k.min():.2f}〜{z.k.max():.2f})")
