"""別ルート dride74(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride72 と同じ 77 場面・同じ入り方。降り方だけ 3 つ並べる:a(2 倍か損切り)/ g(5 分足の終値が箱の中へ 3 pips 超戻ったら降りる)/
h(g で降りた後、24 時間以内にまた線の外で終わったら 1 回だけ入り直す)。
g で降りた 36 回の絵を全部開いた(R01〜R36。結果を開く前に「入り直すか」を書いて送ってある。R25〜R36 は 2 回目の分)。
数えるのは 77 回全部:g で降りなかった 41 回(a=g=h。絵は dride71/72 で見た)と、この 36 回。最初は 65 回だけ数えた(一覧に残してある)。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride74_reentry_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride74_key.csv", comment="#"); k.columns = k.columns.str.strip()
s = pd.read_csv(T + "dride74_scenes.csv", comment="#"); r = pd.read_csv(T + "dride74_result.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride74_reentry_blind"].copy()
L["name"] = L.picture.str.extract(r"(R\d\d)\.png"); assert len(L) == 36
d = r.merge(s, on=["side", "in_utc"]).merge(k.merge(L[["name", "enter", "note"]], on="name"), on=["side", "in_utc"], how="left")
assert len(d) == 77
d["boxexit"] = d.g_reason.astype(str).str.contains("box")
seen = d[(~d.boxexit) | d.name.notna()].copy(); un = d[d.boxexit & d.name.isna()]
assert (seen[~seen.boxexit].a_pips.round(1) == seen[~seen.boxexit].g_pips.round(1)).all()
print(f"77 場面のうち g で降りた {d.boxexit.sum()} 回。絵を見た {seen.boxexit.sum()} 回 + 降りなかった {(~d.boxexit).sum()} 回 = {len(seen)} 回だけ数える(見ていない {len(un)} 回は数えない)")
def line(tt, x, c):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[c] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[c].sum():+.0f} pips")
print(f"=== {len(seen)} 回 ===")
for c, nm in [("a_pips", "a 降りない(2 倍か損切り)"), ("g_pips", "g 箱へ戻ったら降りる"), ("h_pips", "h 降りて、また出たら入り直す")]: line(" " + nm, seen, c)
for sd in ["BUY", "SELL"]:
    for c in ["a_pips", "g_pips", "h_pips"]: line(f"  {sd} {c[0]}", seen[seen.side == sd], c)
seen["half"] = seen.in_utc.str[:4] + seen.in_utc.str[5:7].astype(int).map(lambda x: "前" if x <= 6 else "後")
for y in sorted(seen.half.unique()):
    for c in ["a_pips", "g_pips", "h_pips"]: line(f"  {y} {c[0]}", seen[seen.half == y], c)
x = seen[seen.boxexit].copy(); x["re_pips"] = x.h_pips - x.g_pips; x["re"] = x.h_reentry_utc.notna()
print(f"=== g で降りた {seen.boxexit.sum()} 回(絵を見た分)===")
for c in ["a_pips", "g_pips", "h_pips"]: line(" " + c[0], x, c)
print(" 降りなければ a はどう終わったか:", x.a_reason.value_counts().to_dict())
print(" g で降りた時の pips まん中", round(x.g_pips.median(), 1), " 降りるまでの最大の進み(損切りの何倍)まん中", round(x.g_mfe_over_R.median(), 2))
line(" 入り直した回の、入り直しだけ", x[x.re], "re_pips")
print("--- 先に書いた答え(入り直すか)。入り直しがあった回だけ ---")
for en in ["yes", "no"]: line(" 入り直す=" + en, x[x.re & (x.enter == en)], "re_pips")
x["gap"] = (pd.to_datetime(x.h_reentry_utc) - pd.to_datetime(x.g_exit_utc)).dt.total_seconds() / 60
print("--- 降りてから入り直すまで ---")
for lo, hi in [(0, 16), (16, 91), (91, 1e9)]: line(f" {lo}〜{hi} 分", x[x.re & (x.gap >= lo) & (x.gap < hi)], "re_pips")
print("--- 入り直しの損切り ---")
for lo, hi in [(0, 13), (13, 25), (25, 1e9)]: line(f" {lo}〜{hi} pips", x[x.re & (x.h_R_pips >= lo) & (x.h_R_pips < hi)], "re_pips")
print("--- 1 回ずつ ---")
print(x.sort_values("in_utc")[["name", "side", "in_utc", "R_pips", "entry_to_line_pips", "a_reason", "a_pips", "g_minutes", "g_pips", "g_mfe_over_R", "enter", "gap", "h_R_pips", "h_reason", "re_pips", "h_pips"]].to_string(index=False))
with open(T + "dride74_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride74 の数えた 77 回の 1 回ずつ(g で降りて絵を見た 36 回には、先に書いた答えと見えた事)。\n")
    seen.sort_values("in_utc").to_csv(f, index=False)
