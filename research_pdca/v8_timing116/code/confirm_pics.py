"""別ルートの実験(所有者 M670「タッチしたからすぐ入るみたいな楽な事してないよね？」 M671)。王道の検証ではない。門は通っていない。
入り方 1:線に触れてもすぐ入らない。1 分足で返したのを見てから入る。数字は pips で置かず、チャートの山谷で決める。
  返した = 線に触れた後 15 分以内に、終値が線の入る側にあり、かつ前の足の高値(売りは安値)を終値で越えた最初の足。その終値で入る。
  損切り = 線に触れてから入るまでの一番安い所(売りは高い所)の 1 pip 外。
  利確 = 合図の足から線に触れるまでの一番高い所(売りは安い所)=戻る前の山。
  利確が損切りの 2 倍に足りない回は「見送り」(picture_gate)。表には残す。
この絵は入る足までしか描かない。等間隔の 24 回(勝ち負けで選ばない)。結果は confirm_reveal.py が、LOOKED_ALT.csv に答えを書いた後で開く。
出力: tables/confirm_entries.csv(結果は書かない)、docs/research/v8_timing116/confirm_1〜4.png、tables/confirm_list.csv。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "scripts"); import picture_gate
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); rows = []
for r in t.itertuples():
    i, j, sg, ln = r.i, r.j, r.sg, r.line
    for k in range(j + 1, j + 16):
        if (C[k] - ln) * sg > 0 and ((C[k] - H[k - 1]) > 0 if sg == 1 else (L[k - 1] - C[k]) > 0):
            e = C[k]; sl = (L[j:k + 1].min() - .01) if sg == 1 else (H[j:k + 1].max() + .01); tp = H[i:j + 1].max() if sg == 1 else L[i:j + 1].min()
            rows.append(dict(id=r.id, t=r.t, i=i, j=j, k=k, sg=sg, line=ln, e=e, sl=sl, tp=tp, stop_p=round((e - sl) * sg * 100, 1), tgt_p=round((tp - e) * sg * 100, 1), ok2x=bool(picture_gate.check(sg, e, sl, tp)[0]))); break
d = pd.DataFrame(rows); d["rr"] = (d.tgt_p / d.stop_p).round(2); d.to_csv(R + "research_pdca/v8_timing116/tables/confirm_entries.csv", index=False)
print(len(d), "回が返した /", len(t), "回が線に触れた。2 倍以上:", int(d.ok2x.sum()), "。損切り幅の真ん中", d.stop_p.median(), "利確幅の真ん中", d.tgt_p.median(), "触れてから入るまでの分の真ん中", (d.k - d.j).median())
q = d[d.ok2x].reset_index(drop=True); step = (len(q) - 1) / 24; x = q.iloc[[int(round(step * (n + .5))) for n in range(24)]]; rec = []
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for n_, (a, r) in enumerate(zip(ax.ravel(), x.iloc[z * 6:z * 6 + 6].itertuples())):
        k, sg = r.k, r.sg; s0, s1 = k - 120, k + 1; xs = np.arange(s0, s1) - k; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.8)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.7); a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.7)
        a.axhline(r.line, color="blue", lw=2, alpha=.6); a.axhline(r.sl, color="red", ls="--", lw=1.5); a.axhline(r.tp, color="green", ls="--", lw=1.5); a.axvline(r.i - k, color="gray", lw=1); a.axvline(r.j - k, color="blue", lw=1, ls=":"); a.set_xlim(-122, 30)
        a.plot(0, r.e, marker="^" if sg == 1 else "v", color="blue", ms=14); a.set_title(f"C{z*6+n_+1} {'BUY' if sg == 1 else 'SELL'} after turning back | stop {r.stop_p}p, target {r.tgt_p}p ({r.rr}x) | future hidden", fontsize=13)
        rec.append(dict(no=f"C{z*6+n_+1}", id=r.id, t=r.t, k=k, picture=f"docs/research/v8_timing116/confirm_{z+1}.png"))
    fig.suptitle("enter only after a 1-min bar turns back (closes beyond the previous bar). stop = extreme since touching the line, target = the peak before the pullback. gray = signal bar, dotted blue = first touch"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/confirm_{z+1}.png", dpi=55); plt.close(fig)
pd.DataFrame(rec).to_csv(R + "research_pdca/v8_timing116/tables/confirm_list.csv", index=False)
