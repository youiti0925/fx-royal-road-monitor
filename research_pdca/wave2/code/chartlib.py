"""Candlestick drawing shared by pack.py, vision2 and chartpack.py."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

JA = False
for _f in ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
    try:
        font_manager.fontManager.addfont(_f)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=_f).get_name()
        JA = True
        break
    except (OSError, RuntimeError):
        pass
plt.rcParams["axes.unicode_minus"] = False


def candles(ax, b, a, z):
    a, z = max(0, a), min(len(b), z)
    x = np.arange(a, z)
    o, h, l, c = b.o[a:z], b.h[a:z], b.l[a:z], b.c[a:z]
    col = np.where(c >= o, "#1a9850", "#d73027")
    rng = h.max() - l.min()
    ax.vlines(x, l, h, colors=col, linewidth=0.8)
    lw = max(1.0, min(6.0, 520 / max(1, z - a)))
    ax.vlines(x, np.minimum(o, c) - rng * .0007, np.maximum(o, c) + rng * .0007, colors=col, linewidth=lw)
    ax.set_xlim(a - 1, z)
    ax.yaxis.tick_right()
    ax.grid(color="#dddddd", linewidth=.5)
    ax.set_axisbelow(True)
    return a, z


def shape(ax, b, e, a, z, levels=True):
    """Skeleton polyline, part labels, neckline, stop, target of one event."""
    pts = sorted((v[0], v[1], k) for k, v in e.parts.items() if a <= v[0] < z)
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color="#2166ac", lw=1.6, alpha=.85)
    for i, p, k in pts:
        up = p >= (b.h[i] + b.l[i]) / 2
        ax.annotate(k, (i, p), textcoords="offset points", xytext=(0, 7 if up else -14), ha="center", fontsize=10,
                    color="#08306b", fontweight="bold")
    x = np.array([max(a, pts[0][0]), z - 1])
    s = e.side
    if e.upper is not None:
        for line in (e.upper, e.lower):
            ax.plot(x, line[0] + line[1] * x, color="black", lw=1, ls="--")
    else:
        ax.plot(x, e.neck_a + e.neck_b * x, color="black", lw=1.1, ls="--", label="ネックライン" if JA else "neckline")
    if not levels:
        return
    if np.isfinite(e.stop):
        stop, tg = e.stop, e.target
    elif e.upper is None:
        stop = e.tops()[-1][1] - s * 0.3 * e.atr
        tg = e.neck(e.t_forming) + s * e.height
    else:
        return
    ax.axhline(stop, color="#b2182b", lw=1, ls=":", label="損切り" if JA else "stop")
    ax.axhline(tg, color="#1b7837", lw=1, ls=":", label="目標" if JA else "target")
