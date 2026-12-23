"""The one drawing function used by both parts. It gets only the bars up to and including the decision bar."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.transforms import offset_copy  # noqa: E402
from PIL import Image  # noqa: E402

GREEN, RED, BLUE = "#1a9850", "#d73027", "#1f4fd8"
MAX_CANDLES = 180


def draw(b, points, neck, side, path):
    """b: cut bars; points: [(bar, price)] in time order; neck: (a, b) in bar units of b; side: -1 top, +1 bottom."""
    n = len(b)
    k = int(np.ceil(n / MAX_CANDLES))
    m = n // k
    drop = n - m * k  # groups are counted from the right edge
    o = b.o[drop:].reshape(m, k)[:, 0]
    h = b.h[drop:].reshape(m, k).max(1)
    l = b.l[drop:].reshape(m, k).min(1)
    c = b.c[drop:].reshape(m, k)[:, -1]
    lo, hi = float(l.min()), float(h.max())
    pad = 0.05 * (hi - lo)
    ylo, yhi = lo - pad, hi + pad

    fig = plt.figure(figsize=(12, 8), dpi=100, facecolor="white")
    ax = fig.add_axes([0.01, 0.015, 0.98, 0.97])
    ax.axis("off")
    ax.set_xlim(-0.8, m - 1 + 3.5)
    ax.set_ylim(ylo, yhi)
    for q in (0.2, 0.4, 0.6, 0.8):
        ax.axhline(ylo + q * (yhi - ylo), color="#d9d9d9", lw=0.8, zorder=0)
    x = np.arange(m)
    col = np.where(c >= o, GREEN, RED)
    ax.add_collection(LineCollection([[(i, l[i]), (i, h[i])] for i in x], colors=col, linewidths=1.5 * 0.72,
                                     zorder=2))
    minh = (yhi - ylo) / 776  # one pixel
    boxes = []
    for i in x:
        y0, y1 = min(o[i], c[i]), max(o[i], c[i])
        if y1 - y0 < minh:
            y0, y1 = (y0 + y1 - minh) / 2, (y0 + y1 + minh) / 2
        boxes.append([(i - .35, y0), (i + .35, y0), (i + .35, y1), (i - .35, y1)])
    ax.add_collection(PolyCollection(boxes, facecolors=col, edgecolors="none", zorder=3))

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
    xa = max(0, (int(points[0][0]) - drop) // k)
    xs = np.array([xa, m - 1 + 3.0])
    bar = drop + xs * k + (k - 1) / 2  # bar index at the middle of a candle slot
    ax.plot(xs, neck[0] + neck[1] * bar, color="black", lw=1.2, ls="--", zorder=4)

    fig.canvas.draw()
    Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()).save(path)  # no text metadata
    plt.close(fig)
    return k, m
