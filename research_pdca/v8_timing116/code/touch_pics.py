"""別ルートの実験(所有者 M659・M662)。王道の検証ではない。門は通っていない。
線まで戻った瞬間に「返すか、突き抜けるか」を 1 分足で見分けられるかを、絵で見る。半年分の場面、向きは表のまま。
返した = 線に触れてから 60 分、線の向こう 5 pips 未満しか越えず、+15 pips 以上伸びた。突き抜けた = 線に触れてから 60 分以内に線の向こう 15 pips 以上越えた。
それぞれ時刻の順に等間隔で 12 回。1 分足、触れる 40 分前〜触れた後 20 分。買いも売りも「上が入る向き」にそろえて描く(売りは上下を返す)。青の太線=線、青の縦線=触れた足、灰色の縦線=合図の足。
出力: docs/research/v8_timing116/touch_hold.png, touch_break.png、tables/touch.csv。"""
import glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
d = pd.read_csv(R + "research_pdca/v8_timing116/tables/read_numbers.csv", dtype={"id": str}); rows = []
for r in d.itertuples():
    i, sg = r.i, r.sg; j = None
    for k in range(i + 1, i + 31):
        if ((L[k] if sg == 1 else H[k]) - r.line) * sg <= 0: j = k; break
    if j is None: continue
    s = slice(j, j + 61); over = ((r.line - L[s]) if sg == 1 else (H[s] - r.line)).max() * 100; ext = ((H[s] - r.line) if sg == 1 else (r.line - L[s])).max() * 100
    rows.append(dict(id=r.id, t=r.t, i=i, j=j, sg=sg, line=r.line, over=over, ext=ext, kind="hold" if over < 5 and ext >= 15 else ("break" if over >= 15 else "other")))
t = pd.DataFrame(rows); t.to_csv(R + "research_pdca/v8_timing116/tables/touch.csv", index=False); print(t.kind.value_counts().to_dict())
for kind in ("hold", "break"):
    q = t[t.kind == kind]; x = q.iloc[np.linspace(0, len(q) - 1, 12).round().astype(int)]; fig, ax = plt.subplots(3, 4, figsize=(26, 16))
    for a, r in zip(ax.ravel(), x.itertuples()):
        s0, s1 = r.j - 40, r.j + 21; xs = np.arange(s0, s1) - r.j; f = lambda v: (v - r.line) * r.sg * 100
        o, c = f(O[s0:s1]), f(C[s0:s1]); hi, lo = (f(H[s0:s1]), f(L[s0:s1])) if r.sg == 1 else (f(L[s0:s1]), f(H[s0:s1])); up = c >= o
        a.vlines(xs, lo, hi, color="k", lw=0.9)
        a.bar(xs[up], (c - o)[up], bottom=o[up], width=0.7, color="white", edgecolor="k", lw=0.8); a.bar(xs[~up], (o - c)[~up], bottom=c[~up], width=0.7, color="k", edgecolor="k", lw=0.8)
        a.axhline(0, color="blue", lw=1.8, alpha=.6); a.axvline(0, color="b", lw=1.2); a.axvline(r.i - r.j, color="gray", lw=1); a.axhline(-7, color="r", ls="--", lw=.8)
        a.set_title(f"{r.id} {r.t[5:16]} {'BUY' if r.sg == 1 else 'SELL(flipped)'} | over {r.over:.0f}p, ext {r.ext:.0f}p", fontsize=11); a.set_ylabel("pips from line (up = trade direction)")
    fig.suptitle(f"{kind}: 12 evenly spaced of {len(q)}. x=minutes from first touch of the line (blue vertical). gray vertical=signal bar. red dashed = 7 pips beyond line"); fig.tight_layout()
    fig.savefig(R + f"docs/research/v8_timing116/touch_{kind}.png", dpi=60); plt.close(fig)
