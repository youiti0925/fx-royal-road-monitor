"""別ルートの実験(所有者 M651「理想通りに動いた時の値動きが…前触れというか、何かしらの動きがあったらこう動きするとか」)。王道の検証ではない。門は通っていない。
逆から見る:先に「理想の動き」を集め、その始まりの前に何があったかを絵で見る。
理想の動き = 10 pips の波(逆へ 10 pips 動くまでを 1 つの波とする)で、30 pips 以上を 120 分以内に進んだ波。つまり 10 pips も戻さずに 30 pips 以上進んだ動き。
始まり = その波の出発点(山・谷)。絵は 1 分足で、始まりの前 180 分〜後 90 分。時刻の順に等間隔で 12 回ずつ 2 枚(選ばない)。上げは上げ、下げは上下を返さずそのまま描く。
出力: tables/ideal.csv、docs/research/v8_timing116/ideal_1.png, ideal_2.png。期間 2022-02-11〜2024-01-31。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; Tm = T.astype("datetime64[m]").astype(np.int64)
t = .10; piv = []; d = 1; ext = H[0]; ei = 0
for i in range(1, len(C)):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: piv.append((ei, ext, 1)); d = -1; ext, ei = L[i], i
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: piv.append((ei, ext, -1)); d = 1; ext, ei = H[i], i
rows = []
for k in range(1, len(piv)):
    (i0, p0, k0), (i1, p1, _) = piv[k - 1], piv[k]; sg = -k0; size = (p1 - p0) * sg * 100; mins = Tm[i1] - Tm[i0]
    if size >= 30 and mins <= 120 and i0 > 200 and i0 + 100 < len(C) and Tm[i0] - Tm[i0 - 180] <= 200: rows.append(dict(i0=i0, time=T[i0], side=sg, size=size, mins=mins, p0=p0))
g = pd.DataFrame(rows); g.to_csv(R + "research_pdca/v8_timing116/tables/ideal.csv", index=False)
print(len(g), "回", g["size"].median(), g.mins.median(), (g.side == 1).mean()); print(g.groupby(pd.to_datetime(g.time).dt.to_period("Q")).size().to_dict())
x = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)]
for s in (0, 1):
    fig, ax = plt.subplots(3, 4, figsize=(22, 14))
    for a, r in zip(ax.ravel(), x.iloc[s * 12:s * 12 + 12].itertuples()):
        s0, s1 = r.i0 - 180, r.i0 + 90; xs = np.arange(s0, s1) - r.i0; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.5)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.4)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.4)
        a.axvline(0, color="b", lw=1); a.axhline(r.p0, color="b", lw=.5)
        a.set_title(f"{str(r.time)[:16]}UTC {'UP' if r.side==1 else 'DOWN'} {r.size:.0f}p in {r.mins}m", fontsize=10)
    fig.suptitle(f"ideal moves (>=30 pips without a 10-pip pullback, <=120 min): 12 evenly spaced of {len(g)}; blue = start"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/ideal_{s+1}.png", dpi=62); plt.close(fig)
