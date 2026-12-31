"""ボリンジャー第 74 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
(1) 入り直し(30 分で降りる形)の全部を、絵で先に書いた答え(入る・大きい足の直後か)で分ける。入り直しの絵は 82 枚のうち 82 枚を開いた。
(2) 152 回の「勝った時・負けた時の状況」(r74_state.csv)を並べる。入りの絵は 152 回のうち 152 回開いている。0.5 pips 引く。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
R = pd.read_csv(T + "r73_reentry.csv", comment="#"); R = R[R["T"] == 30]; R["pips"] = (R.leg_out_price - R.leg_entry_price) * np.where(R.side == "buy", 1, -1) * 100 - 0.5
L3 = pd.read_csv(T + "LOOK_R73_BY_DESIGNER.csv", comment="#").merge(pd.read_csv(T + "r73_key.csv", comment="#"), on="name"); L3["leg"] = 2; L3["big"] = np.where(L3.name.isin(["B02", "B15", "B18", "B20", "B22"]), "yes", "no")
L4 = pd.read_csv(T + "LOOK_R74_BY_DESIGNER.csv", comment="#").merge(pd.read_csv(T + "r74_key.csv", comment="#"), on="name")
L = pd.concat([L3, L4]); assert len(L) == 82 and L.note.nunique() == 82 and all(os.path.exists(B + p) for p in L.picture)
m = L.merge(R, on=k + ["leg"]); assert len(m) == 82
ok = m[m.rr_ok == "yes"]
def line(n, x): print(f"  {n}: {len(x)} 回 {(x.pips>0).sum()} 勝 {(x.pips<=0).sum()} 敗 {100*(x.pips>0).mean() if len(x) else 0:.0f}% {x.pips.sum():+.0f} pips / 出口 {x.leg_reason.value_counts().to_dict()}")
print("(1) 入り直し。絵 82 枚のうち 82 枚を先に答えた(2 倍に足りない 3 枚は入らない)"); line("2 倍に足りる入り直し全部", ok)
for v, g in ok.groupby("enter"): line("私の答え 入る " + v, g)
for v, g in ok.groupby("big"): line("大きい足 1〜2 本で越えた直後 " + v, g)
w = (pd.to_datetime(ok.leg_entry_utc) - pd.to_datetime(ok.entry_utc)).dt.total_seconds() / 60
for lab, mk in (("1 回目から 60 分以内", w <= 60), ("60 分〜6 時間", (w > 60) & (w <= 360)), ("6 時間より後", w > 360)): line(lab, ok[mk])
for lab, mk in (("損切り 15 pips まで", ok.leg_stop_pips <= 15), ("15〜35", (ok.leg_stop_pips > 15) & (ok.leg_stop_pips <= 35)), ("35 より遠い", ok.leg_stop_pips > 35)): line(lab, ok[mk])
P = pd.read_csv(T + "r68_all.csv", comment="#"); S = pd.read_csv(T + "r74_state.csv", comment="#"); d = P.merge(S, on=k, suffixes=("", "_s")); assert len(d) == 152
d["pips"] = (d.out_price - d.entry_price) * np.where(d.side == "buy", 1, -1) * 100 - 0.5; d["win"] = d.pips > 0
W, Lo = d[d.win], d[~d.win]; print(f"(2) 152 回の状況。勝ち {len(W)} 回・負け {len(Lo)} 回(元の降り方)。真ん中の値で比べる")
for c in ("h1_sma20_slope_pips", "h1_close_vs_sma20_pips", "h4_sma20_slope_pips", "d3_pos", "pre30_move_pips", "pre120_move_pips", "m5_atr14_pips", "stop_over_atr", "m5_bb_width_pips", "m1_last5_range_pips", "stop_pips", "mfe_r_before_exit", "min_to_exit", "r_at_5", "r_at_15", "r_at_30", "r_at_60"):
    print(f"  {c}: 勝ち {W[c].median():.2f} / 負け {Lo[c].median():.2f}")
def split(c, bins):
    print(c)
    for kk, g in d.groupby(pd.cut(d[c], bins), observed=True): print(f"  {kk}: {len(g)} 回 {g.win.sum()} 勝 {100*g.win.mean():.0f}% {g.pips.sum():+.0f} pips")
split("h4_sma20_slope_pips", [-999, -20, 0, 20, 999]); split("h1_sma20_slope_pips", [-999, -10, 0, 10, 999]); split("d3_pos", [-9, .2, .4, .6, 9]); split("stop_over_atr", [0, 2, 4, 8, 99]); split("pre120_move_pips", [-999, -20, 0, 20, 999]); split("hour_utc", [-1, 5, 11, 16, 24])
st = Lo[Lo.reason == "stop"]; print(f"負けの分け(損切りで終わった {len(st)} 回。機械の仮の分け)")
a = st.mfe_r_before_exit; print(f"  1 倍にも届かず損切り {int((a<1).sum())} 回(うち 0.3 倍にも届かず {int((a<0.3).sum())} 回)/ 1〜2 倍まで行って戻された {int(((a>=1)&(a<2)).sum())} 回 / 2 倍以上行って戻された {int((a>=2).sum())} 回")
print(f"  損切りの後 60 分で、入った値段から 1 倍以上思った方へ動いた {int((st.after_stop_60_r>=1).sum())} 回・4 時間で {int((st.after_stop_240_r>=1).sum())} 回・4 時間で 3 倍以上 {int((st.after_stop_240_r>=3).sum())} 回")
print(f"  損切りまでの時間の真ん中 {st.min_to_exit.median():.0f} 分。30 分以内 {int((st.min_to_exit<=30).sum())} 回・30 分〜2 時間 {int(((st.min_to_exit>30)&(st.min_to_exit<=120)).sum())} 回・2 時間より後 {int((st.min_to_exit>120).sum())} 回")
