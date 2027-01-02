"""別ルートの実験(所有者 M644「入り方、勢い、利確のタイミング…規則性見てよ」)。王道の検証ではない。
1 日分の場面(すぐ入る、±10 pips)を 1 分足で大きくして並べる:入る 30 分前〜60 分後。勝ち・負けに分け、時刻の順、選ばない。
青の縦線 = 入る足、橙 = 場面の線、緑の点線 = +10、赤の点線 = −10。"""
import glob, os, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; DAY = os.environ.get("DAY", "2023-02-10")
m = pd.read_csv(R + f"data/ohlc/fxcm_m1/USDJPY_m1_{DAY[:4]}.csv.gz"); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.set_index(tc).sort_index()
m = m.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c"))[["o", "h", "l", "c"]]
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_5days.csv", comment="#", dtype=str, keep_default_na=False)
h = pd.read_csv(R + "research_pdca/v8_timing116/tables/hints.csv"); h = h[h.day == DAY][["id", "win"]].merge(s, on="id").sort_values("time_utc")
for win, nm in ((1, "win"), (0, "lose")):
    g = h[h.win == win].reset_index(drop=True)
    for k in range(0, len(g), 12):
        fig, ax = plt.subplots(3, 4, figsize=(20, 13))
        for a in ax.ravel(): a.axis("off")
        for a, (_, r) in zip(ax.ravel(), g.iloc[k:k + 12].iterrows()):
            a.axis("on"); t = pd.Timestamp(r.time_utc); sg = 1 if r.side == "買い" else -1; e = float(r.close)
            w = m.loc[t - pd.Timedelta(minutes=30):t + pd.Timedelta(minutes=60)]
            x = (w.index - t).total_seconds() / 60; up = w.c >= w.o
            a.vlines(x, w.l, w.h, color="k", lw=0.6)
            a.bar(x[up], (w.c - w.o)[up], bottom=w.o[up], width=0.7, color="white", edgecolor="k", lw=0.5)
            a.bar(x[~up], (w.o - w.c)[~up], bottom=w.c[~up], width=0.7, color="k", edgecolor="k", lw=0.5)
            a.axvline(-0.5, color="b", lw=1)
            for p in r.line_px.split(" / "):
                if p and abs(float(p) - e) < 0.4: a.axhline(float(p), color="orange", lw=1)
            a.axhline(e + 0.10 * sg, color="g", ls="--", lw=1); a.axhline(e - 0.10 * sg, color="r", ls="--", lw=1)
            a.set_title(f"{r.id} {r.time_jst[11:]} {'BUY' if sg==1 else 'SELL'} kind{r.types}", fontsize=10)
        fig.suptitle(f"1min zoom {nm} {k+1}-{min(k+12,len(g))} of {len(g)} ({DAY})"); fig.tight_layout()
        fig.savefig(R + f"docs/research/v8_timing116/z{DAY}_{nm}_{k//12+1:02d}.png", dpi=62); plt.close(fig)
