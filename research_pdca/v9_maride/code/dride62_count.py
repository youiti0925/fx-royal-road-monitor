"""別ルート dride62(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride60 の 91 場面で、抜けた足で入らず「横ばいの端から離れた後、端まで戻って確かめてから入る」形。
絵(F01〜F24)を全部開いて先に答えた 24 回(left_first=1)だけを数える。絵を見ていない 53 回(left_first=0)は数えない・出さない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride62_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride62c_key.csv", comment="#"); assert len(k) == 24
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride62_blind"].copy()
L["name"] = L.picture.str[-7:-4]; k = k.merge(L[["name", "enter", "note"]], on="name"); assert len(k) == 24
s = pd.read_csv(T + "dride62b_scenes.csv", comment="#"); s = s[(s.state == "入る") & (s.left_first == 1)]
r = pd.read_csv(T + "dride62c_result.csv", comment="#")
b = k.merge(s, on=["side", "in_utc_new"]).merge(r, on=["side", "in_utc_new"]); assert len(b) == 24
o60 = pd.read_csv(T + "dride61_trades.csv", comment="#")[["side", "in_utc", "pips", "reason"]].rename(columns={"pips": "pips_old", "reason": "reason_old"})
b = b.merge(o60, on=["side", "in_utc"], how="left")
R = "R_pips_new"
def line(t, d, p="pips", rc=R):
    d = d[d[p].notna()]; n = len(d)
    if n == 0: print(t, "0 回"); return
    w = (d[p] > 0).sum()
    print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {d[p].sum():+.0f} pips(大きい 3 回を抜くと {d[p].sum()-d[p].nlargest(3).sum():+.0f})")
print("--- 戻って確かめて入る 24 回(絵 24 枚のうち 24 枚を見た)---")
line("全部", b); line("入ると答えた", b[b.enter == "yes"]); line("入らないと答えた", b[b.enter == "no"])
for sd in ["BUY", "SELL"]: line(" " + sd, b[b.side == sd])
print("--- 同じ 24 場面を、元の入り方(抜けた足で入る。dride60)で ---"); line("全部", b, "pips_old")
def kind(x):
    if pd.isna(x.pips): return "なし"
    if x.pips > 0: return "勝ち"
    if x.mfe_over_R >= 2: return "負け:2 倍以上行って戻された"
    if x.mfe_over_R >= 1: return "負け:1 倍以上行って戻された"
    if x.minutes <= 60: return "負け:1 時間以内にそのまま切られた"
    return "負け:進まずに切られた"
b["kind"] = b.apply(kind, axis=1); print(b.groupby(["enter", "kind"]).size().to_string())
o = b[["name", "side", "in_utc", "in_utc_new", "enter", "note", R, "reason", "pips", "minutes", "mfe_over_R", "kind", "reason_old", "pips_old"]]
with open(T + "dride62_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride62(離れてから端へ戻って確かめて入る)24 回。enter・note は結果を見る前の答え。pips_old = 同じ場面を抜けた足で入った時(dride60)。\n"); o.to_csv(f, index=False)
for _, x in b.iterrows(): print(x["name"], x.side, x.enter, x.reason, f"{x.pips:+.1f}", f"R{x[R]:.0f}", f"mfe{x.mfe_over_R:.1f}", int(x.minutes), "| 元", x.reason_old, f"{x.pips_old:+.1f}")
