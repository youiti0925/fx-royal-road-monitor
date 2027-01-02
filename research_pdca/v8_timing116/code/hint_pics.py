"""別ルートの実験(所有者 M645)。王道の検証ではない。門は通っていない。
数字で残った組を、選ばずに(時刻の順に等間隔で 12 回)絵にする。5 分足(前 4 時間〜後 1.5 時間)。線=橙、入る=青、+10 緑、−10 赤。
組:A=流れと中くらいに同じ向き かつ 直前 15 分が静か / B=流れが強すぎる(伸びきり) / C=入って 3 分で +10 以上走った。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23].csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
f5 = m.resample("5min", label="right", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False)
d = pd.read_csv(R + "research_pdca/v8_timing116/tables/wave_halfyear.csv").merge(s[["id", "time_utc", "close", "line_px"]], on="id")
d["win"] = np.where(d.tf10 < d.ta10, "W", np.where(d.ta10 < d.tf10, "L", "-"))
G = dict(A=d[(d.eff240 > .37) & (d.eff240 <= .67) & (d.act15 <= .85)], B=d[d.eff240 > .67], C=d[d.c3 >= 10])
for nm, g in G.items():
    g = g.sort_values("time_utc").reset_index(drop=True); g = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)]
    for k in (0, 12):
        fig, ax = plt.subplots(3, 4, figsize=(20, 13))
        for a, (_, r) in zip(ax.ravel(), g.iloc[k:k + 12].iterrows()):
            t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
            w = f5.loc[t - pd.Timedelta(minutes=240):t + pd.Timedelta(minutes=90)]; x = (w.index - t).total_seconds() / 60; up = w.c >= w.o
            a.vlines(x, w.l, w.h, color="k", lw=0.6)
            a.bar(x[up], (w.c - w.o)[up], bottom=w.o[up], width=3.6, color="white", edgecolor="k", lw=0.6)
            a.bar(x[~up], (w.o - w.c)[~up], bottom=w.c[~up], width=3.6, color="k", edgecolor="k", lw=0.6)
            a.axvline(0, color="b", lw=1.2)
            for p in r.line_px.split(" / "):
                if p and abs(float(p) - e) < .6: a.axhline(float(p), color="orange", lw=1)
            a.axhline(e + 0.10 * sg, color="g", ls="--", lw=1); a.axhline(e - 0.10 * sg, color="r", ls="--", lw=1)
            a.set_title(f"{r.id} {r.jst[5:16]} {'BUY' if sg==1 else 'SELL'} {r.win} eff{r.eff240:.2f} act{r.act15:.2f} c3={r.c3:+.0f}", fontsize=10)
        fig.suptitle(f"group {nm}  {k+1}-{k+12} of 24 (evenly spaced from {len(G[nm])})"); fig.tight_layout()
        fig.savefig(R + f"docs/research/v8_timing116/hint_{nm}_{k//12+1}.png", dpi=62); plt.close(fig)
