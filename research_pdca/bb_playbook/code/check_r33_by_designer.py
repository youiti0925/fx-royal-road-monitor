"""ボリンジャー第 33 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
合図の N 時間後(4・12・24・48)に、まだ切られていない回へ遅れて入る。損切り 3 通り(A 元の s4/B 合図の値段/C それまでの一番悪い値)。AI 本人が数える。
先に LOOK_R33_BLIND_BY_DESIGNER.csv(遅れて入る時点までの絵 24 枚)。費用 0.5。利確が損切りの 2 倍以上の回だけ「入る」。足りない回は記録として別に出す。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R33_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
d = pd.read_csv(B + "tables/r33_late.csv", comment="#"); d = d[d.alive == 1].copy(); d["sg"] = np.where(d.side.str.lower() == "buy", 1, -1); d["t"] = pd.to_datetime(d.late_utc)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
def prep(z, X):
    z = z[z[f"valid_{X}"] == 1].copy(); z["res"] = (z[f"out_price_{X}"] - z.late_price) * z.sg * 100 - 0.5; z["sp"] = z[f"stop_pips_{X}"]; z["rr"] = z[f"rr_{X}"]; z["to"] = pd.to_datetime(z[f"out_utc_{X}"]); return z
k = pd.read_csv(B + "tables/r33_key.csv", comment="#"); q = lk.merge(k, on="micro").merge(prep(d[d.N == 24], "A"), on="row"); print(f"絵 {len(q)} 枚(先に書いた答え。損切り A)")
for v, a in q.groupby("enter"): print(f"  入る={v}: {len(a)} 枚 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {a.res.sum():+.0f}")
print(q.sort_values("micro")[["micro", "side", "enter", "pos_R", "sp", "rr", "res", "out_reason_A"]].round(2).to_string(index=False))
for N in (4, 12, 24, 48):
    for X in "ABC":
        z = prep(d[d.N == N], X); ok = z[z.rr >= 2]
        print(f"\n{N} 時間後・損切り {X}: 入る(2 倍以上)" + f(ok) + " | 重ならない: " + f(no(ok))); print(f"   記録だけ(2 倍に足りない): " + f(z[z.rr < 2]))
        if X == "A":
            for lo, hi, lab in ((-9, -0.25, "逆へ 4 分の 1 以上"), (-0.25, 0.25, "ほぼ合図の値段"), (0.25, 99, "4 分の 1 以上進んだ")):
                print(f"   2 倍以上のうち {lab}: " + f(ok[(ok.pos_R >= lo) & (ok.pos_R < hi)]))
print("\n記録だけ(2 倍の決まりを外した時。入る形ではない。所有者が決める事):損切り A、遅れて入る全部")
for N in (4, 12, 24, 48):
    z = prep(d[d.N == N], "A"); n = no(z); w = n[n.res > 0].res; l = n[n.res <= 0].res
    print(f"  {N} 時間後: 全部 " + f(z)); print(f"     重ならない: " + f(n) + f" | 勝ちの平均 {w.mean():+.0f}、負けの平均 {l.mean():+.0f}、一番大きい負け {l.min():+.0f}、利確÷損切り まん中 {n.rr.median():.2f}")
print("\n損切り A・2 倍以上で、遅れて入る時に 4 分の 1 以上は逆へ行っていない回(後から分けた物):")
for N in (4, 12, 24, 48):
    z = prep(d[d.N == N], "A"); z = z[(z.rr >= 2) & (z.pos_R >= -0.25)]; print(f"  {N} 時間後: " + f(z) + " | 重ならない: " + f(no(z)))
