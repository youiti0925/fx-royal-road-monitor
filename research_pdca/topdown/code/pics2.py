"""EXPERIMENT. One diagnosis picture of the failed must-pass (no outcomes). python -B pics.py"""
from td import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

from td2 import *

m, m5 = load(); B, S = prepare(m5)
sigs, log = generate2(S, legs_of(S)); sigs = resolve2(sigs, Market(m, m5))
x = next(q for q in sigs if q["v"] == "E-retest" and q["s"] == 1 and q["when"] == pd.Timestamp("2022-05-31 01:00"))
H = S[1]["b"]["H1"]; t = pd.DatetimeIndex(H["start"]) + JST
i0 = np.searchsorted(t, pd.Timestamp("2022-05-23 07:00")); i1 = x["i"] + 2
o, h, l, c = (H[k][i0:i1] for k in "ohlc"); n = len(o); k = np.arange(n)
fig, ax = plt.subplots(figsize=(14, 8), dpi=80)
ax.vlines(k, l, h, color="#444", lw=1); up = c >= o
ax.bar(k[up], np.maximum(c - o, .008)[up], .7, o[up], color="white", edgecolor="#333"); ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444")
for q in x["lows"]:
    ax.plot(q - i0, H["l"][q], "o", ms=18, mfc="none", mec="#0044dd", mew=3); ax.text(q - i0, H["l"][q] - .07, f"底 {H['l'][q]:.2f}", color="#0044dd", ha="center", va="top", fontsize=13)
def line(y, col, s, x0, at, ls="-"):
    ax.plot([x0, n + 16], [y, y], color=col, lw=2.2, ls=ls); ax.text(at, y + .02, s, color=col, fontsize=13)
line(x["neck"], "#d07000", f"首の線 {x['neck']:.2f}", x["nb"] - i0, x["nb"] - i0 - 22)
line(x["stop"], "#d00000", f"損切り {x['stop']:.2f}（-{(x['entry'] - x['stop']) * 100:.0f}）", n - 24, n + 1)
line(x["T1"], "#008a00", f"利確① {x['T1']:.2f}（+{(x['T1'] - x['entry']) * 100:.0f}）", n - 24, n + 1)
e = n - 2 + 1
ax.annotate(f"機械が入る 5/31 10時 {x['entry']:.2f}", (x["i"] + 1 - i0, x["entry"]), (n - 55, 128.55), fontsize=14, color="#0044dd", arrowprops=dict(arrowstyle="->", color="#0044dd", lw=2))
ax.annotate("見本が入る 9時 127.79（この足の実体は\n基準に 1.5 pips 足りない）", (x["i"] - i0, 127.79), (n - 75, 128.2), fontsize=13, color="#d00000", arrowprops=dict(arrowstyle="->", color="#d00000", lw=2))
ax.set_xticks(k[::24], [f"{t[i0 + q].month}/{t[i0 + q].day}" for q in k[::24]])
ax.set_xlim(-1, n + 17); ax.set_ylim(126.15, 128.95); ax.grid(alpha=.3)
fig.suptitle("観測専用 / READY通知不可 / 売買未使用　【実験】版2\n底と首の線は見本と合った。入るのが 1 本遅く、利益÷損が 0.70 で 2 に届かず見送り（成績は出していない）", fontsize=15, color="#a00000")
fig.tight_layout(); fig.savefig(ROOT / "docs/research/round151/mustpass_v2_fail.png")
