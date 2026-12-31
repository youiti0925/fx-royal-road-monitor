"""別ルートの実験(所有者 M651、M653「線引いてもいいからね見づらかったら」)。王道の検証ではない。門は通っていない。
向きの前触れを絵で探す。理想の動き(ideal.csv)から、上げ 12 回・下げ 12 回を時刻の順に等間隔で取り(選ばない)、始まりの前 120 分〜後 40 分を 1 分足で描く。
線:赤=前の山、緑=前の谷(10 pips の波の山谷。始まりより前の 6 個)。橙=20 分の平均、紫=60 分の平均。灰の点線=直前 4 時間の高値・安値。青の縦線=始まり。
出力: docs/research/v8_timing116/ideal_up.png, ideal_down.png。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
ma20 = pd.Series(C).rolling(20).mean().values; ma60 = pd.Series(C).rolling(60).mean().values
t = .10; piv = []; d = 1; ext = H[0]; ei = 0
for i in range(1, len(C)):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: piv.append((ei, ext, 1)); d = -1; ext, ei = L[i], i
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: piv.append((ei, ext, -1)); d = 1; ext, ei = H[i], i
pi = np.array([p[0] for p in piv])
g = pd.read_csv(R + "research_pdca/v8_timing116/tables/ideal.csv")
for sg, nm in ((1, "up"), (-1, "down")):
    q = g[g.side == sg]; x = q.iloc[np.linspace(0, len(q) - 1, 12).round().astype(int)]
    fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.itertuples()):
        s0, s1 = r.i0 - 120, r.i0 + 40; xs = np.arange(s0, s1) - r.i0; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.6)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.5)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.plot(xs, ma20[s0:s1], color="orange", lw=1); a.plot(xs, ma60[s0:s1], color="purple", lw=1)
        k = np.searchsorted(pi, r.i0)
        for (j, p, kind) in piv[max(0, k - 6):k]:
            a.hlines(p, max(j - r.i0, -120), 40, color="red" if kind == 1 else "green", lw=0.8, alpha=.7)
        a.axhline(H[r.i0 - 240:r.i0].max(), color="gray", ls=":", lw=1); a.axhline(L[r.i0 - 240:r.i0].min(), color="gray", ls=":", lw=1)
        a.axvline(0, color="b", lw=1.2); a.set_ylim(L[s0:s1].min() - .03, H[s0:s1].max() + .03)
        a.set_title(f"{str(r.time)[:16]}UTC {nm.upper()} {r.size:.0f}p in {r.mins}m", fontsize=11)
    fig.suptitle(f"ideal {nm.upper()} moves: 12 evenly spaced of {len(q)}. red=prior highs, green=prior lows, orange=MA20, purple=MA60, dotted=4h high/low, blue=start"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/ideal_{nm}.png", dpi=60); plt.close(fig)
