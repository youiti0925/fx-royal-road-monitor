"""別ルート dride72(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride71 の 77 回(4 時間足も 60 分足も抜けの向き側、平均の傾きも同じ向き)を全部数える。
絵は 77 枚のうち 77 枚を開いた:48 回は dride71_blind、残りの買い 29 回は dride72_blind(どちらも結果を開く前に答えを書いて送ってある)。
入り方・損切りは dride60 と同じ。降り方を 4 通り並べる(a 2 倍で全部/c 半分を 1 倍で/d 120 分で儲かっていなければ降りる/e d に加えて 60 分の平均を割ったら降りる)。
流れの強さの列(入る前だけ)で分けて、勝った回と負けた回の入る前の状況を比べる。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride71_blind"); pic_first.require("dride72_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.concat([pd.read_csv(T + "dride71_key.csv", comment="#"), pd.read_csv(T + "dride72_key.csv", comment="#")])
s = pd.read_csv(T + "dride72_scenes.csv", comment="#"); r = pd.read_csv(T + "dride72_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"].isin(["dride71_blind", "dride72_blind"])].copy()
L["name"] = L.picture.str.extract(r"([NP]\d\d)\.png"); assert len(L) == 77
d = k.merge(L[["name", "count", "enter", "note"]], on="name").merge(s, on=["side", "in_utc"]).merge(r, on=["side", "in_utc"], suffixes=("", "_r"))
assert len(d) == 77 and d.a_pips.notna().all(), len(d)
old = pd.read_csv(T + "dride71_trades.csv", comment="#")[["name", "a_pips"]].rename(columns={"a_pips": "a71"})
m = d.merge(old, on="name"); assert len(m) == 48 and (m.a_pips - m.a71).abs().max() < 0.05, "a が dride71 と合わない"
d["yr"] = d.in_utc.str[:4]; d["half"] = d.yr + d.in_utc.str[5:7].astype(int).map(lambda x: "前" if x <= 6 else "後")
d["mom"] = d.a_mfe_over_R.map(lambda x: "2 倍に届いた" if x >= 2 else ("1〜2 倍進んで戻された" if x >= 1 else ("半分〜1 倍" if x >= 0.5 else "ほとんど進まず")))
def line(tt, x, c="a_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
print("=== 絵 77 枚のうち 77 枚を見た 77 回 ===")
for c, nm in [("a_pips", "a 2 倍で全部降りる"), ("c_pips", "c 半分を 1 倍で、残りは 2 倍"), ("d_pips", "d 120 分で儲かっていなければ降りる"), ("e_pips", "e d + 60 分の平均を割ったら降りる")]:
    print("---", nm, "---"); line(" 全部", d, c)
    for sd in ["BUY", "SELL"]: line("  " + sd, d[d.side == sd], c)
    for y in sorted(d.half.unique()): line("  " + y, d[d.half == y], c)
    print("  終わり方:", d[c[0] + "_reason"].value_counts().to_dict())
print("--- 先に書いた答え(a)---")
for en in ["yes", "no"]:
    line(" 入る=" + en, d[d.enter == en]); line("   買いだけ 入る=" + en, d[(d.enter == en) & (d.side == "BUY")])
line(" 新しく見た 29 回(買い)", d[d["count"] == "dride72_blind"])
for en in ["yes", "no"]: line("   29 回 入る=" + en, d[(d["count"] == "dride72_blind") & (d.enter == en)])
print("--- 負けの進み方(a)---"); print(d[d.a_pips <= 0].mom.value_counts().to_string())
print("--- 120 分の時点(a がまだ続いている回)---")
o = d[d.pips_at_120m.notna()]; print(f" 続いている {len(o)} 回。120 分で儲かっている {(o.pips_at_120m>0).sum()} 回")
line("  120 分で儲かっている回の a", o[o.pips_at_120m > 0]); line("  120 分で儲かっていない回の a", o[o.pips_at_120m <= 0]); line("  120 分より前に終わった回の a", d[d.pips_at_120m.isna()])
print("--- 流れの強さの列(入る前だけ。a)---")
b = d[d.side == "BUY"]
def split(col, x, cuts, lab):
    for lo, hi in cuts: line(f"  {lab} {lo}〜{hi}", x[(x[col] >= lo) & (x[col] < hi)])
print(" 買い 60 回:"); split("d_slope_pips", b, [(0, 30), (30, 60), (60, 1e9)], "日足平均の 5 日の傾き pips")
split("h4_run_over_atr", b, [(-1e9, 2), (2, 4), (4, 1e9)], "4 時間足 12 本の伸び÷ATR")
split("R_pips", b, [(0, 10), (10, 20), (20, 35), (35, 1e9)], "損切りの幅 pips")
line("  20 日の新高値が直近 3 日=1", b[b.d_new_ext == 1]); line("  =0", b[b.d_new_ext == 0])
print(" 全部 77 回:"); split("R_pips", d, [(0, 10), (10, 20), (20, 35), (35, 1e9)], "損切りの幅 pips")
print("--- 勝った回と負けた回の、入る前の状況のまん中の値(a、買い)---")
cols = ["R_pips", "rr", "d_slope_pips", "h4_run_pips", "h4_run_over_atr", "d_range20_pos"]
print(pd.DataFrame({"勝ち": b[b.a_pips > 0][cols].median(), "負け": b[b.a_pips <= 0][cols].median()}).round(2).to_string())
print("--- 1 回ずつ ---"); print(d.sort_values("in_utc")[["name", "side", "in_utc", "enter", "R_pips", "d_slope_pips", "h4_run_over_atr", "a_reason", "a_pips", "d_pips", "e_pips", "a_mfe_over_R", "pips_at_120m"]].to_string(index=False))
with open(T + "dride72_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride72 の 77 回の 1 回ずつ:先に書いた答えと見えた事、入る前の状況の列、降り方 4 通りの終わり方と pips、進み方。\n")
    d.sort_values("in_utc").to_csv(f, index=False)
