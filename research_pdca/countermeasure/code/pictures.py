"""python -B pictures.py  (after cm.py main). Development years only. Observation only."""
import sys
sys.argv = ["cm.py", "main"]
import cm
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
fm.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams["font.family"] = "WenQuanYi Zen Hei"

W = cm.v2.World(); G = cm.daily(W); D = G["D"]
st = W.legs("D", 1, True)[0]
old = st.copy()
k2 = np.zeros(len(st), int)
for j in range(20, len(st)):
    s = st[j]
    if s and s * (G["c"][j] - G["sma"][j]) > 0 and cm.progress(G["h"] if s > 0 else -G["l"], j): k2[j] = s
t = pd.DatetimeIndex(D["end"])
i = np.flatnonzero((t >= "2022-02-11") & (t < "2024-02-01"))
x = np.arange(len(i))
tr = {n: pd.read_csv(cm.HERE / f"tables/trades_{n}.csv", parse_dates=["time"]) for n in ("old", "v2")}
out = cm.RP.parent / "docs/research/round92"

for fn, state, title in (("1_old_direction.png", old, "今までの日足の向き(色)と、売って負けた場所"),
                         ("2_k2_direction.png", k2, "K2の向き(足がまだ伸びている日だけ色)と、売って負けた場所")):
    fig, ax = plt.subplots(figsize=(16, 7.5))
    for n, j in enumerate(i):
        # the state known at the previous close colours this day
        v = state[j-1]
        if v: ax.axvspan(n - .5, n + .5, color="#bcd4f6" if v > 0 else "#f6c4bc", lw=0)
        o, h, l, c = D["o"][j], D["h"][j], D["l"][j], D["c"][j]
        col = "#222222"
        ax.plot([n, n], [l, h], color=col, lw=.7)
        ax.add_patch(plt.Rectangle((n - .32, min(o, c)), .64, max(abs(c - o), .03), fc="white" if c >= o else col, ec=col, lw=.7, zorder=3))
    ax.plot(x, G["sma"][i], color="#777777", lw=1)
    for name, mk in (("old", "v"), ("v2", "o")):
        d = tr[name]; d = d[(d.s < 0) & (d.pips <= 0)]
        for r in d.itertuples():
            j = int(np.searchsorted(D["end"], np.datetime64(r.time), side="right") - 1)
            n = j + 1 - i[0]
            ax.plot(n, r.fill, mk, ms=9, mec="black", mew=1.4, mfc="#d11b1b" if r.K2 else "white", zorder=5)
    ticks = [n for n in range(1, len(i)) if t[i[n]].month != t[i[n-1]].month and t[i[n]].month % 2 == 1]
    ax.set_xticks(ticks); ax.set_xticklabels([t[i[n]].strftime("%Y/%m") for n in ticks])
    ax.set_xlim(-1, len(i)); ax.set_ylabel("ドル円")
    ax.set_title("観測専用 / READY通知不可 / 売買未使用", color="#b00000", fontsize=15, loc="left", pad=28)
    ax.text(0, 1.012, title + "  (2022/2〜2024/1)", transform=ax.transAxes, fontsize=13)
    ax.legend(handles=[Patch(color="#bcd4f6", label="上向き(買いだけ)"), Patch(color="#f6c4bc", label="下向き(売りだけ)"),
                       Patch(fc="white", ec="#999999", label="色なし"), Line2D([], [], color="#777777", label="20日平均線"),
                       Line2D([], [], ls="", marker="v", mfc="#d11b1b", mec="black", label="負けた売り:元の形"),
                       Line2D([], [], ls="", marker="o", mfc="#d11b1b", mec="black", label="負けた売り:v2"),
                       Line2D([], [], ls="", marker="o", mfc="white", mec="black", label="白抜き=K2なら入らない")],
              loc="upper left", ncol=2, fontsize=10)
    fig.tight_layout(); fig.savefig(out / fn, dpi=110); plt.close(fig)
for n, d in tr.items():
    q = d[(d.s < 0) & (d.pips <= 0)]
    print(n, "losing shorts", len(q), round(q.pips.sum()), "K2 vetoes", int((~q.K2).sum()), round(q.pips[~q.K2].sum()))
    q = d[(d.s < 0) & (d.pips > 0)]
    print(n, "winning shorts", len(q), round(q.pips.sum()), "K2 vetoes", int((~q.K2).sum()), round(q.pips[~q.K2].sum()))
