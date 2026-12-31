"""別ルート dride71(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride70 の場面のうち、まだ絵にしていなかった回から「4 時間足も 60 分足も抜けの向き側で、平均の傾きも同じ向き」の 77 回。
絵にした 48 回だけを数える(48 枚は全部開き、結果を開く前に入る・入らないを LOOKED_ALT.csv に書いて送ってある)。
入り方・損切りは dride60 と同じ。降り方は損切りの幅の 2 倍で全部降りる(t2)。絵にしていない 29 回は数えない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride71_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride71_key.csv", comment="#"); s = pd.read_csv(T + "dride71_scenes.csv", comment="#"); r = pd.read_csv(T + "dride71_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride71_blind"].copy()
L["name"] = L.picture.str.extract(r"(N\d\d)\.png"); assert len(L) == 48
d = k.merge(L[["name", "enter", "note"]], on="name").merge(s, on=["side", "in_utc"]).merge(r, on=["side", "in_utc"])
assert len(d) == 48 and d.a_pips.notna().all(), len(d)
d["pips"] = d.a_pips
d["mom"] = d.a_mfe_over_R.map(lambda x: "2 倍に届いた" if x >= 2 else ("1〜2 倍進んで戻された" if x >= 1 else ("半分〜1 倍" if x >= 0.5 else "ほとんど進まず")))
def line(tt, x):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x.pips > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x.pips.sum():+.0f} pips")
print("--- 絵 48 枚のうち 48 枚を見た 48 回(絵にしていない 29 回は数えていない)。2 倍で全部降りる ---"); line("全部", d)
for en in ["yes", "no"]: line(" 先に書いた答え 入る=" + en, d[d.enter == en])
for sd in ["BUY", "SELL"]:
    line(" " + sd, d[d.side == sd])
    for en in ["yes", "no"]: line(f"    {sd} 入る={en}", d[(d.side == sd) & (d.enter == en)])
print("--- 終わり方 ---"); print(d.a_reason.value_counts().to_string())
print("--- 負けの進み方 ---"); print(d[d.pips <= 0].mom.value_counts().to_string())
print("--- 1 倍に届いた回 ---"); print(f" 全部 {(d.a_mfe_over_R>=1).sum()}/48、入る {(d[d.enter=='yes'].a_mfe_over_R>=1).sum()}/{(d.enter=='yes').sum()}、入らない {(d[d.enter=='no'].a_mfe_over_R>=1).sum()}/{(d.enter=='no').sum()}")
print("--- 損切りの幅 ---")
line(" 15 pips 未満", d[d.R_pips < 15]); line(" 15〜30", d[(d.R_pips >= 15) & (d.R_pips < 30)]); line(" 30 以上", d[d.R_pips >= 30])
print("--- 遠い利確(4 時間足 30 本の端)が入る値段の手前=もう高値・安値を越えている ---")
line(" 越えている・1 倍未満(rr<1)", d[d.rr < 1]); line(" 1 倍以上残っている", d[d.rr >= 1])
print("--- 1 回ずつ ---"); print(d[["name", "side", "enter", "R_pips", "rr", "a_reason", "a_pips", "a_mfe_over_R", "mae_over_R", "min_to_1R"]].to_string(index=False))
with open(T + "dride71_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride71 の絵にした 48 回の 1 回ずつ:入る前の答えと見えた事、入る前の状況の列、2 倍で降りる形の終わり方、pips、進み方。\n")
    d.to_csv(f, index=False)
