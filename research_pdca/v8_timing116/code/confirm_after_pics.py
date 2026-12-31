"""別ルートの実験。王道の検証ではない。門は通っていない。
confirm_pics.py と同じ 24 回の、入った後まで描いた絵(目隠しの答えを LOOKED_ALT.csv に書いた後で作る)。
入る 60 分前〜入った後 60 分。青▲▼=入った足。赤点線=損切り、緑点線=利確、×=降りた所(損切り・利確・120 分)。オレンジの縦線=入って 5 分。題に 5 分後の位置。
出力: docs/research/v8_timing116/confirm_after_1〜4.png。"""
import sys, glob, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/fx-royal-road-monitor/"; sys.path.insert(0, R + "scripts"); import picture_gate
m = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(R + "data/ohlc/fxcm_m1/USDJPY_m1_202[23]*.csv.gz"))]); tc = m.columns[0]
m[tc] = pd.to_datetime(m[tc], format="%m/%d/%Y %H:%M:%S.%f"); m = m.sort_values(tc); m = m[(m[tc] >= "2022-08-20") & (m[tc] < "2023-03-10")].reset_index(drop=True)
O, H, L, C = m.BidOpen.values, m.BidHigh.values, m.BidLow.values, m.BidClose.values
e = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_entries.csv", dtype={"id": str}); b = pd.read_csv(R + "research_pdca/v8_timing116/tables/confirm_list.csv", dtype={"id": str})
for z in range(4):
    fig, ax = plt.subplots(2, 3, figsize=(27, 15))
    for a, r in zip(ax.ravel(), b.iloc[z * 6:z * 6 + 6].itertuples()):
        q = e[(e.id == r.id) & (e.k == r.k)].iloc[0]; k, sg = int(q.k), int(q.sg); why, px, ex = "time", C[k + 120], k + 120
        for x in range(k + 1, k + 121):
            if ((L[x] if sg == 1 else H[x]) - q.sl) * sg <= 0: why, px, ex = "STOP", q.sl, x; break
            if ((H[x] if sg == 1 else L[x]) - q.tp) * sg >= 0: why, px, ex = "TARGET", q.tp, x; break
        s0, s1 = k - 60, k + 61; xs = np.arange(s0, s1) - k; up = C[s0:s1] >= O[s0:s1]
        a.vlines(xs, L[s0:s1], H[s0:s1], color="k", lw=0.8)
        a.bar(xs[up], (C[s0:s1] - O[s0:s1])[up], bottom=O[s0:s1][up], width=0.7, color="white", edgecolor="k", lw=0.7); a.bar(xs[~up], (O[s0:s1] - C[s0:s1])[~up], bottom=C[s0:s1][~up], width=0.7, color="k", edgecolor="k", lw=0.7)
        a.axhline(q.line, color="blue", lw=2, alpha=.5); a.axhline(q.sl, color="red", ls="--", lw=1.5); a.axhline(q.tp, color="green", ls="--", lw=1.5); a.axvline(5, color="orange", lw=1.5)
        a.plot(0, q.e, marker="^" if sg == 1 else "v", color="blue", ms=14); a.plot(min(ex - k, 60), px, marker="x", color="k", ms=14, mew=3)
        skip = "" if picture_gate.check(sg, q.e, q.sl, q.tp)[0] else "SKIP(<2x) "
        a.set_title(f"{skip}{r.no} {'BUY' if sg == 1 else 'SELL'} | stop {q.stop_p}p target {q.tgt_p}p | {why} after {ex-k}m {(px-q.e)*sg*100-.5:+.1f}p | at 5m: {(C[k+5]-q.e)*sg*100:+.1f}p", fontsize=13)
    fig.suptitle("same 24 trades with the future shown. orange vertical = 5 minutes after entry"); fig.tight_layout(); fig.savefig(R + f"docs/research/v8_timing116/confirm_after_{z+1}.png", dpi=55); plt.close(fig)
print("ok")
