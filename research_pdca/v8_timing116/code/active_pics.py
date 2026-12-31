"""別ルートの実験(所有者 M651、M653)。王道の検証ではない。門は通っていない。
「もう大きく動いている時」(直前 20 分の幅が、ふだん=4 時間の 20 分幅の真ん中の 2.5 倍以上になった最初の足。前 60 分はそうでなかった)を全部集め、
時刻の順に等間隔で 24 回、線つきの 1 分足で描く(前 120 分〜後 60 分)。その後どちらへ行ったかを絵で見るため。選ばない。
線:赤=前の山、緑=前の谷(10 pips の波)、橙=20 分の平均、紫=60 分の平均、灰の点線=4 時間の高値・安値、青の縦線=その足。
出力: tables/active.csv、docs/research/v8_timing116/active_1.png, active_2.png。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].reset_index(drop=True)
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C); Tm = T.astype("datetime64[m]").astype(np.int64)
r20 = (m.BidHigh.rolling(20).max() - m.BidLow.rolling(20).min()); med = r20.rolling(240).median(); act = (r20 >= 2.5 * med).values
ma20 = pd.Series(C).rolling(20).mean().values; ma60 = pd.Series(C).rolling(60).mean().values
ev = [i for i in range(300, n - 100) if act[i] and not act[i - 60:i].any() and Tm[i] - Tm[i - 240] <= 260 and Tm[i + 60] - Tm[i] <= 70]
g = pd.DataFrame(dict(i=ev, time=T[ev], d20=np.sign(C[ev] - C[np.array(ev) - 20]), f30=(C[np.array(ev) + 30] - C[ev]) * 100, f60=(C[np.array(ev) + 60] - C[ev]) * 100))
import os; ONLY = os.environ.get("ONLY", "")   # ONLY=against:24 時間の流れと逆に動き出した回だけ描く(active_against_1/2.png)
if ONLY == "against":
    g = g[g.i > 1500]; g = g[[np.sign(C[i] - C[i - 1440]) != d for i, d in zip(g.i, g.d20)]].reset_index(drop=True)
else: g.to_csv(R + "research_pdca/v8_timing116/tables/active.csv", index=False)
print(len(g), "回")
t = .10; piv = []; d = 1; ext = H[0]; ei = 0
for i in range(1, n):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: piv.append((ei, ext, 1, i)); d = -1; ext, ei = L[i], i
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: piv.append((ei, ext, -1, i)); d = 1; ext, ei = H[i], i
ci = np.array([p[3] for p in piv])
x = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)]
for s in (0, 1):
    fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.iloc[s * 12:s * 12 + 12].itertuples()):
        s0, s1 = r.i - 120, r.i + 60; xs = np.arange(s0, s1) - r.i; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.6)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.5)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.plot(xs, ma20[s0:s1], color="orange", lw=1); a.plot(xs, ma60[s0:s1], color="purple", lw=1)
        k = np.searchsorted(ci, r.i)   # その足までに決まっていた山谷だけ
        for (j, p, kind, _) in piv[max(0, k - 6):k]: a.hlines(p, max(j - r.i, -120), 60, color="red" if kind == 1 else "green", lw=0.8, alpha=.7)
        a.axhline(H[r.i - 240:r.i].max(), color="gray", ls=":", lw=1); a.axhline(L[r.i - 240:r.i].min(), color="gray", ls=":", lw=1)
        a.axvline(0, color="b", lw=1.2); a.set_ylim(L[s0:s1].min() - .03, H[s0:s1].max() + .03)
        a.set_title(f"{str(r.time)[:16]}UTC last20m {'UP' if r.d20 > 0 else 'DOWN'} -> +30m {r.f30:+.0f}p +60m {r.f60:+.0f}p", fontsize=11)
    fig.suptitle(f"market just became active (20-min range >= 2.5x normal): 12 evenly spaced of {len(g)}. blue = that bar"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/active_{ONLY + "_" if ONLY else ""}{s+1}.png", dpi=60); plt.close(fig)
