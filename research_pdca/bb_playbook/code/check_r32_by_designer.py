"""ボリンジャー第 32 回(実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用)。
入った後 24 時間(と 4・12 時間)の動きで「勢いがない」回を降りる。AI 本人が数える。先に LOOK_R32_BLIND_BY_DESIGNER.csv(入った後 24 時間までの絵 24 枚)。
費用 0.5。利確が損切り(s4)の 2 倍以上の 54 回。物差し(AI の仮の決め方):N 時間後の位置が損切り幅の t 倍より悪ければ、その時の終値で降りる。"""
import pandas as pd, numpy as np
B = "/home/user/fx-royal-road-monitor/research_pdca/bb_playbook/"
lk = pd.read_csv(B + "LOOK_R32_BLIND_BY_DESIGNER.csv", comment="#"); assert len(lk) == 24 and lk.note.nunique() == 24
e = pd.read_csv(B + "tables/r32_early.csv", comment="#"); l = pd.read_csv(B + "tables/r31_reentry.csv", comment="#"); l = l[l.leg == 1][["row", "entry_price", "entry_utc", "out_utc", "out_price", "out_reason"]]
d = e.merge(l, on="row"); d = d[d.rr >= 2].copy(); d["sg"] = np.where(d.side == "buy", 1, -1); d["res"] = (d.out_price - d.entry_price) * d.sg * 100 - 0.5
d["te"] = pd.to_datetime(d.entry_utc); d["hrs"] = (pd.to_datetime(d.out_utc) - d.te) / pd.Timedelta(hours=1)
d["h"] = np.select([d.te < "2022-08-01", d.te < "2023-02-01", d.te < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a, c="res"): return (f"{len(a)} 回 {(a[c]>0).sum()} 勝 {(a[c]<=0).sum()} 敗 {(a[c]>0).mean():.0%} {a[c].sum():+.0f}(半年 " + " ".join(f"{a[a.h==x][c].sum():+.0f}" for x in HS) + ")") if len(a) else "0 回"
def no(z, hc):
    z = z.sort_values("te"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.te >= free: k.append(i); free = q.te + pd.Timedelta(hours=q[hc])
    return z.loc[k]
print("降りない: " + f(d) + " | 重ならない: " + f(no(d, "hrs")))
k = pd.read_csv(B + "tables/r32_key.csv", comment="#"); q = lk.merge(k, on="micro").merge(d, on="row"); assert len(q) == 24
q["o24"] = (q.exit_price_24h - q.entry_price) * q.sg * 100 - 0.5
print("絵 24 枚(先に書いた答え)")
for v, a in q.groupby("momentum"): print(f"  勢い={v}: {len(a)} 枚 | 持つ {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {a.res.sum():+.0f} | 24 時間で降りる {a.o24.sum():+.0f}")
print(q.sort_values("micro")[["micro", "side", "momentum", "pos_24h_R", "R_pips", "res", "o24", "out_reason"]].round(2).to_string(index=False))
for N in (4, 12, 24):
    for t in (-0.25, 0.0, 0.25, 0.5):
        z = d.copy(); live = (z[f"stopped_by_{N}h"] == 0) & (z[f"target_by_{N}h"] == 0) & z[f"pos_{N}h_R"].notna(); cut = live & (z[f"pos_{N}h_R"] < t)
        z["y"] = np.where(cut, (z[f"exit_price_{N}h"] - z.entry_price) * z.sg * 100 - 0.5, z.res); z["yh"] = np.where(cut, float(N), z.hrs)
        print(f"{N} 時間後 t={t:+.2f}: 降りた {int(cut.sum())} 回(降りた分 {z[cut].y.sum():+.0f}、持っていたら {z[cut].res.sum():+.0f})| 合計 " + f(z, "y") + " | 重ならない: " + f(no(z, "yh"), "y"))
# 記録だけ:24 時間後にまだ切られていない回へ、その時の値段で入り、損切り・利確は元のまま。利確が損切りの 2 倍に足りるかも出す
a = d[(d.stopped_by_24h == 0) & (d.target_by_24h == 0) & d.pos_24h_R.notna()].copy(); a["late"] = (a.out_price - a.exit_price_24h) * a.sg * 100 - 1.0
a["stop_l"] = (a.pos_24h_R + 1) * a.R_pips; a["targ_l"] = a.rr * a.R_pips - a.pos_24h_R * a.R_pips; a["rr_l"] = a.targ_l / a.stop_l
print(f"\n記録だけ(24 時間後に生きている回へ遅れて入る。損切り・利確は元のまま): " + f(a, "late") + f" | 損切りまん中 {a.stop_l.median():.0f}、利確÷損切り まん中 {a.rr_l.median():.2f}、2 倍以上は {(a.rr_l>=2).sum()} 回: " + f(a[a.rr_l >= 2], "late"))
