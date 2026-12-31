"""別ルート dride64(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride60 の入り方はそのまま、降り方だけ 4 通り(A 元のまま / B 2 倍の後 60 分平均割れ / C 3 倍の後 60 分平均割れ / D 2 倍の後 5 分平均割れ)。
絵(H01〜H24)を全部開いた 24 回だけを数える。降り方の印を描いていない 67 回は数えない・出さない。
降り方の案は結果が見える絵を見てから決めた(後から見た感想)。試験ではない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride64_exit")
T = B + "research_pdca/v9_maride/tables/"
c = pd.read_csv(T + "dride64_cols.csv", comment="#"); c = c[c.name.str.match(r"^B\d\d$")].copy(); assert len(c) == 24
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride64_exit"].copy()
L["name"] = "B" + L.picture.str[-6:-4]; c = c.merge(L[["name", "enter", "note"]], on="name"); assert len(c) == 24
def line(t, d, p):
    n = len(d); w = (d[p] > 0).sum()
    print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {d[p].sum():+.0f} pips(大きい 3 回を抜くと {d[p].sum()-d[p].nlargest(3).sum():+.0f})")
print("--- 絵 24 枚のうち 24 枚を見た 24 回。降り方 4 通り ---")
for v, t in [("A", "A 元のまま"), ("B", "B 2 倍の後 60 分平均割れ"), ("C", "C 3 倍の後 60 分平均割れ"), ("D", "D 2 倍の後 5 分平均割れ")]:
    line(t, c, v + "_pips")
    for sd in ["BUY", "SELL"]: line("   " + sd, c[c.side == sd], v + "_pips")
print("--- 60 分平均の傾き(入る時)で分けて、A ---")
for s in ["agree", "against"]: line(" 60 分の傾き " + s, c[c.h1_slope == s], "A_pips")
print("--- 後から見た感想の「入る」で分けて、A と B ---")
for e in ["yes", "no"]:
    line(" 入る=" + e + " A", c[c.enter == e], "A_pips"); line(" 入る=" + e + " B", c[c.enter == e], "B_pips")
c["changed"] = (c.A_pips != c.B_pips) | (c.A_pips != c.C_pips) | (c.A_pips != c.D_pips)
print("降り方で結果が変わった回:", int(c.changed.sum()), "/ 24")
o = c[["name", "side", "in_utc", "R_pips", "m5_slope", "h1_slope", "h1_price_side", "enter", "note", "A_reason", "A_pips", "B_reason", "B_pips", "C_reason", "C_pips", "D_reason", "D_pips"]]
with open(T + "dride64_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride64 降り方 4 通り、絵を見た 24 回。enter・note は結果が見える絵で書いた(後から見た感想)。\n"); o.to_csv(f, index=False)
for _, x in c.iterrows(): print(x["name"], x.side, x.enter, x.h1_slope, f"A{x.A_pips:+.1f} B{x.B_pips:+.1f} C{x.C_pips:+.1f} D{x.D_pips:+.1f}")
