"""別ルートの実験(所有者 M648「波形どんなふうに見えてるの？」)。王道の検証ではない。門は通っていない。
小休みの組(流れと中くらいに同じ向き + 直前 15 分が静か、415 回)を、勝ち・負けに分け、時刻の順に等間隔で 12 回ずつ、1 分足(前 90 分〜後 45 分)で大きく描く。選ばない。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23].csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
d = pd.read_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv").merge(s[["id", "time_utc", "close", "line_px"]], on="id")
d = d[(d.eff240 > .37) & (d.eff240 <= .67) & (d.act15 <= .85)]; d["win"] = np.where(d.tf10 < d.ta10, 1, np.where(d.ta10 < d.tf10, 0, -1))
for win, nm in ((1, "win"), (0, "lose")):
    g = d[d.win == win].sort_values("time_utc").reset_index(drop=True); g = g.iloc[np.linspace(0, len(g) - 1, 12).round().astype(int)]
    fig, ax = plt.subplots(3, 4, figsize=(22, 14))
    for a, (_, r) in zip(ax.ravel(), g.iterrows()):
        t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
        w = m.loc[t - pd.Timedelta(minutes=90):t + pd.Timedelta(minutes=45)]; x = (w.index - t).total_seconds() / 60; up = w.c >= w.o
        a.vlines(x, w.l, w.h, color="k", lw=0.5)
        a.bar(x[up], (w.c - w.o)[up], bottom=w.o[up], width=0.7, color="white", edgecolor="k", lw=0.5)
        a.bar(x[~up], (w.o - w.c)[~up], bottom=w.c[~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.axvline(0, color="b", lw=1.2)
        for p in r.line_px.split(" / "):
            if p and abs(float(p) - e) < .4: a.axhline(float(p), color="orange", lw=1)
        a.axhline(e + 0.10 * sg, color="g", ls="--", lw=1); a.axhline(e - 0.10 * sg, color="r", ls="--", lw=1)
        a.set_title(f"{r.id} {r.jst[5:16]} {'BUY' if sg==1 else 'SELL'}", fontsize=10)
    fig.suptitle(f"rest group {nm}: 12 evenly spaced of {len(d[d.win==win])} (1-min, -90..+45)"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/rest_{nm}.png", dpi=62); plt.close(fig)
print((d.win == 1).sum(), (d.win == 0).sum())
