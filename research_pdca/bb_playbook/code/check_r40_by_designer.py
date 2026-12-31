"""ボリンジャー第 40 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
第 36 回で後から分けた組「待った後も静か(逆戻りが損切り幅の th 倍以下)で、3 分の 1 以上は逆へ行っていない」を、
その組を探すのに使っていない細かい版(第 28 回の入り。待つ時間は 4 分の 1 の 15〜180 分)で確かめる。表は作業役 r40_fine_late.csv。
境は第 36 回のまま(th = 0.6、隣の 0.5・0.8 も並べる。pos_R >= -0.33)。損切り A(=s4)・2 倍以上・費用 0.5。動かさない。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
d = pd.read_csv(B + "r40_fine_late.csv", comment="#"); d = d[(d.alive == 1) & (d.valid_A == 1) & (d.rr_A >= 2)].copy()
d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["p"] = (d.out_price_A - d.late_price) * d.sg * 100 - 0.5
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(a): return f"{len(a):>3} 回 {(a.p>0).sum():>3} 勝 {(a.p<=0).sum():>3} 敗 {(a.p>0).mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回"
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_A)
    return z.loc[k]
for N in sorted(d.N_min.unique()):
    z = d[d.N_min == N]; print(f"\n=== {N} 分後に入る:全部 {f(z)} | 重ならない {f(no(z))} | 損切りのまん中 {z.stop_pips_A.median():.0f} ===")
    for th in (0.5, 0.6, 0.8):
        g = z[(z.max_adverse_swing_R <= th) & (z.pos_R >= -0.33)]; r = z.drop(g.index)
        print(f"  静か {th} 倍以下 & 逆へ行っていない: {f(g)} | 重ならない {f(no(g))}(半年 " + " ".join(f"{no(g[g.h==x]).p.sum():+.0f}" if len(g[g.h==x]) else "0" for x in HS) + f")| それ以外 {f(r)}")
    print(f"  逆へ 3 分の 1 以上行った回: {f(z[z.pos_R < -0.33])} | 少し逆(−0.33〜0): {f(z[(z.pos_R >= -0.33) & (z.pos_R < 0)])} | 進んだ(0 以上): {f(z[z.pos_R >= 0])}")
