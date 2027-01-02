"""別ルート dride53(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
まだ絵も結果も見ていなかった 97 回で、dride52 で先に書いた 3 つの見立てを確かめる。境の数字は dride52 のまま。
絵 97 枚は結果を開く前に全部見て、入る・入らないを書いた(LOOKED_ALT.csv の dride53_blind)。実際の売り買いの差を引いた pips。"""
import sys, csv, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride53_blind")
T = B + "research_pdca/v9_maride/tables/"; k = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
r = pd.read_csv(T + "dride53_results.csv", comment="#"); s = pd.read_csv(T + "dride53_state97.csv", comment="#")
key = pd.read_csv(T + "dride53_key.csv", comment="#")
d = r.merge(s, on=k, suffixes=("", "_s")).merge(key, on=k, suffixes=("", "_k")); assert len(d) == 97
nm = [c for c in key.columns if c not in k][0]
L = {x["picture"].split("/")[-1][:-4]: x["enter"] for x in csv.DictReader(open(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv")) if x["count"] == "dride53_blind"}
d["eye"] = d[nm].map(L); assert d.eye.notna().all()
d["p"] = d.real_pips; d["year"] = pd.to_datetime(d.entry_utc).dt.year
def line(n, x): print(f"  {n}: {len(x)} 回 {(x.p>0).sum()} 勝 {(x.p<=0).sum()} 敗 {100*(x.p>0).mean() if len(x) else 0:.0f}% {x.p.sum():+.0f} pips(1 回 {x.p.mean() if len(x) else 0:+.1f})")
line("全部", d); [line(str(y), x) for y, x in d.groupby("year")]; [line("倍率 " + str(v), x) for v, x in d.groupby("rr_ok")]
print("(a) 4 時間足の傾き"); line("+4.5 より上", d[d.h4_sma20_slope_pips > 4.5]); line("それ以外", d[~(d.h4_sma20_slope_pips > 4.5)])
print("(b) 時刻 UTC"); line("16〜23 時", d[d.hour_utc > 16]); line("10〜16 時", d[(d.hour_utc > 9) & (d.hour_utc <= 16)]); line("0〜9 時", d[d.hour_utc <= 9])
m = (d.d3_pos > 0.249) & (d.d3_pos <= 0.523)
print("(c) 3 日の位置"); line("0.25〜0.52", d[m]); line("それ以外", d[~m])
g = (~(d.h4_sma20_slope_pips > 4.5)).astype(int) + (d.hour_utc > 16).astype(int) + m.astype(int)
print("3 つのうち良い方がいくつ"); [line(str(v), x) for v, x in d.groupby(g)]
print("目(結果を開く前)"); [line(v, x) for v, x in d.groupby("eye")]
for sd, x in d.groupby("side"): [line(sd + " " + v, y) for v, y in x.groupby("eye")]
print("理由"); print(d.reason.value_counts().to_string()); print("確かめが出た", (d.confirmed_03_30 == "yes").sum())
