"""別ルート dride65(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
dride60 の 91 回(絵 91 枚は dride60_blind 24 + dride61_blind 67 で全部開いた)を、「伸びた先で入ったか」の列で 3 つに分けて比べる。
分け目は列ごとに 91 回を小さい順に 3 等分(結果を見て動かさない)。入り方・損切り・利確は変えない。止める条件は足さない。探す回で、試験ではない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride60_blind"); pic_first.require("dride61_blind", need=67)
T = B + "research_pdca/v9_maride/tables/"
t = pd.read_csv(T + "dride61_trades.csv", comment="#"); c = pd.read_csv(T + "dride65_cols.csv", comment="#")
d = t.merge(c.drop(columns=["R_pips", "rr"]), on=["side", "in_utc"]); assert len(d) == 91
def line(tt, x):
    n = len(x); w = (x.pips > 0).sum()
    print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x.pips.sum():+.0f} pips(大きい 3 回を抜くと {x.pips.sum()-x.pips.nlargest(3).sum():+.0f})")
print("--- 絵 91 枚のうち 91 枚を見た 91 回 ---"); line("全部", d)
out = []
for col in ["stretch_m5", "stretch_h1", "run_atr", "box_dist_atr", "ext_from_extreme", "signal_bar_range_atr", "R_pips", "rr"]:
    q = pd.qcut(d[col].rank(method="first"), 3, labels=["小", "中", "大"]); print("---", col)
    for g in ["小", "中", "大"]:
        x = d[q == g]; line(f" {g}({x[col].min():.2f}〜{x[col].max():.2f})", x)
    d[col + "_grp"] = q
with open(T + "dride65_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride60 の 91 回に「伸びた先で入ったか」の列と 3 等分の組。結果は dride61 と同じ。\n"); d.to_csv(f, index=False)
