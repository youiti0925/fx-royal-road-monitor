"""別ルートの実験(所有者 M650「絵で見てるよね？」)。王道の検証ではない。門は通っていない。
swings.py の θ=5 の波で、4 期間ともプラスだった形(前の波の 150% 超を逆へ動いた後、5 pips 切り返した所で入る)を、
勝ち・負けに分け、時刻の順に等間隔で 12 回ずつ、1 分足(前 120 分〜後 120 分)で描く。選ばない。
波の山谷=赤い折れ線、入る=青、利確(前の端)=緑、損切り(底)=赤の点線。env KIND=rev(既定)/ shallow(押し 25〜50%、段 1 以上)。"""
import glob, os, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "scripts"); import picture_gate; KIND = os.environ.get("KIND", "rev")
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")]
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = .05; piv = []; d = 1; ext = H[0]; ei = 0
for i in range(1, len(C)):
    if d == 1:
        if H[i] > ext: ext, ei = H[i], i
        elif L[i] <= ext - t: piv.append((ei, ext, 1, i)); d = -1; ext, ei = L[i], i
    else:
        if L[i] < ext: ext, ei = L[i], i
        elif H[i] >= ext + t: piv.append((ei, ext, -1, i)); d = 1; ext, ei = H[i], i
rows = []
for k in range(4, len(piv)):
    pi, pp, pk, ci = piv[k]; qi, qp, _, _ = piv[k - 1]; ri, rp, _, _ = piv[k - 2]; sg = -pk
    A = (qp - rp) * sg; B = (qp - pp) * sg
    if A <= 0 or ci + 130 > len(C) or ci < 130: continue
    r = B / A; n = 1 if (pp - piv[k - 2][1]) * sg > 0 and (qp - piv[k - 3][1]) * sg > 0 else 0
    if (KIND == "rev" and r < 1.5) or (KIND == "shallow" and not (.25 <= r < .5 and n >= 1)): continue
    e = pp + sg * t
    if (qp - e) * sg <= .005: continue
    res = None
    for i in range(ci + 1, min(ci + 4320, len(C))):
        if (L[i] <= pp) if sg == 1 else (H[i] >= pp): res = 0; break
        if (H[i] >= qp) if sg == 1 else (L[i] <= qp): res = 1; break
    if res is not None: rows.append((k, ci, sg, e, qp, pp, res, i - ci))
g = pd.DataFrame(rows, columns=["k", "ci", "sg", "e", "tp", "sl", "win", "bars"]); print(KIND, len(g), g.win.mean())
for win, nm in ((1, "win"), (0, "lose")):
    x = g[g.win == win].reset_index(drop=True); x = x.iloc[np.linspace(0, len(x) - 1, 12).round().astype(int)]
    fig, ax = plt.subplots(3, 4, figsize=(22, 14))
    for a, r in zip(ax.ravel(), x.itertuples()):
        s0, s1 = r.ci - 120, r.ci + 120; xs = np.arange(s0, s1) - r.ci; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.5)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.4)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.4)
        pv = [p for p in piv[max(0, r.k - 40):r.k + 1] if p[0] >= s0]; a.plot([p[0] - r.ci for p in pv], [p[1] for p in pv], color="red", lw=1, alpha=.7)
        a.axvline(0, color="b", lw=1); a.axhline(r.e, color="b", lw=.6); a.axhline(r.tp, color="g", ls="--", lw=1.2); a.axhline(r.sl, color="r", ls="--", lw=1.2)
        ok_rr = picture_gate.check(r.sg, r.e, r.sl, r.tp)[0]   # 利確が損切りの 2 倍に足りない回は「見送り」と出す(所有者 M543・M544)
        a.set_title(f"{'' if ok_rr else 'SKIP(<2x) '}{str(T[r.ci])[:16]} {'BUY' if r.sg==1 else 'SELL'} tp{abs(r.tp-r.e)*100:.0f}p sl5p end+{r.bars}m", fontsize=10, color="k" if ok_rr else "red")
    fig.suptitle(f"{KIND} {nm}: 12 evenly spaced of {len(g[g.win==win])} (1-min, zigzag 5 pips red)"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/swing_{KIND}_{nm}.png", dpi=62); plt.close(fig)
# 絵で見えた疑い(速い足の中だけで勝っている)を数える:切り返しが決まった足の高値−安値で分ける。
g["bar"] = [(H[c] - L[c]) * 100 for c in g.ci]; g["pips"] = np.where(g.win == 1, (g.tp - g.e).abs() * 100, -5) - .5
g["per"] = pd.cut(pd.Series(T[g.ci.values]), pd.to_datetime(["2022-02-10", "2022-08-11", "2023-02-11", "2023-08-11", "2024-02-02"]), labels=["P1", "P2", "P3", "P4"]).values
for lo, hi in ((0, 3), (3, 5), (5, 8), (8, 15), (15, 999)):
    x = g[(g.bar >= lo) & (g.bar < hi)]; print(f"決まった足の幅 {lo}〜{hi} pips: {len(x)}回 1回{x.pips.mean():+.2f} 合計{x.pips.sum():+.0f} 期間ごと {x.groupby('per', observed=True).pips.mean().round(2).tolist()}")
