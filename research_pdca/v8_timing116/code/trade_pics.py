"""別ルートの実験。王道の検証ではない。門は通っていない。
数える前に見る絵:1 回ずつ、入った所・損切り・利確・降りた所を描く。半年分の場面、向きは表のまま。
形(絵から決めた数字、read_grid.py):合図の後 30 分以内に線まで戻ったら線の値段で入る。損切り=線の向こう 7 pips。利確=20 pips。最長 120 分。
時刻の順に等間隔で 24 回(勝ち負けで選ばない)。1 分足、入る 60 分前〜入った後 120 分。売りは上下を返さず、そのまま描く。
青の太線=線(=入る値段)。赤の点線=損切り。緑の点線=利確。灰色の縦線=合図の足。青▲=入った足。×=降りた足。
出力: docs/research/v8_timing116/trade_1.png〜trade_4.png(6 回ずつ)、tables/trade_pics.csv。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; sys.path.insert(0, "/home/user/fx-royal-road-monitor/scripts"); import picture_gate; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); x = t.iloc[np.linspace(0, len(t) - 1, 24).round().astype(int)]; rec = []
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for n_, (a, r) in enumerate(zip(ax.ravel(), x.iloc[z * 6:z * 6 + 6].itertuples())):
        j, sg, ln = r.j, r.sg, r.line; e = ln if (O[j] - ln) * sg > 0 else O[j]; sl, tp = ln - sg * .07, e + sg * .20; ex, why = j + 120, "time"
        for k in range(j, j + 121):
            if ((L[k] if sg == 1 else H[k]) - sl) * sg <= 0: ex, why = k, "STOP"; break
            if k > j and ((H[k] if sg == 1 else L[k]) - tp) * sg >= 0: ex, why = k, "TARGET"; break
        px = sl if why == "STOP" else (tp if why == "TARGET" else C[ex]); pnl = (px - e) * sg * 100 - .5
        s0, s1 = j - 60, j + 121; xs = np.arange(s0, s1) - j; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.8)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.7); a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.7)
        a.axhline(ln, color="blue", lw=2, alpha=.6); a.axhline(sl, color="red", ls="--", lw=1.5); a.axhline(tp, color="green", ls="--", lw=1.5); a.axvline(r.i - j, color="gray", lw=1)
        a.plot(0, e, marker="^" if sg == 1 else "v", color="blue", ms=14); a.plot(ex - j, px, marker="x", color="k", ms=14, mew=3)
        skip = "" if picture_gate.check(sg, e, sl, tp)[0] else "SKIP(<2x) "   # 利確が損切りの 2 倍に足りない回は見送りと出す(M543・M544)
        a.set_title(f"{skip}#{z*6+n_+1} {r.id} {r.t[5:16]} {'BUY' if sg == 1 else 'SELL'} | stop 7p beyond line, target 20p | {why} after {ex-j}m: {pnl:+.1f}p", fontsize=13)
        rec.append(dict(no=z * 6 + n_ + 1, id=r.id, t=r.t, side="BUY" if sg == 1 else "SELL", why=why, mins=ex - j, pnl=round(pnl, 1), picture=f"docs/research/v8_timing116/trade_{z+1}.png"))
    fig.suptitle("each trade drawn: blue line = scene line = entry price, red dashed = stop, green dashed = target, gray vertical = signal bar, triangle = entry, x = exit. 24 evenly spaced, not chosen by result"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/trade_{z+1}.png", dpi=55); plt.close(fig)
d = pd.DataFrame(rec); d.to_csv(R + "research_pdca/v8_timing116/tables/trade_pics.csv", index=False); print(d.drop(columns="picture").to_string(index=False)); print("計", d.pnl.sum().round(1), "勝ち", (d.pnl > 0).sum())
