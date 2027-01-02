"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride14:まだ絵に出ていない合図(4・6 時間後に進んでいた 34 回)を、入る前までの絵で AI 本人が先に読み(LOOKED_ALT.csv の dride14_34)、
dride13 で後から選んだ降り方(V3:損切り幅の 1.5 倍進んだら損切りを 0.5 倍の利へ)が、見ていない回でも効くかを数える。決まりは dride13_exit.py のまま。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride14_34")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.to_numpy(); BH, BL, BC, AH, AL, AC = (m1[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def sim(q, v):
    sg, e, sp = q.sg, q.late_price, q.stop_pips_C / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_C / 100
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); best = 0.0
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - stop) * sg <= 0: return (stop - e) * sg * 100, T[i]
        if (fav - tgt) * sg >= 0: return (tgt - e) * sg * 100, T[i]
        best = max(best, (fav - e) * sg / sp)
        if v == 3 and best >= 1.5 and (e + sg * 0.5 * sp - stop) * sg > 0: stop = e + sg * 0.5 * sp
    return (cl[i1 - 1] - e) * sg * 100, T[i1 - 1]
def f(a, c): r = a[c]; return (f"{len(a):>3} 回 {(r>0).sum():>2} 勝 {(r<=0).sum():>2} 敗 {(r>0).mean():>4.0%} {r.sum():>+6.0f}(半年 " + " ".join(f"{a[a.h==x][c].sum():+.0f}" for x in HS) + f")損切り {a.stop_pips_C.median():.0f}") if len(a) else "  0 回"
def no(z, c):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q[c + "_to"])
    return z.loc[k]
lk = pd.read_csv(R + "research_pdca/v8_timing116/tables/LOOKED_ALT.csv"); a = lk[lk["count"] == "dride14_34"][["panel", "enter"]].rename(columns={"panel": "micro"})
q = a.merge(pd.read_csv(V + "dride14_key.csv", comment="#"), on="micro").merge(d, on=["row", "N"]); assert len(q) == 34
for v in (0, 3):
    o = [sim(x, v) for x in q.itertuples()]; q[f"v{v}"] = [y[0] for y in o]; q[f"v{v}_to"] = [y[1] for y in o]
assert abs(q.v0.sum() - ((q.out_price_C - q.late_price) * q.sg * 100).sum()) < 1
print(q.sort_values("micro")[["micro", "N", "side", "enter", "stop_pips_C", "pos_R", "v0", "v3", "out_reason_C"]].round(1).to_string(index=False))
print("\nまだ絵に出ていなかった 34 回(先に書いた答え):")
for e in ("yes", "no"):
    z = q[q.enter == e]
    print(f"  入る={e} そのまま           : " + f(z, "v0") + " | 重ならない " + f(no(z, "v0"), "v0"))
    print(f"  入る={e} 1.5 倍で 0.5 倍の利へ: " + f(z, "v3") + " | 重ならない " + f(no(z, "v3"), "v3"))
print("\n絵で先に読んだ全部(dride11 の 54 + dride12 の 24 + dride14 の 34 = 112 枚)の「入る」:")
al = []
for cnt, key, N in (("dride11_54", "dride11_key.csv", 12), ("dride12_24", "dride12_key.csv", 8)):
    b = lk[lk["count"] == cnt][["panel", "enter"]].rename(columns={"panel": "micro"}).merge(pd.read_csv(V + key, comment="#"), on="micro"); b["N"] = N; al.append(b.merge(d, on=["row", "N"]))
al = pd.concat(al + [q.drop(columns=["v0", "v3", "v0_to", "v3_to"])])
for v in (0, 3):
    o = [sim(x, v) for x in al.itertuples()]; al[f"v{v}"] = [y[0] for y in o]; al[f"v{v}_to"] = [y[1] for y in o]
for e in ("yes", "no"):
    z = al[al.enter == e]
    print(f"  入る={e} そのまま           : " + f(z, "v0") + " | 重ならない " + f(no(z, "v0"), "v0"))
    print(f"  入る={e} 1.5 倍で 0.5 倍の利へ: " + f(z, "v3") + " | 重ならない " + f(no(z, "v3"), "v3"))
