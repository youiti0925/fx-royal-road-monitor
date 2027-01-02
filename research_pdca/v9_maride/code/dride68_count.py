"""別ルート dride68(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride67 と同じ 66 回(箱の端まで戻って入る)。入る所・利確は同じで、損切りだけ 3 通り:
A = dride67(触れた足〜入る足の端 + 1 pip)/ B = 箱の端から 5 分足 1 本ぶん外 / C = dride60(直近 12 本の端)。
入る前までの絵 66 枚(K01〜K24 と L01〜L42)を全部開いて、結果を見る前に「入る・入らない」を書いてから数える。
K の絵には損切り A の線だけ描いてある(B・C の線は L の絵だけ)。"""
import sys, pandas as pd
B_ = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B_ + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride67_blind"); pic_first.require("dride68_blind")
T = B_ + "research_pdca/v9_maride/tables/"
k = pd.concat([pd.read_csv(T + "dride67_key.csv", comment="#"), pd.read_csv(T + "dride68_key.csv", comment="#")]); assert len(k) == 66
r = pd.read_csv(T + "dride68_result.csv", comment="#"); s = pd.read_csv(T + "dride68_scenes.csv", comment="#")
d = k.merge(r, on=["side", "in_utc_new"]).merge(s, on=["side", "in_utc_new"]); assert len(d) == 66, len(d)
L = pd.read_csv(B_ + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"].isin(["dride67_blind", "dride68_blind"])].copy()
L["name"] = L.picture.str[-7:-4]; d = d.merge(L[["name", "enter", "note"]], on="name"); assert len(d) == 66, len(d)
o = pd.read_csv(T + "dride61_trades.csv", comment="#")[["side", "in_utc", "R_pips", "pips", "reason", "mfe_over_R"]]
o.columns = ["side", "in_utc", "old_R", "old_pips", "old_reason", "old_mfe"]
d["in_utc"] = (pd.to_datetime(d.signal_utc) + pd.Timedelta(minutes=5)).dt.strftime("%Y-%m-%d %H:%M:%S")
d = d.merge(o, on=["side", "in_utc"]); assert len(d) == 66, len(d)
def kind(p, m, t):
    if p > 0: return "勝ち"
    if m >= 1: return "負け:1 倍以上行って戻された"
    if t <= 30: return "負け:30 分以内にまっすぐ損切り"
    return "負け:1 倍に届かず損切り"
for v in "ABC": d["kind_" + v] = [kind(p, m, t) for p, m, t in zip(d["pips_" + v], d["mfe_over_R_" + v], d["minutes_" + v])]
def line(t, x, p):
    n = len(x)
    if n == 0: print(f"{t}: 0 回"); return
    w = (x[p] > 0).sum(); print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[p].sum():+.0f} pips(大きい 3 回を抜くと {x[p].sum()-x[p].nlargest(3).sum():+.0f})")
print("--- 絵 66 枚のうち 66 枚を見た 66 回(結果を見る前に答えた)---")
line("元の入り方(dride60、抜けてすぐ)", d, "old_pips")
for v, t in [("A", "損切り A(端の 1 pip 裏)"), ("B", "損切り B(端から 5 分足 1 本ぶん外)"), ("C", "損切り C(直近 12 本の端)")]:
    print(f"== {t} 損切りの幅のまん中 {d['R_' + v].median():.1f} pips ==")
    line(" 全部", d, "pips_" + v)
    for e in ["yes", "no"]: line("  先に書いた答え 入る=" + e, d[d.enter == e], "pips_" + v)
    for sd in ["BUY", "SELL"]: line("  " + sd, d[d.side == sd], "pips_" + v)
    line("  抜けて 10 pips 以上離れてから戻った", d[d.run_after_break_pips >= 10], "pips_" + v); line("  10 pips 未満", d[d.run_after_break_pips < 10], "pips_" + v)
    line("  合図の次の足(5 分)で入った", d[d.minutes_from_signal <= 5], "pips_" + v); line("  それより後", d[d.minutes_from_signal > 5], "pips_" + v)
    print(d["kind_" + v].value_counts().to_string())
for part, x in [("K の 24 回(dride67 で数えた)", d[d.name.str[0] == "K"]), ("L の 42 回(今回初めて)", d[d.name.str[0] == "L"])]:
    print("--", part); [line("  " + v, x, "pips_" + v) for v in "ABC"]; line("  元", x, "old_pips")
    for e in ["yes", "no"]: line("  A 入る=" + e, x[x.enter == e], "pips_A"); line("  C 入る=" + e, x[x.enter == e], "pips_C"); line("  元 入る=" + e, x[x.enter == e], "old_pips")
cols = ["name", "side", "in_utc_new", "enter", "note", "minutes_from_signal", "run_after_break_pips", "box_dist_atr"]
for v in "ABC": cols += ["R_" + v, "reason_" + v, "pips_" + v, "minutes_" + v, "mfe_over_R_" + v, "kind_" + v]
cols += ["old_R", "old_reason", "old_pips"]
with open(T + "dride68_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride68 箱の端まで戻って入る 66 回、損切り 3 通り。enter・note は結果を見る前の答え。old_* は同じ場面の dride60(抜けてすぐ)。\n"); d[cols].to_csv(f, index=False)
for _, x in d[d.name.str[0] == "L"].iterrows(): print(x["name"], x.side, x.enter, f"A R{x.R_A} {x.reason_A} {x.pips_A:+.1f} mfe{x.mfe_over_R_A} | B R{x.R_B} {x.reason_B} {x.pips_B:+.1f} | C R{x.R_C} {x.reason_C} {x.pips_C:+.1f} mfe{x.mfe_over_R_C} | 元 {x.old_reason} {x.old_pips:+.1f}")
