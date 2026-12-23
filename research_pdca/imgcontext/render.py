"""Two-panel drawing function. It receives only bars that end at the decision bar (the last bar of both series)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.transforms import offset_copy  # noqa: E402
from PIL import Image  # noqa: E402

GREEN, RED, BLUE, LINE_T = "#1a9850", "#d73027", "#1f4fd8", "#00a000"
LEFT_MAX, RIGHT_MAX, SLOTS = 120, 120, 8
W, H = 1800, 800
PANEL_W, PANEL_H, PANEL_Y = 884, 784, 8
PANEL_X = (8, 908)


def merge(b, k, m):
    """Last m*k bars of b merged in groups of k counted from the right edge. Returns (o, h, l, c, dropped)."""
    drop = len(b) - m * k
    assert drop >= 0
    o = b.o[drop:].reshape(m, k)[:, 0]
    h = b.h[drop:].reshape(m, k).max(1)
    l = b.l[drop:].reshape(m, k).min(1)
    c = b.c[drop:].reshape(m, k)[:, -1]
    return o, h, l, c, drop


def big_shape(n, k):
    return min(LEFT_MAX, n // k)


def small_shape(n):
    k = int(np.ceil(n / RIGHT_MAX))
    return k, n // k


def _panel(fig, x0, o, h, l, c, extra):
    m = len(c)
    lo, hi = min(float(l.min()), *extra), max(float(h.max()), *extra)
    pad = 0.05 * (hi - lo)
    ylo, yhi = lo - pad, hi + pad
    ax = fig.add_axes([x0 / W, PANEL_Y / H, PANEL_W / W, PANEL_H / H])
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#bbbbbb")
        s.set_linewidth(0.8)
    ax.set_xlim(-0.8, m - 1 + SLOTS + 0.8)
    ax.set_ylim(ylo, yhi)
    x = np.arange(m)
    col = np.where(c >= o, GREEN, RED)
    ax.add_collection(LineCollection([[(i, l[i]), (i, h[i])] for i in x], colors=col, linewidths=1.0, zorder=3))
    minh = (yhi - ylo) / PANEL_H  # one pixel
    boxes = []
    for i in x:
        y0, y1 = min(o[i], c[i]), max(o[i], c[i])
        if y1 - y0 < minh:
            y0, y1 = (y0 + y1 - minh) / 2, (y0 + y1 + minh) / 2
        boxes.append([(i - .375, y0), (i + .375, y0), (i + .375, y1), (i - .375, y1)])
    ax.add_collection(PolyCollection(boxes, facecolors=col, edgecolors="none", zorder=4))
    return ax


def _marks(fig, ax, m, side, P, S, T, frac):
    """Arrow from P in the empty slots, S and T lines over the last `frac` of the panel (behind the candles)."""
    x0, x1 = ax.get_xlim()
    ylo, yhi = ax.get_ylim()
    start = x1 - frac * (x1 - x0)
    for y, colour, letter, away in ((S, RED, "S", -side), (T, LINE_T, "T", side)):
        ax.plot([start, x1], [y, y], color=colour, lw=1.6, zorder=2, solid_capstyle="butt")
        # each letter sits beyond its own line, away from the entry, so S and T never collide
        ax.text(m - 1 + 6.3, y, letter, color=colour, fontsize=12, fontweight="bold", ha="center",
                va="bottom" if away > 0 else "top", zorder=6,
                transform=offset_copy(ax.transData, fig=fig, y=away * 1.5, units="points"))
    room = ((yhi - P) if side > 0 else (P - ylo)) / (yhi - ylo) * PANEL_H
    length = min(70.0, room - 4)  # pixels
    tip = P + side * length * (yhi - ylo) / PANEL_H
    ax.annotate("", xy=(m - 1 + 2.5, tip), xytext=(m - 1 + 2.5, P), zorder=5,
                arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.7", color="black", lw=2.2,
                                shrinkA=0, shrinkB=0))


def draw(big, K, first_big, small, points, neck, side, P, S, T, path):
    """big: bars for the left panel, K per candle; first_big: index in `big` of the pattern's first point.
    small: bars of the right panel; points [(bar, price)] and neck (a, b) in bar units of small.
    side: -1 sell, +1 buy. P, S, T: entry, stop, target prices."""
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100, facecolor="white")

    m = big_shape(len(big), K)
    o, h, l, c, drop = merge(big, K, m)
    ax = _panel(fig, PANEL_X[0], o, h, l, c, (S, T))
    jp = max(0, (first_big - drop) // K)
    ax.add_patch(Rectangle((jp - 0.5, 0), m - jp, 1, transform=ax.get_xaxis_transform(), facecolor="#d6e9fb",
                           edgecolor="none", zorder=0))
    _marks(fig, ax, m, side, P, S, T, 0.12)

    k, m = small_shape(len(small))
    o, h, l, c, drop = merge(small, k, m)
    ax = _panel(fig, PANEL_X[1], o, h, l, c, (S, T))
    top = side < 0
    for j, (i, _) in enumerate(points):
        s = max(0, (int(i) - drop) // k)
        is_high = (j % 2 == 0) == top
        sign = 1 if is_high else -1
        y = h[s] if is_high else l[s]
        ax.plot([s], [y], marker="v" if is_high else "^", ms=9, color=BLUE, ls="none", clip_on=False, zorder=5,
                transform=offset_copy(ax.transData, fig=fig, y=sign * 8, units="points"))
        ax.text(s, y, "ABCDE"[j], color=BLUE, fontsize=13, fontweight="bold", ha="center", va="center", zorder=5,
                transform=offset_copy(ax.transData, fig=fig, y=sign * 21, units="points"))
    xs = np.array([max(0, (int(points[0][0]) - drop) // k), ax.get_xlim()[1]])
    bar = drop + xs * k + (k - 1) / 2  # bar index at the middle of a candle slot
    ax.plot(xs, neck[0] + neck[1] * bar, color="black", lw=1.2, ls="--", zorder=3.5, scaley=False, scalex=False)
    _marks(fig, ax, m, side, P, S, T, 0.30)

    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()).save(path)  # no text metadata
    plt.close(fig)
