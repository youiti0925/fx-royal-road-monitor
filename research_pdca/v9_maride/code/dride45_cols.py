"""別ルート dride45 の続き(実験)。王道の検証ではない。観測専用 / 売買未使用。
128 回(絵は 128 回のうち 128 枚を先に答えた)を、表にある列で分けて比べる。本当の値段の差を引いた後。"""
import sys, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, B + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride44_blind"); pic_first.require("dride45_blind")
d = pd.read_csv(B + "research_pdca/v9_maride/tables/dride44_exits.csv", comment="#"); assert len(d) == 128
def line(n, x): print(f"  {n}: {len(x)} 回 / 元 {(x.real_orig_pips>0).sum()} 勝 {100*(x.real_orig_pips>0).mean():.0f}% {x.real_orig_pips.sum():+.0f} pips / 1 倍 {(x.real_x1_pips>0).sum()} 勝 {100*(x.real_x1_pips>0).mean():.0f}% {x.real_x1_pips.sum():+.0f} pips")
for c, bins in (("stop_pips", [0, 8, 12, 16, 99]), ("rr", [0, 2.5, 3.5, 5, 99]), ("edge_touches", [-1, 1, 2, 3, 99]), ("hour_utc", [-1, 5, 11, 16, 24]), ("spread_to_stop", [-1, .03, .06, .1, 9])):
    print(c); [line(str(k), g) for k, g in d.groupby(pd.cut(d[c], bins), observed=True)]
d["with60"] = np.where(d.side == "BUY", 1, -1) * d.pre60_move_pips; print("入る前 60 分の動きが、入る向きと同じ(+)か逆(−)か")
[line(str(k), g) for k, g in d.groupby(pd.cut(d.with60, [-999, -30, -15, 0, 999]), observed=True)]
