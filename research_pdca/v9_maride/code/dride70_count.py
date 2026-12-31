"""別ルート dride70(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride60 の入り方から「4 時間平均への押し」を外した、前に見ていない場面。絵にした 48 回だけを数える
(48 枚は全部開いて、結果を開く前に入る・入らないを LOOKED_ALT.csv に書いて送ってある)。
絵にしていない 62 回は数えない。分け目は dride69 で先に決めた値のまま(結果を見て動かさない)。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride70_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride70_key.csv", comment="#"); s = pd.read_csv(T + "dride70_scenes.csv", comment="#"); r = pd.read_csv(T + "dride70_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride70_blind"].copy()
L["name"] = L.picture.str.extract(r"(M\d\d)\.png"); assert len(L) == 48
d = k.merge(L[["name", "enter", "note"]], on="name").merge(s, on=["side", "in_utc"]).merge(r, on=["side", "in_utc"])
assert len(d) == 48 and (d.state == "ok").all() and d.pips.notna().all(), len(d)
d["mom"] = d.mfe_over_R.map(lambda x: "2 倍以上進んだ" if x >= 2 else ("1〜2 倍進んで戻された" if x >= 1 else ("半分〜1 倍" if x >= 0.5 else "ほとんど進まず")))
def line(tt, x):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x.pips > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x.pips.sum():+.0f} pips(大きい 3 回を抜くと {x.pips.sum()-x.pips.nlargest(3).sum():+.0f})")
print("--- 絵 48 枚のうち 48 枚を見た 48 回(絵にしていない 62 回は数えていない)---"); line("全部", d)
for en in ["yes", "no"]: line(" 先に書いた答え 入る=" + en, d[d.enter == en])
for sd in ["BUY", "SELL"]: line(" " + sd, d[d.side == sd])
print("--- 終わり方 ---"); print(d.reason.value_counts().to_string())
print("--- 負けの進み方 ---"); print(d[d.pips <= 0].mom.value_counts().to_string())
print("--- dride69 で先に決めた分け目 ---")
S = [("4 時間足が平均より抜けの向き側 h4_side=1", d.h4_side == 1), ("底固め 7 時間以上 base_hours>=7", d.base_hours >= 7),
     ("箱が狭い box_range_atr<1.57", d.box_range_atr < 1.57), ("20 日の幅の上 2 割より手前 range_pos<0.783", d.range_pos < 0.783)]
for nm, m in S: line(" ○ " + nm, d[m]); line(" × " + nm, d[~m])
print("--- 損切りの幅 ---")
line(" 10 pips 未満", d[d.R_pips < 10]); line(" 10〜30", d[(d.R_pips >= 10) & (d.R_pips < 30)]); line(" 30 以上", d[d.R_pips >= 30])
line(" 利確が損切りの 10 倍以上", d[d.rr >= 10]); line(" 10 倍未満", d[d.rr < 10])
print("--- 勝った回 ---"); print(d[d.pips > 0][["name", "side", "enter", "R_pips", "rr", "reason", "pips"]].to_string(index=False))
with open(T + "dride70_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride70 の絵にした 48 回の 1 回ずつ:入る前の答えと見えた事、入る前の状況の列、終わり方、pips、進み方。\n")
    d.drop(columns=["state"]).to_csv(f, index=False)
