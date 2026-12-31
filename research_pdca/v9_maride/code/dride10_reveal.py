"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride10:合図の 12・24・48 時間後に、まだ切られていない回へ遅れて入る。損切り A(元の線)/C(それまでの一番悪い値)。AI 本人が数える。
先に絵 24 枚(遅れて入る時点までしか描いていない絵。LOOKED_ALT.csv の dride10_24)。利確が損切りの 2 倍以上の回だけ「入る」。足りない回は記録として別に出す。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride10_24")
V = R + "research_pdca/v9_maride/tables/"
d = pd.read_csv(V + "dride10_late.csv", comment="#"); d = d[d.alive == 1].merge(pd.read_csv(V + "dride5_result.csv")[["row", "sg", "long_pull"]], on="row"); d["t"] = pd.to_datetime(d.late_utc)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1"); HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
def prep(z, X, s=""):
    z = z[z[f"valid_{X}"] == 1].copy(); z["res"] = (z[f"out_price_{X}{s}"] - z.late_price) * z.sg * 100; z["sp"] = z[f"stop_pips_{X}"]; z["rr"] = z[f"rr_{X}"]; z["to"] = pd.to_datetime(z[f"out_utc_{X}{s}"]); return z
k = pd.read_csv(V + "dride10_key.csv", comment="#"); lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride10_24"][["panel", "enter"]].rename(columns={"panel": "micro"})
q = lk.merge(k, on="micro").merge(prep(d[d.N == 24], "A"), on="row"); print(f"絵 {len(q)} 枚(先に書いた答え。損切り A)")
for v, a in q.groupby("enter"): print(f"  入る={v}: {len(a)} 枚 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {a.res.sum():+.0f}")
print(q.sort_values("micro")[["micro", "side", "enter", "pos_R", "sp", "rr", "res", "out_reason_A"]].round(2).to_string(index=False))
for N in (12, 24, 48):
    for X in "AC":
        z = prep(d[d.N == N], X); ok = z[z.rr >= 2]
        print(f"\n{N} 時間後・損切り {X}: 入る(2 倍以上)" + f(ok) + " | 重ならない: " + f(no(ok))); print("   記録だけ(2 倍に足りない): " + f(z[z.rr < 2]))
        for lo, hi, lab in ((-9, -0.25, "逆へ 4 分の 1 以上"), (-0.25, 0.25, "ほぼ元の値段"), (0.25, 99, "4 分の 1 以上進んだ")):
            a = ok[(ok.pos_R >= lo) & (ok.pos_R < hi)]; print(f"   2 倍以上のうち {lab}: " + f(a) + " | 重ならない: " + f(no(a)))
    z2 = prep(d[d.N == N], "A", "2"); z2 = z2[z2.rr >= 2]; print(f"   損切り A・2 倍進んだら損切りを入った値段へ: " + f(z2) + " | 重ならない: " + f(no(z2)))
