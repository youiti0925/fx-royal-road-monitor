"""python -B pics12.py : the 12 wave_pick pictures, い = R2x, う = R3x (../PREREG.md). Only bars up to the seen time are drawn."""
from wx import *
sys.path.insert(0, str(ROOT / "research_pdca/wave_pick/code"))       # wave_pick/code/pics.py, not another study's
from pics import plt, Line2D, Patch, Rectangle, idx, JST, MONTHS
OUT = ROOT / "docs/research/round141"


def draw_wave(ax, B, g, a, n):
    """arrow + 50-61.8 band of wave g on H1 bars a..a+n-1 (x = bar - a). copied from wave_pick/pics.py"""
    h1 = B["H1"]; h, l = h1["h"][a:a+n], h1["l"][a:a+n]
    pos = lambda t: int(np.searchsorted(h1["start"], t))

    def tip(price, t):
        x, y = pos(t) - a, pos(t + np.timedelta64(4, "h")) - a
        seg = slice(max(x, 0), max(min(y, n), x + 1))
        return max(x, 0) + int(np.argmin(np.minimum(abs(h[seg] - price), abs(l[seg] - price))))
    s, e, side = g["s"][1], g["e"][1], g["side"]
    x0, x1 = tip(s, g["s_time"]), tip(e, g["e_time"])
    y1, y2 = sorted((e - side * .5 * g["size"], e - side * .618 * g["size"]))
    ax.add_patch(Rectangle((x1, y1), 1e5, y2 - y1, fc="#ffb000", alpha=.38, zorder=1))
    ax.annotate("", (x1, e), (x0, s), arrowprops=dict(arrowstyle="-|>,head_length=1.4,head_width=.7", color="#0044dd", lw=10, mutation_scale=30, shrinkA=0, shrinkB=0, alpha=.85), zorder=8)


def candles(ax, o, h, l, c):
    k = np.arange(len(c)); up = c >= o
    ax.vlines(k, l, h, color="#555", lw=1.2, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .002)[up], .75, o[up], color="white", edgecolor="#444", lw=.8, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .75, c[~up], color="#555", edgecolor="#444", lw=.8, zorder=3)


def picture(B, W, d0, j, kind, path):
    h1 = B["H1"]; f0 = idx(B, d0); full = idx(B, d0 + pd.Timedelta("14D"))
    G = [seen(B, W, r, j) for r in ("R2x", "R3x")]
    pos = lambda t: int(np.searchsorted(h1["start"], t))
    a = max(0, min([f0] + [pos(g["s_time"]) - 6 for g in G if g]))
    o, h, l, c = (h1[k][a:j+1] for k in "ohlc"); n = j + 1 - a
    xmax = full - a
    lo, hi = l.min(), h.max()
    for g in G:
        if g: lo, hi = min(lo, g["s"][1], g["e"][1]), max(hi, g["s"][1], g["e"][1])
    rg = hi - lo
    fig = plt.figure(figsize=(24, 21), dpi=100)
    fig.text(.5, .994, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    d1 = d0 + pd.Timedelta("11D")
    fig.text(.5, .958, "【実験】どの波を測るか(直した版)", ha="center", va="top", fontsize=56, weight="bold")
    when = pd.Timestamp(h1["start"][j]) + JST
    fig.text(.5, .918, f"{d0.year}年{d0.month}月{d0.day}日～{d1.month}月{d1.day}日の{kind}　（{when.month}/{when.day} の時点で見えるもの）", ha="center", va="top", fontsize=36)
    hs = [Line2D([], [], color="#0044dd", lw=10, label="青い矢印＝この波を測る"), Patch(fc="#ffb000", alpha=.38, label="オレンジの帯＝半分〜6割戻した所"),
          Line2D([], [], color="#d00000", marker="o", ms=26, lw=0, label="赤い点＝今")]
    fig.legend(handles=hs, loc="upper center", ncol=3, fontsize=34, frameon=False, bbox_to_anchor=(.5, .895), columnspacing=1.5)
    T = pd.DatetimeIndex(h1["start"][a:full]) + JST
    days = [i for i in range(len(T)) if (i == 0 or T[i].date() != T[i-1].date()) and T[i].dayofweek < 5]
    ticks = []
    for i in days:
        if not ticks or i - ticks[-1] >= (xmax + 6) / 15: ticks.append(i)
    for p, (name, g) in enumerate(zip("いう", G)):
        ax = fig.add_axes([.06, .45 - p * .415, .915, .36])
        ax.set_xlim(-3, xmax + max(12, .04 * xmax)); ax.set_ylim(lo - .07 * rg, hi + .10 * rg)
        candles(ax, o, h, l, c)
        ax.set_xticks(ticks, [f"{T[i].month}/{T[i].day}" for i in ticks]); ax.tick_params(labelsize=28); ax.grid(axis="y", alpha=.3)
        ax.text(-.06, 1.02, name, transform=ax.transAxes, va="bottom", ha="left", fontsize=56, zorder=12, bbox=dict(fc="white", ec="black", lw=3, pad=.15))
        ax.plot(n - 1, c[-1], "o", ms=30, color="#d00000", mec="white", mew=4, zorder=11)
        ax.annotate("今", (n - 1, c[-1]), xytext=(30, 0), textcoords="offset points", va="center", fontsize=40, color="#d00000", weight="bold", zorder=11)
        if g is None:
            ax.text(.5, .5, "今は測る波がない", transform=ax.transAxes, ha="center", va="center", fontsize=60, zorder=12, bbox=dict(fc="white"))
        else:
            draw_wave(ax, B, g, a, n)
    fig.savefig(path); plt.close(fig)


def main():
    B = bars(); W = compute(B)
    for no, month in enumerate(MONTHS, 1):
        d0 = pd.Timestamp(month + "-01"); d0 += pd.Timedelta(days=(7 - d0.dayofweek) % 7)
        for tag, kind, days in (("end", "終わり", 14), ("mid", "まん中", 7)):
            j = idx(B, d0 + pd.Timedelta(days=days)) - 1
            picture(B, W, d0, j, kind, OUT / f"wave_{tag}_{no}.png")
            out = []
            for r in ("R2", "R2x", "R3", "R3x"):
                g = seen(B, W, r, j)
                out.append(f"{r} none" if not g else f"{r} {'UP' if g['side']>0 else 'DN'} {g['s'][1]:.2f}@{(pd.Timestamp(g['s_time'])+JST):%y-%m-%d} -> {g['e'][1]:.2f}@{(pd.Timestamp(g['e_time'])+JST):%y-%m-%d} now {g['pct']:.0f}%")
            print(tag, no, f"{pd.Timestamp(B['H1']['start'][j]) + JST:%m-%d}", " | ".join(out))


if __name__ == "__main__":
    main()
