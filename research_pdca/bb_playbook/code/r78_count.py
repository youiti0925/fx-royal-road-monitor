"""ボリンジャー第 78 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
「30 分で降りて入り直す」形(r73、152 場面 +3,990)の場面ごとの結果を、入る前の状況(r74_state.csv)で分けて並べる。止める条件にはしない。○× の列として見るだけ。
入りの絵 152 回のうち 152 回、入り直しの絵 82 枚のうち 82 枚を開いてある。1 回ごとに 0.5 pips 引く。後から分けた物で、別のデータでは確かめていない。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
g = pd.read_csv(T + "r73_reentry.csv", comment="#"); g = g[g["T"] == 30].sort_values(k + ["leg"]); g["pips"] = (g.leg_out_price - g.leg_entry_price) * np.where(g.side == "buy", 1, -1) * 100 - 0.5
bad = g[(g.leg > 1) & (g.rr_ok != "yes")].groupby(k).leg.min().rename("cut"); g = g.merge(bad, on=k, how="left"); u = g[g.cut.isna() | (g.leg < g.cut)]
c = u.groupby(k).pips.sum().rename("tot").reset_index(); assert len(c) == 152 and round(c.tot.sum()) == 3990
d = c.merge(pd.read_csv(T + "r74_state.csv", comment="#"), on=k).merge(pd.read_csv(T + "r68_all.csv", comment="#")[k + ["stop_pips"]], on=k, suffixes=("", "_p")); assert len(d) == 152
d["hour"] = pd.to_datetime(d.entry_utc).dt.hour; d["year"] = pd.to_datetime(d.entry_utc).dt.year
def line(n, x): print(f"  {n}: {len(x)} 場面 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean() if len(x) else 0:.0f}% {x.sum():+.0f} pips(1 場面 {x.mean() if len(x) else 0:+.1f})")
def split(c_, bins, nm):
    print(nm)
    for kk, x in d.groupby(pd.cut(d[c_], bins), observed=True): line(str(kk), x.tot)
line("全部", d.tot)
split("pre120_move_pips", [-999, -20, 0, 20, 999], "入る前 2 時間の動き(入る向きを +)")
split("pre30_move_pips", [-999, -5, 0, 5, 999], "入る前 30 分の動き(入る向きを +)")
split("hour", [-1, 4, 11, 16, 23], "入った時刻(UTC)")
split("h4_sma20_slope_pips", [-999, -20, 0, 20, 999], "4 時間足の平均線の傾き(入る向きを +)")
split("h1_sma20_slope_pips", [-999, -20, -10, 0, 999], "1 時間足の平均線の傾き(入る向きを +)")
split("stop_over_atr", [0, 2, 3, 4, 99], "損切り ÷ 5 分足の ATR")
split("stop_pips", [0, 15, 25, 40, 999], "損切り pips")
print("年"); [line(str(y), x.tot) for y, x in d.groupby("year")]; print("向き"); [line(str(y), x.tot) for y, x in d.groupby("side")]
a = d[(d.pre120_move_pips > 0) & (d.pre120_move_pips <= 20)]; print("入る前 2 時間が 0〜+20 の場面を、年で分ける"); [line(str(y), x.tot) for y, x in a.groupby("year")]
