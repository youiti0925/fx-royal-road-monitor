"""別ルート dride73(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride72 と同じ 77 場面で、入り方だけ「抜けた箱の端まで戻って、5 分足で返したのを確かめてから入る」に変えた形。
入った 59 回のうち、絵を描いて開いたのは 48 回(Q01〜Q48、結果を開く前に答えを書いて送ってある)。数えるのはその 48 回だけ。
残り 11 回は絵が無いので数えない。降り方は a(2 倍で全部か損切り)。元の入り方(dride71 の入り方)と同じ回どうしで並べる。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride73_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride73_key.csv", comment="#"); k.columns = k.columns.str.strip()
s = pd.read_csv(T + "dride73_scenes.csv", comment="#"); r = pd.read_csv(T + "dride73_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride73_blind"].copy()
L["name"] = L.picture.str.extract(r"(Q\d\d)\.png"); assert len(L) == 48
s = s[s.in_utc.notna() & s.state.astype(str).str.contains("入")] if s.state.astype(str).str.contains("入").any() else s[s.in_utc.notna()]
d = k.merge(L[["name", "enter", "note"]], on="name").merge(s, on=["side", "in_utc"]).merge(r, on=["side", "in_utc"], suffixes=("", "_r"))
assert len(d) == 48 and d.a_pips.notna().all(), len(d)
print(f"入った {len(r)} 回のうち、絵を見た {len(d)} 回だけ数える(見ていない {len(r)-len(d)} 回は数えない)")
d["half"] = d.in_utc.str[:4] + d.in_utc.str[5:7].astype(int).map(lambda x: "前" if x <= 6 else "後")
d["mom"] = d.a_mfe_over_R.map(lambda x: "2 倍に届いた" if x >= 2 else ("1〜2 倍進んで戻された" if x >= 1 else ("半分〜1 倍" if x >= 0.5 else "ほとんど進まず")))
d["pull"] = d.break_to_touch_min.map(lambda x: "抜けて 0 分で触れた扱い" if x == 0 else ("60 分未満で戻った" if x < 60 else "60 分以上たって戻った"))
d["same"] = (d.touch_to_return_min <= 5).map({True: "触れた足=返した足", False: "別の足で返した"})
def line(tt, x, c="a_pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
print("=== 新しい入り方(a)==="); line(" 全部", d)
for sd in ["BUY", "SELL"]: line("  " + sd, d[d.side == sd])
for y in sorted(d.half.unique()): line("  " + y, d[d.half == y])
print("=== 同じ 48 場面の、元の入り方(a)==="); line(" 全部", d, "orig_a_pips")
print("--- 先に書いた答え ---")
for en in ["yes", "no"]: line(" 入る=" + en, d[d.enter == en]); line("   同じ回の元の入り方", d[d.enter == en], "orig_a_pips")
print("--- 戻り方で分ける ---")
for v in d.pull.unique(): line(" " + v, d[d.pull == v])
for v in d.same.unique(): line(" " + v, d[d.same == v])
print("--- 線から入る値段まで ---")
for lo, hi in [(0, 5), (5, 10), (10, 15), (15, 1e9)]: line(f" {lo}〜{hi} pips", d[(d.line_to_entry_pips >= lo) & (d.line_to_entry_pips < hi)])
print("--- 損切りの幅 ---")
for lo, hi in [(0, 8), (8, 12), (12, 20), (20, 1e9)]: line(f" {lo}〜{hi} pips", d[(d.R_pips >= lo) & (d.R_pips < hi)])
print("--- 遠い利確(前の山谷)が損切りの何倍か ---")
for lo, hi in [(-1e9, 1), (1, 2), (2, 1e9)]: line(f" {lo}〜{hi} 倍", d[(d.rr >= lo) & (d.rr < hi)])
print("--- 負けの進み方 ---"); print(d[d.a_pips <= 0].mom.value_counts().to_string())
print("--- 1 回ずつ ---")
print(d.sort_values("in_utc")[["name", "side", "in_utc", "enter", "R_pips", "line_to_entry_pips", "break_to_touch_min", "touch_to_return_min", "rr", "a_reason", "a_pips", "a_mfe_over_R", "mae_over_R", "orig_a_pips"]].to_string(index=False))
with open(T + "dride73_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride73 の絵を見た 48 回の 1 回ずつ:先に書いた答えと見えた事、入る前の状況、終わり方と pips、進み方、元の入り方の pips。\n")
    d.sort_values("in_utc").to_csv(f, index=False)
