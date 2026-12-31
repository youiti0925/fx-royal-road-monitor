"""ボリンジャー第 75 回(実験)。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。
1 倍に届いた後の降り方を 7 通り並べる(一番良い所から X 倍戻ったら降りる/S 分新しい高値が無ければ降りる)。
1 倍に届かなかった回は元のまま。入りの絵 152 回のうち 152 回、入った後の絵は 152 回のうち 78 回(r72 の 48 + r75 の 30)を開いた。0.5 pips 引く。"""
import os, pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/"; T = B + "research_pdca/bb_playbook/tables/"; k = ["row", "N", "attempt", "side", "entry_utc"]
L = pd.read_csv(T + "LOOK_R75_BY_DESIGNER.csv", comment="#"); assert len(L) == 30 and L.note.nunique() == 30 and all(os.path.exists(B + p) for p in L.picture)
P = pd.read_csv(T + "r68_all.csv", comment="#"); S = pd.read_csv(T + "r74_state.csv", comment="#"); G = pd.read_csv(T + "r75_giveback.csv", comment="#")
d = P.drop(columns=["out_price"], errors="ignore").merge(S[k + ["out_price"]], on=k); assert len(d) == 152
d["base"] = (d.out_price - d.entry_price) * np.where(d.side == "buy", 1, -1) * 100 - 0.5
d = d.merge(G.drop(columns=["stop_pips", "out_price", "reason"], errors="ignore"), on=k, how="left"); assert d.first_1r_min.notna().sum() == 73
chk = (d.orig_out_pips - 0.5 - d.base).abs().max(); print(f"確かめ: 係の表の元の pips と私の計算の差の最大 {chk:.2f}")
def line(n, x): print(f"  {n}: {len(x)} 回 {(x>0).sum()} 勝 {(x<=0).sum()} 敗 {100*(x>0).mean():.0f}% {x.sum():+.0f} pips(1 回の平均 {x.mean():+.1f}、一番大きい負け {x.min():+.0f})")
print("152 回"); line("元の降り方", d.base)
for c, n in (("trail0.5", "1 倍の後、一番良い所から 0.5 倍戻ったら降りる"), ("trail1.0", "同 1 倍戻ったら"), ("trail1.5", "同 1.5 倍戻ったら"), ("trail2.0", "同 2 倍戻ったら"), ("stall30", "1 倍の後、30 分新しい高値が無ければ降りる"), ("stall60", "同 60 分"), ("stall120", "同 120 分")):
    line(n, pd.Series(np.where(d[c + "_out_pips"].notna(), d[c + "_out_pips"] - 0.5, d.base)))
g = d[d.first_1r_min.notna()]; w, l = g[g.base > 0], g[g.base <= 0]
print(f"1 倍に届いた 73 回(勝ち {len(w)}・負け {len(l)})。真ん中の値 勝ち / 負け")
for c in ("first_1r_min", "peak_r", "peak_min", "max_giveback_after_1r_before_peak", "min_r_after_1r_before_peak", "longest_stall_after_1r_before_peak", "stall_after_peak_min"): print(f"  {c}: {w[c].median():.2f} / {l[c].median():.2f}")
print("勝ち 28 回が、一番良い所までの途中で耐えた戻り(倍):", sorted(w.max_giveback_after_1r_before_peak.round(1).tolist()))
print("勝ち 28 回が 1 倍の後に一番下がった位置(倍):", sorted(w.min_r_after_1r_before_peak.round(1).tolist()))
print("1 倍に届くまでの時間で分ける")
for kk, x in g.groupby(pd.cut(g.first_1r_min, [0, 30, 120, 480, 99999]), observed=True): line(str(kk), x.base)
