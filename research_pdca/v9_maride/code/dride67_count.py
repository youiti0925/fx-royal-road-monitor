"""別ルート dride67(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
抜けた後、5 分足が箱の端(+2 pips)まで戻って、端の外で抜けた向きに終わった足で入る形。損切りは触れた足から入る足までの端 + 1 pip、利確は dride60 と同じ。
入る前までの絵(K01〜K24)を全部開いて、結果を見る前に「入る・入らない」を書いた 24 回だけを数える。
絵の無い 42 回は数えない・出さない。同じ 24 場面の元の入り方(dride60、抜けてすぐ)と並べる。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride67_blind")
T = B + "research_pdca/v9_maride/tables/"
k = pd.read_csv(T + "dride67_key.csv", comment="#"); assert len(k) == 24
r = pd.read_csv(T + "dride67_result.csv", comment="#"); s = pd.read_csv(T + "dride67_scenes.csv", comment="#")
d = k.merge(r, on=["side", "in_utc_new"]).merge(s, on=["side", "in_utc_new"]); assert len(d) == 24
L = pd.read_csv(B + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); L = L[L["count"] == "dride67_blind"].copy()
L["name"] = "K" + L.picture.str[-6:-4]; d = d.merge(L[["name", "enter", "note"]], on="name"); assert len(d) == 24
o = pd.read_csv(T + "dride61_trades.csv", comment="#")[["side", "in_utc", "R_pips", "pips", "reason", "mfe_over_R"]]
o.columns = ["side", "in_utc", "old_R", "old_pips", "old_reason", "old_mfe"]
d["in_utc"] = (pd.to_datetime(d.signal_utc) + pd.Timedelta(minutes=5)).dt.strftime("%Y-%m-%d %H:%M:%S")
d = d.merge(o, on=["side", "in_utc"]); assert len(d) == 24, len(d)
def kind(x):
    if x.pips > 0: return "勝ち"
    if x.mfe_over_R >= 1: return "負け:1 倍以上行って戻された"
    if x.minutes <= 30: return "負け:30 分以内にまっすぐ損切り"
    return "負け:1 倍に届かず損切り"
d["kind"] = d.apply(kind, axis=1)
def line(t, x, p="pips"):
    n = len(x)
    if n == 0: print(f"{t}: 0 回"); return
    w = (x[p] > 0).sum(); print(f"{t}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[p].sum():+.0f} pips(大きい 3 回を抜くと {x[p].sum()-x[p].nlargest(3).sum():+.0f})")
print("--- 絵 24 枚のうち 24 枚を見た 24 回(結果を見る前に答えた)---")
line("新しい入り方(箱の端まで戻って)", d); line("同じ 24 場面・元の入り方(抜けてすぐ)", d, "old_pips")
print(f"損切りの幅のまん中: 新 {d.R_pips.median():.1f} pips / 元 {d.old_R.median():.1f} pips")
for e in ["yes", "no"]: line(" 先に書いた答え 入る=" + e, d[d.enter == e])
for sd in ["BUY", "SELL"]: line(" " + sd, d[d.side == sd])
line(" 抜けが強い(box_dist_atr 2.0 以上)", d[d.box_dist_atr >= 2.0]); line(" 抜けが弱い(2.0 未満)", d[d.box_dist_atr < 2.0])
line(" 合図の次の足で入った(5 分)", d[d.minutes_from_signal <= 5]); line(" それより後", d[d.minutes_from_signal > 5])
line(" 抜けて 10 pips 以上離れてから戻った", d[d.run_after_break_pips >= 10]); line(" 10 pips 未満", d[d.run_after_break_pips < 10])
line(" 損切りが 5 分足 1 本の値幅より広い(R_over_atr5 1 以上)", d[d.R_over_atr5 >= 1]); line(" 狭い", d[d.R_over_atr5 < 1])
line(" 合図から 60 分以内", d[d.minutes_from_signal <= 60]); line(" 合図から 60 分より後", d[d.minutes_from_signal > 60])
print("--- 負けの分け ---"); print(d.kind.value_counts().to_string())
out = d[["name", "side", "in_utc_new", "enter", "note", "R_pips", "rr", "minutes_from_signal", "box_dist_atr", "run_after_break_pips", "R_over_atr5", "touch_depth_pips", "reason", "pips", "minutes", "mfe_over_R", "kind", "old_R", "old_reason", "old_pips"]]
with open(T + "dride67_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride67 箱の端まで戻って入る形、絵を見た 24 回。enter・note は結果を見る前の答え。old_* は同じ場面の dride60(抜けてすぐ)。\n"); out.to_csv(f, index=False)
for _, x in d.iterrows(): print(x["name"], x.side, x.enter, f"R{x.R_pips} {x.reason} {x.pips:+.1f} {x.minutes}分 mfe{x.mfe_over_R} | 元 {x.old_reason} {x.old_pips:+.1f}")
