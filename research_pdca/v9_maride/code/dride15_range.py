"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride15:dride14 の 34 回の入った後の絵を AI 本人が全部見た(LOOKED_ALT.csv の dride15_34。後から見た感想)。
絵で見えた事 2 つを、全部の回で数字の列にして比べる(止める条件にはしない。AI の仮の決め方):
 (1) 負けは「もみ合いの中で、損切りがふだんの値動きより小さい」→ 列 A = 損切り幅 ÷ 入る前 24 時間分(1 分足 1,440 本。週末はまたぐ)の高値と安値の幅
 (2) 勝ちは「もみ合いをもう抜けた後」→ 列 B = 入る値段が、入る前 24 時間の幅のどこにあるか(思った方の端が 1、反対の端が 0)
入り方は今までと同じ(元の入りの N 時間後に、進んでいれば入る・損切り C・2 倍以上)。"""
import sys, glob, pandas as pd, numpy as np
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "research_pdca/v8_timing116/code"); import pic_first
pic_first.require("dride15_34")
V = R + "research_pdca/v9_maride/tables/"; HS = ("22/2-7", "22/8-23/1", "23/2-7", "23/8-24/1")
m1 = pd.concat([pd.read_csv(f, usecols=["DateTime", "BidHigh", "BidLow"]) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); m1["t"] = pd.to_datetime(m1.DateTime, format="%m/%d/%Y %H:%M:%S.%f"); m1 = m1[m1.t < "2024-02-01"].sort_values("t").reset_index(drop=True)
T = m1.t.to_numpy(); H = m1.BidHigh.to_numpy(); L = m1.BidLow.to_numpy()
d = pd.concat([pd.read_csv(V + "dride10_late.csv", comment="#"), pd.read_csv(V + "dride11_late.csv", comment="#")]); d = d[(d.alive == 1) & (d.valid_C == 1) & (d.rr_C >= 2) & (d.pos_R >= 0.25)].copy()
d["sg"] = np.where(d.side.str.upper() == "BUY", 1, -1); d["t"] = pd.to_datetime(d.late_utc); d["p"] = (d.out_price_C - d.late_price) * d.sg * 100
d["h"] = np.select([d.t < "2022-08-01", d.t < "2023-02-01", d.t < "2023-08-01"], ["22/2-7", "22/8-23/1", "23/2-7"], "23/8-24/1")
A, Bc = [], []
for q in d.itertuples():
    i1 = np.searchsorted(T, np.datetime64(q.t)); i0 = max(i1 - 1440, 0); hi, lo = H[i0:i1].max(), L[i0:i1].min(); w = max(hi - lo, 1e-9)
    A.append(q.stop_pips_C / 100 / w); Bc.append((q.late_price - lo) / w if q.sg > 0 else (hi - q.late_price) / w)
d["A"], d["B"] = A, Bc
def f(a): return f"{len(a):>3} 回 {(a.p>0).sum():>2} 勝 {(a.p<=0).sum():>2} 敗 {(a.p>0).mean():>4.0%} {a.p.sum():>+6.0f}" if len(a) else "  0 回" + " " * 24
def no(z):
    z = z.sort_values("t").reset_index(drop=True); free = pd.Timestamp("2000-01-01"); k = []
    for i, q in z.iterrows():
        if q.t >= free: k.append(i); free = pd.Timestamp(q.out_utc_C)
    return z.loc[k]
print("進んでいた回(損切り幅の 4 分の 1 以上)の全部。重ならない数え方")
for N in sorted(d.N.unique()):
    z = d[d.N == N]; print(f"\n=== {N} 時間後:全部 {f(no(z))} 損切りのまん中 {z.stop_pips_C.median():.0f} ===")
    for lab, c, ths in (("A 損切り÷24 時間の幅", "A", (0.2, 0.3, 0.4)), ("B 24 時間の幅の中の位置", "B", (0.7, 0.85, 1.0))):
        print(f"  {lab}: " + " | ".join(f"{th} 以下 {f(no(z[z[c] <= th]))} / 上 {f(no(z[z[c] > th]))}" for th in ths))
    a = z[(z.A > 0.3) & (z.B > 0.85)]; print("  A>0.3 かつ B>0.85: " + f(no(a)) + " 半年 " + " ".join(f"{no(a[a.h==x]).p.sum():+.0f}" if len(a[a.h==x]) else "0" for x in HS) + f" 損切りのまん中 {a.stop_pips_C.median():.0f}")
