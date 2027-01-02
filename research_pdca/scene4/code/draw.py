"""shared drawing helpers (from wave_line2/code/pics.py, extended with the V2 box)."""
from scene import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 22, "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round101"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
COL = {1: "#2a78d6", -1: "#eb6834", 0: "#9a9a96", 9: "#ffffff"}
WORD = {1: "上", -1: "下", 0: "レンジ", 9: "不明"}


def clock(b):
    return pd.DatetimeIndex(b["start"]) + pd.Timedelta("7h")


def candles(ax, b, a, z, alpha=1.0):
    i = np.arange(a, z); o, h, l, c = (b[k][a:z] for k in "ohlc")
    ax.vlines(i, l, h, color="#8d8d86", lw=1, alpha=alpha)
    up = c >= o
    ax.bar(i[up], np.maximum(c - o, .003)[up], .7, o[up], color="white", edgecolor="#8d8d86", lw=1, alpha=alpha, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#8d8d86", edgecolor="#8d8d86", lw=1, alpha=alpha, zorder=2)


def dates(ax, b, a, z, daily=False, nmax=7):
    t = clock(b)
    if daily:
        ticks = [i for i in range(a + 1, z) if t[i].month != t[i-1].month and t[i].month % 3 == 1]
        ax.set_xticks(ticks, [f"{t[i].year}年{t[i].month}月" for i in ticks])
    else:
        ticks = list(range(a, z, max(1, (z - a) // nmax)))
        fine = (t[min(a+1, z-1)] - t[a]).total_seconds() < 6 * 3600
        ax.set_xticks(ticks, [f"{t[i].month}/{t[i].day}" + (f" {t[i].hour}時" if fine else "") for i in ticks])


def draw_waves(ax, b, W, boxes, a, z):
    """big = thick (boxed parts replaced by the box), small = thin, unfinished leg dashed. W fed up to z-1."""
    S = W.children(); P = W.big
    ax.plot([x[1] for x in S], [x[2] for x in S], color="#1f6fe0", lw=2, zorder=3)
    bx = [x for x in boxes if x["start"] < z]
    ends = [min(x["end"], z - 1) if x["end"] is not None and x["end"] < z else z - 1 for x in bx]
    pts = [(x[1], x[2]) for x in P]
    k = P[-1][1]
    tail = []
    if k < z - 1:
        arr = b["h"] if P[-1][0] == "L" else b["l"]
        e = k + 1 + int((np.argmax if P[-1][0] == "L" else np.argmin)(arr[k+1:z]))
        tail = [(k, P[-1][2]), (e, arr[e])]
    pieces, cur = [], []
    todo = list(zip(bx, ends))
    for p in pts + [(10**9, 0)]:
        while todo and p[0] > todo[0][0]["left"]:
            x, end = todo.pop(0)
            pieces.append(cur)
            closed = x["end"] is not None and x["end"] < z
            cur = [(end, x["top"] if x["side"] == 1 else x["bot"])] if closed else []
        if p[0] < 10**9 and not any(x["left"] < p[0] <= end for x, end in zip(bx, ends)):
            cur.append(p)
    pieces.append(cur)
    for q in pieces:
        if len(q) > 1: ax.plot(*zip(*q), color="black", lw=6, zorder=4, alpha=.85)
    if tail and not any(x["left"] <= tail[1][0] <= end for x, end in zip(bx, ends)):
        ax.plot(*zip(*tail), "--", color="black", lw=4.5, zorder=4)
    for x, end in zip(bx, ends):
        if end < a: continue
        x0 = max(x["left"], a)
        ax.add_patch(Rectangle((x0 - .5, x["bot"]), end - x0 + 1, x["top"] - x["bot"], fc="#c9c9c4", alpha=.35, ec="#333", lw=3, zorder=3.5))
    return [(x, end) for x, end in zip(bx, ends) if end >= a]


def history_marks(ax, ev, f, color, a):
    for j, k, side, kind in ev:
        if kind == "none" or j < a: continue
        m, ms, mfc = dict(bounce=("o", 13, color), **{"pass": ("X", 16, "black"), "flip": ("D", 15, "white")})[kind]
        ax.plot(j, f(j), m, ms=ms, mfc=mfc, mec=color if kind != "pass" else "white", mew=3 if kind == "flip" else 1.5, zorder=6)


def boxof(t, rd):
    t.update_positions(rd); t.update_bbox_position_size(rd)
    return t.get_bbox_patch().get_window_extent(rd).expanded(1.03, 1.08)


def nudge(fig, texts, step=26):
    """move captions in y (points) until none overlap."""
    fig.canvas.draw(); rd = fig.canvas.get_renderer(); left = 0
    for ax in fig.axes:
        placed = []
        for t, sg in [x for x in texts if x[0].axes is ax]:
            x0, y0 = t.xyann
            for n in range(40):
                off = (n + 1) // 2 * step * (sg if n % 2 else -sg)
                t.xyann = (x0, y0 + off)
                box = boxof(t, rd)
                if not any(box.overlaps(q) for q in placed) and box.y0 > ax.bbox.y0 and box.y1 < ax.bbox.y1: break
            else:
                left += 1
            placed.append(boxof(t, rd))
    if left: print("captions still overlapping:", left)
