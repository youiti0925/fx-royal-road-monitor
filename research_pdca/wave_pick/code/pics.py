"""python -B pics.py : 12 pictures (../PREREG.md). Only bars up to the seen time are drawn."""
from wp import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round140"
JST = pd.Timedelta("9h")
MONTHS = ("2022-04", "2022-08", "2022-12", "2023-04", "2023-08", "2023-12")


def idx(B, t_jst):
    return int(np.searchsorted(B["H1"]["start"], np.datetime64(t_jst - JST, "ns")))


def md(t):
    t = pd.Timestamp(t) + JST
    return f"{t.month}/{t.day}"


def picture(B, W, d0, j, kind, path):
    h1 = B["H1"]; f0 = idx(B, d0); full = idx(B, d0 + pd.Timedelta("14D"))
    G = [seen(B, W, r, j) for r in RULES]
    pos = lambda t: int(np.searchsorted(h1["start"], t))
    a = max(0, min([f0] + [pos(g["s_time"]) - 6 for g in G if g]))
    o, h, l, c = (h1[k][a:j+1] for k in "ohlc"); n = j + 1 - a; k = np.arange(n)
    xmax = full - a
    lo, hi = l.min(), h.max()
    for g in G:
        if g: lo, hi = min(lo, g["s"][1], g["e"][1]), max(hi, g["s"][1], g["e"][1])
    rg = hi - lo
    fig = plt.figure(figsize=(24, 30), dpi=100)
    fig.text(.5, .994, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    d1 = d0 + pd.Timedelta("11D")
    fig.text(.5, .971, "【実験】どの波を測るか", ha="center", va="top", fontsize=64, weight="bold")
    when = pd.Timestamp(h1["start"][j]) + JST
    fig.text(.5, .943, f"{d0.year}年{d0.month}月{d0.day}日～{d1.month}月{d1.day}日の{kind}　（{when.month}/{when.day} の時点で見えるもの）", ha="center", va="top", fontsize=36)
    hs = [Line2D([], [], color="#0044dd", lw=10, label="青い矢印＝この波を測る"), Patch(fc="#ffb000", alpha=.38, label="オレンジの帯＝半分〜6割戻した所"),
          Line2D([], [], color="#d00000", marker="o", ms=26, lw=0, label="赤い点＝今")]
    fig.legend(handles=hs, loc="upper center", ncol=3, fontsize=36, frameon=False, bbox_to_anchor=(.5, .930), columnspacing=1.5)
    T = pd.DatetimeIndex(h1["start"][a:full]) + JST
    days = [i for i in range(len(T)) if (i == 0 or T[i].date() != T[i-1].date()) and T[i].dayofweek < 5]
    ticks = []
    for i in days:
        if not ticks or i - ticks[-1] >= (xmax + 6) / 15: ticks.append(i)
    for p, (name, g) in enumerate(zip("あいう", G)):
        ax = fig.add_axes([.06, .615 - p * .2925, .915, .248])
        ax.set_xlim(-3, xmax + max(12, .04 * xmax)); ax.set_ylim(lo - .07 * rg, hi + .10 * rg)
        up = c >= o
        ax.vlines(k, l, h, color="#555", lw=1.2, zorder=2)
        ax.bar(k[up], np.maximum(c - o, .01)[up], .75, o[up], color="white", edgecolor="#444", lw=.8, zorder=3)
        ax.bar(k[~up], (o - c)[~up], .75, c[~up], color="#555", edgecolor="#444", lw=.8, zorder=3)
        ax.set_xticks(ticks, [f"{T[i].month}/{T[i].day}" for i in ticks]); ax.tick_params(labelsize=28); ax.grid(axis="y", alpha=.3)
        ax.text(-.06, 1.03, name, transform=ax.transAxes, va="bottom", ha="left", fontsize=60, zorder=12, bbox=dict(fc="white", ec="black", lw=3, pad=.15))
        ax.plot(n - 1, c[-1], "o", ms=30, color="#d00000", mec="white", mew=4, zorder=11)
        ax.annotate("今", (n - 1, c[-1]), xytext=(30, 0), textcoords="offset points", va="center", fontsize=40, color="#d00000", weight="bold", zorder=11)
        if g is None:
            ax.text(.5, .5, "今は測る波がない", transform=ax.transAxes, ha="center", va="center", fontsize=60, zorder=12, bbox=dict(fc="white"))
            continue
        x0, x1 = pos(g["s_time"]) - a, pos(g["e_time"]) - a
        # the arrow tips sit on the H1 bar that made the price inside the H4 bar
        def tip(x, price, t, rule_h4):
            y = pos(t + np.timedelta64(4, "h")) - a if rule_h4 else x + 1
            seg = slice(max(x, 0), max(min(y, n), x + 1))
            return max(x, 0) + int(np.argmin(np.minimum(abs(h[seg] - price), abs(l[seg] - price))))
        x0, x1 = tip(x0, g["s"][1], g["s_time"], True), tip(x1, g["e"][1], g["e_time"], True)
        s, e, side = g["s"][1], g["e"][1], g["side"]
        y1, y2 = sorted((e - side * .5 * g["size"], e - side * .618 * g["size"]))
        ax.add_patch(Rectangle((x1, y1), 1e5, y2 - y1, fc="#ffb000", alpha=.38, zorder=1))
        ax.annotate("", (x1, e), (x0, s), arrowprops=dict(arrowstyle="-|>,head_length=1.4,head_width=.7", color="#0044dd", lw=10, mutation_scale=30, shrinkA=0, shrinkB=0, alpha=.85), zorder=8)
    fig.savefig(path); plt.close(fig)


def main():
    B = bars(); W = compute(B)
    for no, month in enumerate(MONTHS, 1):
        d0 = pd.Timestamp(month + "-01"); d0 += pd.Timedelta(days=(7 - d0.dayofweek) % 7)
        for tag, kind, days in (("end", "終わり", 14), ("mid", "まん中", 7)):
            j = idx(B, d0 + pd.Timedelta(days=days)) - 1
            picture(B, W, d0, j, kind, OUT / f"wave_{tag}_{no}.png")
            print(tag, no, pd.Timestamp(B["H1"]["start"][j]) + JST)


if __name__ == "__main__":
    main()
