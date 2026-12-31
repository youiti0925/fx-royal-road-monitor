"""別ルートの実験。王道の検証ではない。門は通っていない。
入る前までしか描かない絵(後ろを見て「入る」と言わないため)。trade_pics.py と同じ形(線で入る、損切り=線の向こう 7、利確 20)、別の 24 回(等間隔を半分ずらす。勝ち負けで選ばない)。
1 分足、入る 120 分前〜入る足の直前まで。後は白紙。AI が 1 回ずつ「この絵だけ見て入るか」を書いた後で、blind_reveal.py が結果を出す。
出力: docs/research/v8_timing116/blind_1.png〜blind_4.png、tables/blind_list.csv(結果は書かない)。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; sys.path.insert(0, "/home/user/fx-royal-road-monitor/scripts"); import picture_gate; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
t = pd.read_csv(R + "research_pdca/v8_timing116/tables/touch.csv", dtype={"id": str}); step = (len(t) - 1) / 24; x = t.iloc[[int(round(step * (k + .5))) for k in range(24)]]; rec = []
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for n_, (a, r) in enumerate(zip(ax.ravel(), x.iloc[z * 6:z * 6 + 6].itertuples())):
        j, sg, ln = r.j, r.sg, r.line; s0, s1 = j - 120, j; xs = np.arange(s0, s1) - j; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.8)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.7); a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.7)
        a.axhline(ln, color="blue", lw=2, alpha=.6); a.axhline(ln - sg * .07, color="red", ls="--", lw=1.5); a.axhline(ln + sg * .20, color="green", ls="--", lw=1.5); a.axvline(r.i - j, color="gray", lw=1); a.set_xlim(-122, 30)
        skip = "" if picture_gate.check(sg, ln, ln - sg * .07, ln + sg * .20)[0] else "SKIP(<2x) "   # 利確が損切りの 2 倍に足りない回は見送りと出す(M543・M544)
        a.plot(0, ln, marker="^" if sg == 1 else "v", color="blue", ms=14); a.set_title(f"{skip}B{z*6+n_+1} {'BUY' if sg == 1 else 'SELL'} at the blue line | red = stop, green = target | future hidden", fontsize=13)
        rec.append(dict(no=f"B{z*6+n_+1}", id=r.id, t=r.t, side="BUY" if sg == 1 else "SELL", picture=f"docs/research/v8_timing116/blind_{z+1}.png"))
    fig.tight_layout(); fig.savefig(R + f"docs/research/v8_timing116/blind_{z+1}.png", dpi=55); plt.close(fig)
pd.DataFrame(rec).to_csv(R + "research_pdca/v8_timing116/tables/blind_list.csv", index=False); print("ok", len(rec))
