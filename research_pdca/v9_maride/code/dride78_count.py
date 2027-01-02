"""別ルート dride78(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
同じ合図で、元の入る時刻の 15 分後に、th pips 以上進んでいたらそこで入る(th = 0 / 3 / 5 の列)。
損切り s1 = その 15 分の 5 分足 3 本の端 / s2 = 元の損切り。利確は損切りの 2 倍。
A 組 = 日足の向きが合う 77 場面(T)。B 組 = 日足の向きが合わない場面(U)。
絵 60 枚(入る時まで)を全部開いて先に書いた「入る・入らない」も並べる。A 組は前に 15 分後の絵を見たので半分しか目隠しでない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride78_blind")
T = B + "research_pdca/v9_maride/tables/"
r = pd.read_csv(T + "dride78_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride78_blind"].copy()
L["name"] = L.picture.str.extract(r"([TU]\d\d)\.png")
d = r.merge(L[["name", "enter", "note"]], on="name", how="left")
print(f"場面 {len(r)}(A {int((r.with_daily==1).sum())}・B {int((r.with_daily==0).sum())})。絵を開いた {int(d.enter.notna().sum())} 枚")
def line(tt, x, c):
    x = x[x[c].notna()]; n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
for th in ["th0", "th3", "th5"]:
    for s in ["s1", "s2"]:
        c = f"{th}_{s}_pips"; print(f"--- {th} {s} ---  入らなかった理由:", d[d[c].isna()][f"{th}_{s}_reason"].value_counts().to_dict())
        line(" 全部", d, c); line(" A 組(日足合う)", d[d.with_daily == 1], c); line(" B 組(日足合わない)", d[d.with_daily == 0], c)
        if th == "th0":
            for g, gn in [(1, "A"), (0, "B")]:
                for en in ["yes", "no"]:
                    line(f"  {gn} 組 目で入る={en}", d[(d.with_daily == g) & (d.enter == en)], c)
            line("  目で入る=yes 全部", d[d.enter == "yes"], c); line("  目で入る=no 全部", d[d.enter == "no"], c)
print("--- 終わり方(th0 s1)---", d.th0_s1_reason.value_counts().to_dict())
d.to_csv(T + "dride78_trades.csv", index=False)
