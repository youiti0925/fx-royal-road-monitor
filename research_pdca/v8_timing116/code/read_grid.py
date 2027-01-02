"""別ルートの実験(所有者 M662「絵を見て数字を決めて」)。王道の検証ではない。門は通っていない。
read_numbers.py の絵 24 枚で見えた事を、半年分の全部の場面で確かめて数字を決める。
絵で見えた事:(1) 伸びた回は、線まで戻って、線を越えても 5 pips くらいまでで、10 分くらいで返している。(2) だめな回は、線を 10 pips 以上越えて、30 分たっても戻り続けている。
入り方 = 合図の後 30 分以内に線まで戻ったら線の値段で入る(窓を越えて開いた時は始値)。向きは表のまま。費用 0.5。同じ足で損切りと利確なら損切り。最長 120 分。
出す物:損切り(線の向こう何 pips)× 利確(何 pips)の表、前半・後半。入った後 N 分で +X 未満なら降りる形も。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C)
d = pd.read_csv(R + "research_pdca/v8_timing116/tables/read_numbers.csv", dtype={"id": str}); P = []
for r in d.itertuples():
    i, sg = r.i, r.sg; j = None
    for k in range(i + 1, i + 31):
        if ((L[k] if sg == 1 else H[k]) - r.line) * sg <= 0: j = k; break
    if j is None: continue
    e = r.line if (O[j] - r.line) * sg > 0 else O[j]; s = slice(j, j + 121)
    lo = ((L[s] - e) if sg == 1 else (e - H[s])) * 100; hi = ((H[s] - e) if sg == 1 else (e - L[s])) * 100; cl = (C[s] - e) * sg * 100
    lo[0] = min(lo[0], 0); hi[0] = 0 if (O[j] - r.line) * sg > 0 else hi[0]   # 入った足:入る前の伸びは数えない(線に触れた後しか分からないので、利確には使わない)
    P.append((r.t < "2022-12-01", lo, hi, cl))
print(len(P), "回(線まで戻った)/", len(d)); F = np.array([p[0] for p in P]); LO = np.array([p[1] for p in P]); HI = np.array([p[2] for p in P]); CL = np.array([p[3] for p in P])
def run(sl, tp, gn=None, gx=None):
    out = np.empty(len(P))
    for a in range(len(P)):
        lo, hi, cl = LO[a], HI[a], CL[a]; s_ = np.argmax(lo <= -sl) if (lo <= -sl).any() else 999; t_ = np.argmax(hi[1:] >= tp) + 1 if (hi[1:] >= tp).any() else 999
        g_ = gn if gn is not None and cl[gn] < gx else 999; f = min(s_, t_, g_)
        out[a] = cl[120] if f == 999 else (-sl if s_ == f else (cl[gn] if g_ == f and g_ < t_ else tp))
    return out - .5
print("損切り(線の向こう) × 利確:前半 勝率 1回 計 | 後半")
for sl in (3, 5, 7, 10, 15):
    for tp in (5, 10, 15, 20, 30):
        o = run(sl, tp); print(f"  損切り{sl:2d} 利確{tp:2d}: 前 {(o[F]>0).mean():.0%} {o[F].mean():+.2f} {o[F].sum():+.0f} | 後 {(o[~F]>0).mean():.0%} {o[~F].mean():+.2f} {o[~F].sum():+.0f}")
print("入って N 分で +X 未満なら降りる(損切り 7・利確 20)")
for gn in (5, 10, 15, 20):
    for gx in (0, 2, 4):
        o = run(7, 20, gn, gx); print(f"  {gn:2d}分 +{gx}: 前 {(o[F]>0).mean():.0%} {o[F].mean():+.2f} {o[F].sum():+.0f} | 後 {(o[~F]>0).mean():.0%} {o[~F].mean():+.2f} {o[~F].sum():+.0f}")
print("線を一番越えた深さ別(120 分):その後、入った値段から +10 に届いた割合 / 120 分後の位置の真ん中")
mae = -LO.min(1)
for a, b in ((0, 2), (2, 5), (5, 8), (8, 12), (12, 20), (20, 999)):
    k = (mae >= a) & (mae < b); print(f"  {a}〜{b} pips: {k.sum()} 回 ({k.mean():.0%})、最後 {np.median(CL[k, 120]):+.1f}")
print("入って 10 分後の位置別 → 120 分後までに +15 が先か −7(10 分後の位置から数えず、入った値段から)が先か")
for a, b in ((-99, -5), (-5, -2), (-2, 0), (0, 2), (2, 5), (5, 99)):
    k = (CL[:, 10] >= a) & (CL[:, 10] < b); fut = CL[k, 120] - CL[k, 10]; print(f"  10 分後 {a}〜{b}: {k.sum()} 回、その後 110 分の動きの真ん中 {np.median(fut):+.1f}、平均 {fut.mean():+.2f}、上がった割合 {(fut>0).mean():.0%}")
