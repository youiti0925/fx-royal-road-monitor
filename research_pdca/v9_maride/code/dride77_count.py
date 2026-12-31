"""別ルート dride77(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride72/74 と同じ 77 場面・同じ入り方。入った後の 1 分足で「すぐ降りる」形を列で並べる:
a = 元のまま / e5 = 5 分後に 3 pips より逆なら降りる / e15 = 15 分後に少しでも逆なら降りる。
w5(5 分待って入る)は、損切りと利確を動かさない決まりにしたので 2 倍に足りず 77 回とも入れない。数えない(設計の間違い。私)。
絵を開いた回だけ数える。先に書いた「持つ・降りる」(15 分後までの絵で書いた)も並べる。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride77_blind")
T = B + "research_pdca/v9_maride/tables/"
r = pd.read_csv(T + "dride77_result.csv", comment="#"); k = pd.read_csv(T + "dride77_key.csv", comment="#")
k.columns = k.columns.str.strip()
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride77_blind"].copy()
L["name"] = L.picture.str.extract(r"(T\d\d)\.png")
print("result 列:", list(r.columns)); print("key 列:", list(k.columns))
assert len(r) == 77
d = r.merge(k.merge(L[["name", "enter", "note"]], on="name"), on=["side", "in_utc"], how="left")
seen = d[d.name.notna()].copy(); assert len(seen) == len(L)
print(f"77 場面のうち、絵を開いた {len(seen)} 回だけ数える(開いていない {77-len(seen)} 回は数えない)")
def line(tt, x, c):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
for c, tt in [("a_pips", "a 元のまま"), ("e5_pips", "e5 5分後に3pipsより逆なら降りる"), ("e15_pips", "e15 15分後に逆なら降りる")]:
    line(tt, seen, c)
print("--- 先に書いた答え(15 分後までの絵で)---")
for en in ["yes", "no"]:
    x = seen[seen.enter == en]
    for c in ["a_pips", "e5_pips", "e15_pips"]: line(f" 持つ={en} {c}", x, c)
seen["mix_pips"] = seen.a_pips.where(seen.enter == "yes", seen.e15_pips)
line("目で「持つ」は a、「降りる」は e15", seen, "mix_pips")
print("--- 終わり方 ---")
for c in ["a_reason", "e5_reason", "e15_reason"]: print(" ", c, seen[c].value_counts().to_dict())
seen.to_csv(T + "dride77_trades.csv", index=False)
