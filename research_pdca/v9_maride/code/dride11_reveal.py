"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride11:12 時間後に、損切り幅の 4 分の 1 以上進んでいた回(損切り C、2 倍以上)の 54 回。AI 本人が絵 54 枚を先に読み(LOOKED_ALT.csv の dride11_54)、その後で数える。
あわせて 4・6・8 時間後(dride11_late.csv)も、進み具合で分けて並べる。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride11_54")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
base = pd.read_csv(V + "dride5_result.csv")[["row", "sg", "long_pull"]]
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[d.alive == 1].merge(base, on="row"); d["t"] = pd.to_datetime(d.late_utc)
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def f(a): return (f"{len(a)} 回 {(a.res>0).sum()} 勝 {(a.res<=0).sum()} 敗 {(a.res>0).mean():.0%} {a.res.sum():+.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切りまん中 {a.sp.median():.0f}") if len(a) else "0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
def prep(z, X):
    z = z[(z[f"valid_{X}"] == 1) & (z[f"rr_{X}"] >= 2)].copy(); z["res"] = (z[f"out_price_{X}"] - z.late_price) * z.sg * 100; z["sp"] = z[f"stop_pips_{X}"]; z["to"] = pd.to_datetime(z[f"out_utc_{X}"]); return z
lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); lk = lk[lk["count"] == "dride11_54"][["panel", "enter"]].rename(columns={"panel": "micro"})
z12 = prep(d[d.N == 12], "C"); q = lk.merge(pd.read_csv(V + "dride11_key.csv", comment="#"), on="micro").merge(z12, on="row"); assert len(q) == 54
q["seen"] = q.row.isin(set(pd.read_csv(V + "dride10_key.csv", comment="#").row))
print(q.sort_values("micro")[["micro", "side", "enter", "seen", "pos_R", "sp", "res", "out_reason_C"]].round(2).to_string(index=False))
for lab, a in (("54 枚の全部", q), ("dride10 の絵で先を見ていない回", q[~q.seen]), ("先を見た回", q[q.seen])):
    print(f"\n{lab}:")
    for v in ("yes", "no"): print(f"  入る={v}: " + f(a[a.enter == v]) + " | 重ならない: " + f(no(a[a.enter == v])))
print("\n待つ時間 × 進み具合(損切り C・2 倍以上。重ならない数):")
for N in (4, 6, 8, 12, 24):
    z = prep(d[d.N == N], "C")
    for lo, hi in ((-9, 0), (0, 0.25), (0.25, 0.5), (0.5, 1), (1, 99), (0.25, 99)):
        a = z[(z.pos_R >= lo) & (z.pos_R < hi)]; print(f"  {N:>2} 時間後 進み {lo}〜{hi}: " + f(a) + " | 重ならない: " + f(no(a)))
print("\n確かめ:私の「入る」は損切りが広い回に寄っている(まん中 54 と 31)。損切りの広さだけで分けた時と比べる")
m = q.sp.median()
for lab, a in ((f"損切り {m:.0f} 以上", q[q.sp >= m]), (f"損切り {m:.0f} 未満", q[q.sp < m])):
    print(f"  {lab}: " + f(a)); 
    for v in ("yes", "no"): print(f"     うち 入る={v}: " + f(a[a.enter == v]))
