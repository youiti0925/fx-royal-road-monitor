"""別ルートの実験(所有者 M639「絵見てないのにヒントみえるの？」)。王道の検証ではない。
2023-02-10 の 116 回(すぐ入る、±10 pips)を、勝ち・負けに分けて、時刻の順に 8 回ずつ 1 枚に並べる。選ばない。
1 回 = 5 分足(入る前 4 時間〜後 1.5 時間)、場面の線(橙)、入る足(青の縦線)、+10(緑の点線)・−10(赤の点線)。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23].csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
f5 = m.resample("5min", label="right", closed="left").agg(dict(o="first", h="max", l="min", c="last")).dropna()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
import os; DAY = os.environ.get("DAY","2023-02-10")
h = pd.read_csv(R + "research_pdca/v8_timing116/tables/hints.csv"); h = h[h.day == __import__("os").environ.get("DAY","2023-02-10")][["id", "win"]].merge(s, on="id").sort_values("time_utc")
for win, nm in ((1, "win"), (0, "lose")):
    g = h[h.win == win].reset_index(drop=True)
    for k in range(0, len(g), 12):
        fig, ax = plt.subplots(3, 4, figsize=(20, 13))
        for a in ax.ravel(): a.axis("off")
        for a, (_, r) in zip(ax.ravel(), g.iloc[k:k + 12].iterrows()):
            a.axis("on"); t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
            w = f5.loc[t - pd.Timedelta(minutes=240):t + pd.Timedelta(minutes=90)]
            x = (w.index - t).total_seconds() / 60; up = w.c >= w.o
            a.vlines(x, w.l, w.h, color="k", lw=0.6)
            a.bar(x[up], (w.c - w.o)[up], bottom=w.o[up], width=3.6, color="white", edgecolor="k", lw=0.6)
            a.bar(x[~up], (w.o - w.c)[~up], bottom=w.c[~up], width=3.6, color="k", edgecolor="k", lw=0.6)
            a.axvline(0, color="b", lw=1.2)
            for p in r.line_px.split(" / "):
                if p: a.axhline(float(p), color="orange", lw=1)
            a.axhline(e + 0.10 * sg, color="g", ls="--", lw=1); a.axhline(e - 0.10 * sg, color="r", ls="--", lw=1)
            a.set_title(f"{r.id} {r.time_jst[11:]} {'BUY' if sg==1 else 'SELL'} kind{r.types} nth{r.min_nth} H4same:{'o' if r.h4_same=='○' else 'x'}", fontsize=10)
        fig.suptitle(f"{nm} {k+1}-{min(k+12,len(g))} of {len(g)}  ({DAY}, entry=blue, line=orange, +10 green, -10 red)"); fig.tight_layout()
        fig.savefig(R + f"docs/research/v8_timing116/d{DAY}_{nm}_{k//12+1:02d}.png", dpi=62); plt.close(fig)
