"""別ルートの実験。勝ち 12・負け 12 を選ばずに(番号順に等間隔で)取り、入る前 90 分〜後 60 分の 1 分足を並べる。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.read_csv(R + "data/ohlc/fxcm_m1/USDJPY_m1_2023.csv.gz"); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
h = pd.read_csv(R + "research_pdca/v8_timing116/tables/hints.csv"); h = h[h.day == "2023-02-10"].merge(s, on="id")
for win, nm in ((1, "win"), (0, "lose")):
    g = h[h.win == win]; g = g.iloc[np.linspace(0, len(g) - 1, 12).astype(int)]
    fig, ax = plt.subplots(3, 4, figsize=(16, 9))
    for a, (_, r) in zip(ax.ravel(), g.iterrows()):
        t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
        w = m.loc[t - pd.Timedelta(minutes=90):t + pd.Timedelta(minutes=60)]
        x = (w.index - t).total_seconds() / 60
        a.vlines(x, w.BidLow, w.BidHigh, color="gray", lw=0.6); a.plot(x, w.BidClose, color="k", lw=0.8)
        a.axvline(0, color="b", lw=1)
        for p in r.line_px.split(" / "):
            if p: a.axhline(float(p), color="orange", lw=1)
        a.axhline(e + 0.10 * sg, color="g", ls="--", lw=0.8); a.axhline(e - 0.10 * sg, color="r", ls="--", lw=0.8)
        a.set_title(f"{r.id} {r.time_jst[11:]} {'BUY' if sg==1 else 'SELL'} type {r.types} nth {r.min_nth}", fontsize=9)
    fig.suptitle(f"{nm} 12 (blue = entry, orange = line, green = +10, red = -10)"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/sheet_{nm}.png", dpi=70)
