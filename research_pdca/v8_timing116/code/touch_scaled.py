"""別ルートの実験。王道の検証ではない。門は通っていない。
touch_count.py で分かった事(固定 7 pips の損切りは、足が大きい時に揺れで切られる)を直す:損切り・利確を「その時の足の大きさ u の何倍」で決める。
u = 線に触れる前の 1 分足 20 本の、高値−安値の平均。入る=線の値段。損切り=線の向こう a×u。利確=b×u。最長 240 分。費用 0.5。向きは表のまま。半年分。"""
import glob, numpy as np, pandas as pd
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); P = []
for r in t.itertuples():
    j, sg, ln = r.j, r.sg, r.line; u = (H[j - 20:j] - L[j - 20:j]).mean() * 100; e = ln if (O[j] - ln) * sg > 0 else O[j]; s = slice(j, j + 241)
    lo = ((L[s] - e) if sg == 1 else (e - H[s])) * 100; hi = ((H[s] - e) if sg == 1 else (e - L[s])) * 100; hi[0] = -99; P.append((r.t < "2022-12-01", u, lo, hi, (C[j + 240] - e) * sg * 100))
F = np.array([p[0] for p in P]); U = np.array([p[1] for p in P]); print(len(P), "回、u の 10/50/90%:", np.round(np.quantile(U, [.1, .5, .9]), 1))
for a in (2, 3, 5, 8):
    for b in (3, 5, 8, 12, 20):
        o = np.empty(len(P))
        for k, (_, u, lo, hi, end) in enumerate(P):
            sl, tp = a * u, b * u; x = np.argmax(lo <= -sl) if (lo <= -sl).any() else 999; y = np.argmax(hi >= tp) if (hi >= tp).any() else 999
            o[k] = (end if x == y == 999 else (-sl if x <= y else tp)) - .5
        print(f"  損切り {a}u 利確 {b:2d}u(損切りの真ん中 {a*np.median(U):.0f} pips): 前 勝{(o[F]>0).mean():.0%} 1回{o[F].mean():+.2f} 計{o[F].sum():+.0f} | 後 勝{(o[~F]>0).mean():.0%} 1回{o[~F].mean():+.2f} 計{o[~F].sum():+.0f}")
