"""別ルートの実験(所有者 M654)。王道の検証ではない。門は通っていない。
flow_daily.csv の「15 時・15 日」の売買 491 回から、時刻の順に等間隔で 24 回(選ばない)を描く。15 分足、入る 3 日前〜閉じた後 6 時間。
青の縦線=入る、黒の縦線=24 時間後に閉じる。緑/赤の横線=入った値段(緑=買い、赤=売り)。紫=24 時間の平均(15 分足 96 本)。題に結果の pips と、持っている間に一番逆へ行った pips。
出力: docs/research/v8_timing116/flow_1.png, flow_2.png。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f") + pd.Timedelta(hours=9); m = m.sort_values(tc); m = m[(m[tc] >= "2022-02-11") & (m[tc] < "2024-02-01")].set_index(tc)
b = m.resample("15min").agg(dict(BidOpen="first", BidHigh="max", BidLow="min", BidClose="last")).dropna(); b["ma"] = b.BidClose.rolling(96).mean()
g = pd.read_csv(R + "research_pdca/v8_timing116/tables/flow_daily.csv", parse_dates=["t"]); g = g[(g.H == 15) & (g.N == 15)].reset_index(drop=True)
x = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)]
for s in (0, 1):
    fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.iloc[s * 12:s * 12 + 12].itertuples()):
        i0 = b.index.searchsorted(r.t); q = b.iloc[max(0, i0 - 288):i0 + 96 + 24]; xs = np.arange(len(q)) - min(288, i0); up = q.BidClose >= q.BidOpen
        a.vlines(xs, q.BidLow, q.BidHigh, color="k", lw=0.6)
        a.bar(xs[up], (q.BidClose - q.BidOpen)[up], bottom=q.BidOpen[up], width=0.7, color="white", edgecolor="k", lw=0.5)
        a.bar(xs[~up], (q.BidOpen - q.BidClose)[~up], bottom=q.BidClose[~up], width=0.7, color="k", edgecolor="k", lw=0.5)
        a.plot(xs, q.ma, color="purple", lw=1); e = m.BidClose.asof(r.t); h = m.loc[r.t:r.t + pd.Timedelta(hours=24)]
        mae = ((h.BidLow.min() - e) if r.sg > 0 else (e - h.BidHigh.max())) * 100
        a.axvline(0, color="b", lw=1.2); a.axvline(96, color="k", lw=1); a.axhline(e, color="green" if r.sg > 0 else "red", lw=1)
        a.set_title(f"{str(r.t)[:16]}JST {'BUY' if r.sg > 0 else 'SELL'} result {r.r:+.0f}p worst {mae:+.0f}p", fontsize=11, color="k" if r.r > 0 else "red")
    fig.suptitle(f"15-day flow, enter 15:00 JST, exit 24h later: 12 evenly spaced of {len(g)} (15-min bars). blue=enter, black=exit, purple=24h average"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/flow_{s+1}.png", dpi=60); plt.close(fig)
