"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride13:絵を先に読んで「入る」にした 46 回(dride11 の 33 + dride12 の 13)の、入った後まで描いた絵 46 枚を AI 本人が見て、負け 22 回を分けた(LOOKED_ALT.csv の dride13_46。後から見た感想)。
絵で見えた事「負け 22 回のうち 13 回は、一度進んでから全部返した」を受けて、降り方を並べて数える。入り方・損切り・利確の線は変えない。
降り方(どれも AI の仮の決め方。資料に無い):
 V0 そのまま / V1 損切り幅の 1 倍進んだら、損切りを入った値段へ / V2 1 倍で入った値段へ、2 倍で 1 倍の所へ(1 倍ずつ追う)
 V3 1.5 倍進んだら、損切りを 0.5 倍の所へ / V4 2 倍進んだら、損切りを 1 倍の所へ / V5 利確を損切りの 2 倍ちょうどにする
損切りを先に見る。出る側は買い Bid・売り Ask。寿命は元の入りから 10 日。費用は足さない(v9_maride の決まり)。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride13_46")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m1 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.to_numpy(); BH, BL, BC, AH, AL, AC = (m1[c].to_numpy() for c in ("BidHigh", "BidLow", "BidClose", "AskHigh", "AskLow", "AskClose"))
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
def sim(q, v):
    sg, e, sp = q.sg, q.late_price, q.stop_pips_C / 100; stop = e - sg * sp; tgt = e + sg * q.target_pips_C / 100
    if v == 5: tgt = e + sg * 2 * sp
    i0 = np.searchsorted(T, np.datetime64(q.t)); i1 = np.searchsorted(T, np.datetime64(pd.Timestamp(q.time_utc) + pd.Timedelta(days=10)))
    hi, lo, cl = (BH, BL, BC) if sg > 0 else (AH, AL, AC); best = 0.0
    for i in range(i0, i1):
        worst = lo[i] if sg > 0 else hi[i]; fav = hi[i] if sg > 0 else lo[i]
        if (worst - stop) * sg <= 0: return (stop - e) * sg * 100, T[i]
        if (fav - tgt) * sg >= 0: return (tgt - e) * sg * 100, T[i]
        best = max(best, (fav - e) * sg / sp); ns = stop
        if v == 1 and best >= 1: ns = e
        if v == 2 and best >= 1: ns = e + sg * (np.floor(best) - 1) * sp
        if v == 3 and best >= 1.5: ns = e + sg * 0.5 * sp
        if v == 4 and best >= 2: ns = e + sg * 1.0 * sp
        if (ns - stop) * sg > 0: stop = ns
    return (cl[i1 - 1] - e) * sg * 100, T[i1 - 1]
def f(a, c): r = a[c]; return f"{len(a):>3} 回 {(r>0).sum():>2} 勝 {(r<0).sum():>2} 敗 {(r==0).sum():>2} 分け {(r>0).mean():>4.0%} {r.sum():>+6.0f}(半年 " + " ".join(f"{a[a.h==x][c].sum():+.0f}" for x in HS) + ")"
def no(z, c):
    z = z.sort_values("t"); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q[c + "_to"])
    return z.loc[k]
rows = pd.read_csv(V + "dride13_rows.csv"); eye = d.merge(rows, on=["row", "N"]); assert len(eye) == 46
NAME = ["V0 そのまま", "V1 1 倍で入った値段へ", "V2 1 倍ずつ追う", "V3 1.5 倍で 0.5 倍へ", "V4 2 倍で 1 倍へ", "V5 利確を 2 倍ちょうど"]
def table(z, lab):
    z = z.copy(); print(f"\n{lab}")
    for v in range(6):
        o = [sim(q, v) for q in z.itertuples()]; z[f"v{v}"] = [x[0] for x in o]; z[f"v{v}_to"] = [x[1] for x in o]
        if v == 0 and "out_price_C" in z: assert abs(z.v0.sum() - ((z.out_price_C - z.late_price) * z.sg * 100).sum()) < 1, "V0 が元の表と合わない"
        print(f"  {NAME[v]:<14}: " + f(z, f"v{v}") + " | 重ならない " + f(no(z, f"v{v}"), f"v{v}"))
table(eye, "絵を先に読んで「入る」にした 46 回")
for N in (8, 12): table(d[(d.N == N) & (d.pos_R >= 0.25)], f"目で選ばない形:{N} 時間後に 4 分の 1 以上進んでいた回の全部")
