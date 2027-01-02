"""別ルート dride60(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
4 時間足の平均まで戻って 60 分足の横ばいを抜けた場面。入る前までの絵 24 枚に先に答えてから結果を開く。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride60_blind")
T = B + "research_pdca/v9_maride/tables/"
s = pd.read_csv(T + "dride60_scenes.csv", comment="#"); r = pd.read_csv(T + "dride60_result.csv", comment="#")
a = s.merge(r, on=["side", "in_utc"]); assert len(a) == len(s) == 98
k = pd.read_csv(T + "dride60_key.csv", comment="#")
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride60_blind"].copy()
L["name"] = L.picture.str[-7:-4]; k = k.merge(L[["name", "enter", "note"]], on="name"); assert len(k) == 24
a["yr"] = a.in_utc.str[:4]
def line(t, d):
    d = d[d.pips.notna()]; n = len(d)
    if n == 0: print(t, "0 回"); return
    w = (d.pips > 0).sum()
    print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {d.pips.sum():+.0f} pips(倍で {(d.pips/d.R_pips).sum():+.1f}、一番大きい 3 回を抜くと {d.pips.sum()-d.pips.nlargest(3).sum():+.0f})")
print("終わり方:", a.reason.value_counts(dropna=False).to_dict(), "/ status:", a.status.value_counts().to_dict())
line("全部(2 倍未満も)", a); g = a[a.rr >= 2]; line("2 倍以上", g)
for y in ["2022", "2023", "2024"]: line(" " + y, g[g.yr == y])
for sd in ["BUY", "SELL"]: line(" " + sd, g[g.side == sd])
print("--- 先に答えた 24 枚 ---")
b = k.merge(a, on=["side", "in_utc"]); assert len(b) == 24
line("入ると答えた", b[b.enter == "yes"]); line("入らないと答えた", b[b.enter == "no"])
for _, x in b.iterrows(): print(x["name"], x.side, x.enter, x.reason, f"{x.pips:+.1f}", f"R{x.R_pips:.0f}", f"mfe{x.mfe_over_R:.1f}", int(x.minutes))
print("--- 列ごと(2 倍以上)---")
def cut(c, bins):
    for lo, hi in zip(bins[:-1], bins[1:]): line(f" {c} {lo}〜{hi}", g[(g[c] >= lo) & (g[c] < hi)])
cut("h4_slope_pips", [-999, -10, 0, 10, 999]); cut("d1_slope_pips", [-999, 30, 80, 999]); cut("R_pips", [0, 12, 20, 30, 999])
cut("pull_depth_atr", [0, 3, 5, 99]); cut("range6_atr", [0, .4, .7, 9]); cut("rr", [2, 4, 8, 99]); cut("hour_utc", [0, 6, 12, 18, 24])
for v in [0, 1]: line(f" spike60={v}", g[g.spike60 == v]); 
for v in [0, 1]: line(f" warmup_gap={v}", g[g.warmup_gap == v])
ls = g[g.pips <= 0]; print("負け", len(ls), "回のうち、切られる前に 1 倍以上進んだ", (ls.mfe_over_R >= 1).sum(), "/ 60 分以内に切られた", (ls.minutes <= 60).sum(), "/ 240 分以内", (ls.minutes <= 240).sum())
