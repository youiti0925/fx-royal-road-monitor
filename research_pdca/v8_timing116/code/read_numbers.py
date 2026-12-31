"""別ルートの実験(所有者 M662「絵を見て数字を決めて」)。王道の検証ではない。門は通っていない。
入り方・降り方の数字を、置くのではなく、絵と実際の値動きから読む。半年分の場面(向きは表のまま)。
絵:時刻の順に等間隔で 24 場面(勝ち負けで選ばない)。1 分足、合図の 30 分前〜90 分後。青の太線=場面の線(一番近い線)。青の縦線=合図の足。
  ▼=合図の後 30 分の中で一番逆へ行った所(戻りの底)。★=その後 60 分で一番伸びた所。題に、線から何 pips 越えたか・合図から何分か・底から何 pips 伸びたか・伸びるまで何分か。
数:全部の場面で同じ 4 つを測り、ばらつき(10・25・50・75・90% の所)を出す。
  戻りの深さ(合図の値段から)、線を越えた深さ(線から。+ は線の向こうへ越えた)、底までの分、底からの伸び(60 分)、底から 5 分後・10 分後の伸び。
出力: docs/research/v8_timing116/read_1.png, read_2.png、tables/read_numbers.csv。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
T = m[tc].values; O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values; n = len(C); Tm = T.astype("datetime64[m]").astype(np.int64)
s = pd.read_csv(R + "research_pdca/v7_scenes/tables/scenes_halfyear.csv", comment="#", dtype=str, keep_default_na=False); rows = []
for r in s.itertuples():
    i = np.searchsorted(T, np.datetime64(pd.Timestamp(r.time_utc))) - 1
    if i < 300 or i + 200 > n or Tm[i + 120] - Tm[i] > 130: continue
    sg = 1 if r.side == "買い" else -1; e0 = float(r.close); px = [float(v) for v in r.line_px.split(" / ") if v.strip()]; line = min(px, key=lambda p: abs(p - e0)) if px else e0
    adv = (L[i + 1:i + 31] if sg == 1 else -H[i + 1:i + 31]); k = int(np.argmin(adv)); b = i + 1 + k; pb = L[b] if sg == 1 else H[b]
    fav = (H[b + 1:b + 61] if sg == 1 else -L[b + 1:b + 61]); kk = int(np.argmax(fav)); pk = H[b + 1 + kk] if sg == 1 else L[b + 1 + kk]
    rows.append(dict(id=r.id, t=r.time_utc, i=i, sg=sg, e0=e0, line=line, b=b, pb=pb, pk_i=b + 1 + kk, pk=pk, gap=(e0 - line) * sg * 100, depth=(e0 - pb) * sg * 100, over=(line - pb) * sg * 100, mins=k + 1,
                     ext=(pk - pb) * sg * 100, ext_min=kk + 1, r5=(C[b + 5] - pb) * sg * 100, r10=(C[b + 10] - pb) * sg * 100, fromsig=(pk - e0) * sg * 100))
d = pd.DataFrame(rows); d.to_csv(R + "research_pdca/v8_timing116/tables/read_numbers.csv", index=False)
print(len(d), "場面"); q = [.10, .25, .50, .75, .90]
for c, nm in (("gap", "合図の値段は線から何 pips 離れているか"), ("depth", "合図の後 30 分で、合図の値段から一番逆へ行った pips"), ("over", "その底は線を何 pips 越えたか(− は線まで届かず)"), ("mins", "底まで何分"),
              ("ext", "底から 60 分で一番伸びた pips"), ("ext_min", "一番伸びるまで何分"), ("r5", "底から 5 分後の位置(pips)"), ("r10", "底から 10 分後の位置"), ("fromsig", "合図の値段から見た一番伸びた所")):
    print(f"  {nm}: " + " / ".join(f"{int(p*100)}% {v:.1f}" for p, v in zip(q, d[c].quantile(q))))
x = d.iloc[np.linspace(0, len(d) - 1, 24).round().astype(int)]
for z in (0, 1):
    fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.iloc[z * 12:z * 12 + 12].itertuples()):
        s0, s1 = r.i - 30, r.i + 91; xs = np.arange(s0, s1) - r.i; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.7)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.6)
        a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.6)
        a.axhline(r.line, color="blue", lw=1.8, alpha=.6); a.axvline(0, color="b", lw=1.2); a.axhline(r.e0, color="gray", ls=":", lw=1)
        a.plot(r.b - r.i, r.pb, marker="v", color="red", ms=11); a.plot(r.pk_i - r.i, r.pk, marker="*", color="green", ms=15)
        a.set_title(f"{r.id} {r.t[5:16]} {'BUY' if r.sg == 1 else 'SELL'} | dip {r.depth:.0f}p (line {r.over:+.0f}p) at {r.mins}m | then +{r.ext:.0f}p in {r.ext_min}m", fontsize=11)
    fig.suptitle(f"reading numbers from the chart: 12 evenly spaced of {len(d)} scenes (not chosen by result). thick blue=line, dotted=signal price, red v=deepest pullback in 30 min, green *=best in next 60 min"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/read_{z+1}.png", dpi=60); plt.close(fig)
