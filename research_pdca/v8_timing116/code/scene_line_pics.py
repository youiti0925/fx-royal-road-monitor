"""別ルートの実験(当初の話。所有者 M630、M653「線引いてもいいからね」、M657「絵でみてる？」)。王道の検証ではない。門は通っていない。
半年分の場面(すぐ入る、±10 pips。use_hints.csv の x0)から、勝ち 12 回・負け 12 回を時刻の順に等間隔で取り(選ばない)、線つきの 1 分足で描く。入る前 120 分〜後 45 分。
線:青の太線=場面の線(scenes_halfyear の line_px 全部)、赤=前の山、緑=前の谷(10 pips の波、入る足までに決まった物)、橙=20 分平均、紫=60 分平均、灰点線=4 時間の高値・安値。
青の縦線=入る足。緑/赤の点線=+10 / −10 pips。上下はそのまま(買いは BUY、売りは SELL と題に書く)。
出力: docs/research/v8_timing116/scene_win.png, scene_lose.png。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C)
ma20 = pd.Series(C).rolling(20).mean().values; ma60 = pd.Series(C).rolling(60).mean().values
t = .10; piv = []; d = 1; ext = H[0]; ei = 0
for i in range(1, n):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: piv.append((ei, ext, 1, i)); d = -1; ext, ei = L[i], i
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: piv.append((ei, ext, -1, i)); d = 1; ext, ei = H[i], i
ci = np.array([p[3] for p in piv])
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
u = pd.read_csv(R + "research_pdca/v8_timing116/tables/use_hints.csv", dtype={"id": str}); g = s.merge(u, on="id"); g["t"] = pd.to_datetime(g.time_utc); g = g.sort_values("t")
for nm, q in (("win", g[g.x0 > 0]), ("lose", g[g.x0 < 0])):
    x = q.iloc[np.linspace(0, len(q) - 1, 12).round().astype(int)]
    fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.itertuples()):
        i = np.searchsorted(T, np.datetime64(r.t)) - 1; e = float(r.close); sg = 1 if r.side == "買い" else -1   # 入る値段 = 5 分足が閉じた時(1 分前の足の終値)
        s0, s1 = i - 120, i + 45; xs = np.arange(s0, s1) - i; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.6)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.5)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.plot(xs, ma20[s0:s1], color="orange", lw=1); a.plot(xs, ma60[s0:s1], color="purple", lw=1)
        lo, hi = L[s0:s1].min() - .04, H[s0:s1].max() + .04
        k = np.searchsorted(ci, i)
        for (j, p, kind, _) in piv[max(0, k - 6):k]:
            if lo < p < hi: a.hlines(p, max(j - i, -120), 45, color="red" if kind == 1 else "green", lw=0.8, alpha=.7)
        for p in [float(v) for v in r.line_px.split(" / ") if v.strip()]:
            if lo < p < hi: a.axhline(p, color="blue", lw=1.6, alpha=.6)
        a.axhline(H[i - 240:i].max(), color="gray", ls=":", lw=1); a.axhline(L[i - 240:i].min(), color="gray", ls=":", lw=1)
        a.axvline(0, color="b", lw=1.2); a.axhline(e + .10 * sg, color="green", ls="--", lw=.8); a.axhline(e - .10 * sg, color="red", ls="--", lw=.8); a.set_ylim(lo, hi)
        a.set_title(f"{r.id} {str(r.t)[:16]}UTC {'BUY' if sg == 1 else 'SELL'} {r.types[:18]}", fontsize=11)
    fig.suptitle(f"half-year scenes, immediate entry, {nm.upper()}: 12 evenly spaced of {len(q)}. thick blue = scene line(s), red/green = prior highs/lows, dashed = +10/-10"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/scene_{nm}.png", dpi=60); plt.close(fig)
