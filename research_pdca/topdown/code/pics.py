"""EXPERIMENT. One diagnosis picture of the failed must-pass (no outcomes). python -B pics.py"""
from td import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

m, m5, B, S, legs, sigs, funnel, log, M = run_all()
x = next(q for q in sigs if q["v"] == "E-retest" and q["s"] == 1 and q["when"] == pd.Timestamp("2022-05-30 17:00"))
H = S[1]["b"]["H1"]
t = pd.DatetimeIndex(H["start"]) + JST
i0, i1 = np.searchsorted(t, pd.Timestamp("2022-05-23 07:00")), np.searchsorted(t, pd.Timestamp("2022-05-31 09:00"))
o, h, l, c = (H[k][i0:i1] for k in "ohlc"); n = len(o); k = np.arange(n)
fig, ax = plt.subplots(figsize=(14, 8), dpi=80)
ax.vlines(k, l, h, color="#444", lw=1); up = c >= o
ax.bar(k[up], np.maximum(c - o, .008)[up], .7, o[up], color="white", edgecolor="#333")
ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444")
for q in x["lows"]:
    ax.plot(q - i0, H["l"][q], "o", ms=18, mfc="none", mec="#0044dd", mew=3)
    ax.text(q - i0, H["l"][q] - .07, f"{H['l'][q]:.2f}", color="#0044dd", ha="center", va="top", fontsize=12)
j = int(np.searchsorted(t, pd.Timestamp("2022-05-24 23:00"))) - i0
ax.plot(j, l[j], "s", ms=18, mfc="none", mec="#d00000", mew=3); ax.text(j, l[j] - .06, "見本の底① 126.36\n（機械は落とした）", color="#d00000", ha="center", va="top", fontsize=13)
def line(y, col, s, ls="-", x0=0, at=0):
    ax.plot([x0, n + 14], [y, y], color=col, lw=2.2, ls=ls); ax.text(at, y + .012, s, color=col, fontsize=13)
line(x["neck"], "#d07000", f"機械の首の線 {x['neck']:.2f}", x0=x["nb"] - i0, at=x["nb"] - i0 - 30)
line(127.58, "#888", "見本の首の線 127.58", "--", at=10)
line(x["stop"], "#d00000", f"機械の損切り {x['stop']:.2f}", x0=n - 20, at=n + 1)
line(x["T1"], "#008a00", f"機械の利確① {x['T1']:.2f}", x0=n - 20, at=n + 1)
line(128.297, "#008a00", "次の4H高値 128.30", ":", x0=n - 20, at=n - 34)
b = x["brk"] - i0
ax.annotate("首の線抜け（見本と同じ足）", (b, c[b]), (b - 45, 128.1), fontsize=13, arrowprops=dict(arrowstyle="->"))
e = x["i"] + 1 - i0
ax.annotate(f"機械が入る 5/31 2時 {x['entry']:.2f}", (e, x["entry"]), (e - 40, 127.95), fontsize=14, color="#0044dd", arrowprops=dict(arrowstyle="->", color="#0044dd", lw=2))
ax.annotate("見本が入る 5/31 9時 127.79", (n - .3, 127.79), (n - 22, 128.22), fontsize=14, color="#d00000", arrowprops=dict(arrowstyle="->", color="#d00000", lw=2))
ax.set_xticks(k[::24], [f"{t[i0 + q].month}/{t[i0 + q].day}" for q in k[::24]])
ax.set_xlim(-1, n + 16); ax.set_ylim(126.15, 128.4); ax.grid(alpha=.3)
fig.suptitle("観測専用 / READY通知不可 / 売買未使用　【実験】\n機械の作り方は 2022-05-31 の見本を見つけられなかった（1時間足・日本時間・成績は出していない）", fontsize=15, color="#a00000")
fig.tight_layout(); fig.savefig(ROOT / "docs/research/round151/mustpass_fail.png")
