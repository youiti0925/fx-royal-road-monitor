"""別ルート dride69(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。全部 AI の仮の決め方。
dride60 の 91 回(入り方・損切り・利確は元のまま。絵 91 枚は全部開いて、結果を見る前に入る・入らないを書いてある)。
(1) 絵で見ていた事を数字の列にして、列の ○× で勝ち負けを比べる。(2) 降り方 5 通りを並べる。
注意:列の分け目は結果を知った後に見ている(後から見た感想)。91 回で小さい。分け目は真ん中の値か 0 で、結果を見て動かさない。"""
import sys, pandas as pd
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code")
import pic_first
pic_first.require("dride60_blind"); pic_first.require("dride61_blind")
T = B + "research_pdca/v9_maride/tables/"
t = pd.read_csv(T + "dride61_trades.csv", comment="#"); c = pd.read_csv(T + "dride69_cols.csv", comment="#"); e = pd.read_csv(T + "dride69_exits.csv", comment="#")
d = t.merge(c, on=["side", "in_utc"]).merge(e, on=["side", "in_utc"]); assert len(d) == 91, len(d)
assert (d.pips - d.pips_a).abs().max() < 0.05
def line(tt, x, p="pips"):
    n = len(x)
    if n == 0: print(f"{tt}: 0 回"); return
    w = (x[p] > 0).sum(); print(f"{tt}: {n} 回 {w} 勝 {n-w} 敗 {w/n*100:.0f}% {x[p].sum():+.0f} pips(大きい 3 回を抜くと {x[p].sum()-x[p].nlargest(3).sum():+.0f})")
print("--- 絵 91 枚のうち 91 枚を見た 91 回 ---"); line("全部", d)
for en in ["yes", "no"]: line(" 先に書いた答え 入る=" + en, d[d.enter == en])
print("--- 降り方(同じ 91 回)---")
for k, nm in zip("abcde", ["元のまま", "2 倍で全部降りる", "3 倍で全部降りる", "2 倍で半分、残りは建値", "1 倍進んだら建値"]):
    line(f" {k} {nm}", d, "pips_" + k)
    for en in ["yes", "no"]: line(f"    入る={en}", d[d.enter == en], "pips_" + k)
print("--- 列の ○×(元の降り方)---")
S = [("4 時間足が平均より抜けの向き側 h4_side=1", d.h4_side == 1), ("4 時間平均の傾きが抜けの向き h4_slope>0", d.h4_slope_pips > 0),
     ("60 分平均の傾きが抜けの向き h1_slope>0", d.h1_slope_pips > 0), ("底固め 7 時間以上 base_hours>=7", d.base_hours >= 7),
     ("60 分足のまたぎ 2 回以下 h1_chop<=2", d.h1_chop <= 2), ("直前の逆向きの動きが小さい against_atr<3.26", d.h4_recent_against_atr < 3.26),
     ("抜けの足が大きい break_bar_atr>=1.18", d.break_bar_atr >= 1.18), ("終値が端を 7 pips 以上越えた", d.break_close_pips >= 7.1),
     ("20 日の幅の上 2 割より手前 range_pos<0.783", d.range_pos < 0.783), ("箱が狭い box_range_atr<1.57", d.box_range_atr < 1.57), ("買い", d.side == "BUY")]
for nm, m in S: line(" ○ " + nm, d[m]); line(" × " + nm, d[~m])
d["n_ok"] = sum(m.astype(int) for _, m in S[:8])
for k in sorted(d.n_ok.unique()): line(f" 最初の 8 つのうち ○ が {k} 個", d[d.n_ok == k])
for nm, m in S[:8]:
    y = d[d.enter == "yes"]; n_ = d[d.enter == "no"]
    print(f" {nm}: 入ると書いた {len(y)} 回のうち ○ {int(m[y.index].sum())}/入らない {len(n_)} 回のうち ○ {int(m[n_.index].sum())}")
out = d[["name", "side", "in_utc", "enter", "R_pips", "rr", "reason", "pips", "mfe_over_R", "kind", "n_ok"] + [x for x in c.columns if x not in ("side", "in_utc")] + [f"{a}_{k}" for k in "bcde" for a in ("reason", "pips")]]
with open(T + "dride69_trades.csv", "w") as f:
    f.write("# experiment only / not traded / AI-assumed. dride60 の 91 回に、入る前の状況の列(dride69_cols)と降り方 5 通りを付けた 1 回ずつの表。\n"); out.to_csv(f, index=False)
