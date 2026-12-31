"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride12:(1) dride11 で効いた読み方を、8 時間後の、まだ見ていない 24 回の絵で先に読んで確かめる(LOOKED_ALT.csv の dride12_24)。
(2) 読み方を数字の列にした表(dride12_path.csv)で、私の答えと合う列を探し、全部の時間で並べる。AI 本人が数える。"""
import sys, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride12_24")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
base = pd.read_csv(V + "dride5_result.csv")[["row", "sg"]]
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[d.alive == 1].merge(base, on="row").merge(pd.read_csv(V + "dride12_path.csv", comment="#").drop(columns="pos_R"), on=["row", "N"], how="left")
d["t"] = pd.to_datetime(d.late_utc); d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
d = d[(d.valid_C == 1) & (d.rr_C >= 2)].copy(); d["res"] = (d.out_price_C - d.late_price) * d.sg * 100; d["sp"] = d.stop_pips_C; d["to"] = pd.to_datetime(d.out_utc_C)
def f(a): return (f"{len(a):>3} 回 {(a.res>0).sum():>2} 勝 {(a.res<=0).sum():>2} 敗 {(a.res>0).mean():>4.0%} {a.res.sum():>+6.0f}(半年 " + " ".join(f"{a[a.h==x].res.sum():+.0f}" for x in HS) + f")損切り {a.sp.median():.0f}") if len(a) else "  0 回"
def no(z):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = q.to
    return z.loc[k]
lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); 
def look(cnt, key, N):
    a = lk[lk["count"] == cnt][["panel", "enter"]].rename(columns={"panel": "micro"}); return a.merge(pd.read_csv(V + key, comment="#"), on="micro").merge(d[d.N == N], on="row")
q = look("dride12_24", "dride12_key.csv", 8); assert len(q) == 24
C = ["pos_R", "mfe_R", "giveback", "hours_since_mfe", "rng90_R", "move90_R", "max_adverse_swing_R", "flips60", "jump15_R"]
print(q.sort_values("micro")[["micro", "side", "enter", "sp", "res", "out_reason_C"] + C[:4]].round(2).to_string(index=False))
print("\n8 時間後のまだ見ていない 24 枚(先に書いた答え):")
for v in ("yes", "no"): print(f"  入る={v}: " + f(q[q.enter == v]) + " | 重ならない " + f(no(q[q.enter == v])))
q11 = look("dride11_54", "dride11_key.csv", 12); both = pd.concat([q, q11]); print("\ndride11 の 54 枚と合わせた 78 枚:")
for v in ("yes", "no"): print(f"  入る={v}: " + f(both[both.enter == v]) + " | 重ならない " + f(no(both[both.enter == v])))
print("\n私の答え(78 枚)と列のまん中:"); print(both.groupby("enter")[C + ["sp"]].median().round(2).to_string())
print("\n読み方を数字にした列(一番進んだ所から返した割合 giveback)。進みが 4 分の 1 以上の回を、返した割合で分ける(損切り C・2 倍以上):")
for N in (4, 6, 8, 12, 24, 48):
    z = d[(d.N == N) & (d.pos_R >= 0.25)]
    for lo, hi in ((0, 0.2), (0.2, 0.35), (0.35, 0.5), (0.5, 9), (0, 0.35), (0, 0.45)):
        a = z[(z.giveback >= lo) & (z.giveback < hi)]; print(f"  {N:>2} 時間後 返し {lo}〜{hi}: " + f(a) + " | 重ならない " + f(no(a)))
print("\n私の答えと「返し 0.45 未満」の一致(78 枚):", ((both.enter == "yes") == (both.giveback < 0.45)).sum(), "/ 78")
