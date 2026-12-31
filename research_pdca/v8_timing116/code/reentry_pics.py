"""別ルートの実験。王道の検証ではない。門は通っていない。
入り方 2(所有者 M671「勢い確認したら再度入っていい」):入り方 1(confirm_pics.py、2 倍以上の 667 回)で損切りに掛かった回の、入り直し。
入り直し=損切りの足の後 30 分以内に、1 分足の終値が線の入る側へ戻り、かつ前の足の高値(売りは安値)を終値で越えた最初の足。値=その終値。
損切り=最初に線に触れてから入り直しまでの端の 1 pip 外。利確=最初と同じ(戻る前の山・谷)。pips の数字は置いていない(30 分・1 pip だけ)。
絵:入り直しがある回を時刻順に等間隔で 24 回。入り直しの足までしか描かない。灰色▲▼=最初の入り、灰色×=最初の損切り、青▲▼=入り直し。
出力: tables/reentry_entries.csv、tables/reentry_list.csv、docs/research/v8_timing116/reentry_1〜4.png。数えない。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "scripts"); import picture_gate
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_entries.csv", dtype={"id": str}); e = e[e.ok2x].reset_index(drop=True); out = []
for q in e.itertuples():
    k, sg, j = int(q.k), int(q.sg), int(q.j); s = None
    for x in range(k + 1, k + 121):
        if ((L[x] if sg == 1 else H[x]) - q.sl) * sg <= 0: s = x; break
        if ((H[x] if sg == 1 else L[x]) - q.tp) * sg >= 0: break
    if s is None: continue
    for x in range(s + 1, s + 31):
        if (C[x] - q.line) * sg > 0 and (C[x] - (H[x - 1] if sg == 1 else L[x - 1])) * sg > 0:
            ext = L[j:x + 1].min() if sg == 1 else H[j:x + 1].max(); sl = ext - sg * .01; ok = picture_gate.check(sg, C[x], sl, q.tp)[0]
            out.append(dict(id=q.id, t=q.t, k=k, s=s, x=x, sg=sg, line=q.line, e1=q.e, sl1=q.sl, e=C[x], sl=round(sl, 3), tp=q.tp, stop_p=round((C[x] - sl) * sg * 100, 1), tgt_p=round((q.tp - C[x]) * sg * 100, 1), ok2x=ok, wait=x - s)); break
d = pd.DataFrame(out); d.to_csv(R + "research_pdca/v8_timing116/tables/reentry_entries.csv", index=False)
print(f"2 倍以上の {len(e)} 回のうち、損切りの後に入り直しがある: {len(d)} 回。うち 2 倍以上: {d.ok2x.sum()}。損切り幅の真ん中 {d.stop_p.median()}、利確幅の真ん中 {d.tgt_p.median()}、損切りから入り直しまでの分の真ん中 {d.wait.median()}")
g = d[d.ok2x].reset_index(drop=True); b = g.iloc[np.linspace(0, len(g) - 1, 24).round().astype(int)].reset_index(drop=True); b.insert(0, "no", [f"E{i+1}" for i in range(24)]); b["picture"] = [f"docs/research/v8_timing116/reentry_{i//6+1}.png" for i in range(24)]; b.to_csv(R + "research_pdca/v8_timing116/tables/reentry_list.csv", index=False)
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for a, r in zip(ax.ravel(), b.iloc[z * 6:z * 6 + 6].itertuples()):
        x, sg = int(r.x), int(r.sg); s0 = x - 120; xs = np.arange(s0, x + 1) - x; up = C[s0:x + 1] >= O[s0:x + 1]
        a.vlines(xs, L[s0:x + 1], H[s0:x + 1], color="k", lw=0.8)
        a.bar(xs[up], (C[s0:x + 1] - O[s0:x + 1])[up], bottom=O[s0:x + 1][up], width=0.7, color="white", edgecolor="k", lw=0.7); a.bar(xs[~up], (O[s0:x + 1] - C[s0:x + 1])[~up], bottom=C[s0:x + 1][~up], width=0.7, color="k", edgecolor="k", lw=0.7)
        a.axhline(r.line, color="blue", lw=2, alpha=.5); a.axhline(r.sl, color="red", ls="--", lw=1.5); a.axhline(r.tp, color="green", ls="--", lw=1.5)
        a.plot(r.k - x, r.e1, marker="^" if sg == 1 else "v", color="gray", ms=12); a.plot(r.s - x, r.sl1, marker="x", color="gray", ms=12, mew=3); a.plot(1.5, r.e, marker="^" if sg == 1 else "v", color="blue", ms=14); a.set_xlim(-122, 30)
        skip = "" if picture_gate.check(sg, r.e, r.sl, r.tp)[0] else "SKIP(<2x) "
        a.set_title(f"{skip}{r.no} {'BUY' if sg == 1 else 'SELL'} re-entry | stop {r.stop_p}p, target {r.tgt_p}p ({r.tgt_p/r.stop_p:.2f}x) | future hidden", fontsize=13)
    fig.suptitle("re-entry after the first stop: gray = first entry and its stop, blue = re-entry (1-min close back over the line and beyond the previous bar)"); fig.tight_layout(); fig.savefig(R + f"docs/research/v8_timing116/reentry_{z+1}.png", dpi=55); plt.close(fig)
