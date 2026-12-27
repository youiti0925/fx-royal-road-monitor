"""python -B cards.py <scratch dir with frames.pkl> : before-picture cards of D4 and D1, seed 89, round79 style."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import entry2 as run
import v2, own
from own import PIP
sys.path.insert(0, str(run.HERE.parent / "exit_design_pics"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import cards79 as C

OUT = run.HERE.parents[1] / "docs/research/round83"


def place(P, ax, r, B):
    """the frame of the rising line: the two lows, the line, where it was touched."""
    M = P.D.B["M15"]; u = int(r.u); s = r.s
    j = int(np.searchsorted(B["end"], M["end"][u], side="right")) - 1
    o, h, l, c = (list(B[k][:j+1]) for k in "ohlc")
    x0 = int(np.searchsorted(M["start"], B["end"][j]))
    if x0 <= u:
        o.append(M["o"][x0]); h.append(M["h"][x0:u+1].max()); l.append(M["l"][x0:u+1].min()); c.append(M["c"][u])
    o, h, l, c = map(np.array, (o, h, l, c))
    i1 = int(np.searchsorted(B["start"], np.datetime64(r.p1, "ns"))); i2 = int(np.searchsorted(B["start"], np.datetime64(r.p2, "ns")))
    y1, y2 = r.s * r.y1, r.s * r.y2
    lft = max(0, min(i1 - 15, len(c) - 70))
    o, h, l, c = (v[lft:] for v in (o, h, l, c)); i1 -= lft; i2 -= lft; n = len(c)
    C.candles(ax, o, h, l, c)
    slope = (y2 - y1) / (i2 - i1)
    now = y1 + slope * (j + 1 - lft - i1)
    assert abs(now - r.s * r.level) < 1e-6
    name = "上がる斜めの線" if s > 0 else "下がる斜めの線"
    C.labelled(ax, n, [(now, name, C.ORANGE, "-")], min(l.min(), y1, now), max(h.max(), y1, now), n - 1,
               height_in=4.4, size=15)
    ax.plot([i1, n], [y1, y1 + slope * (n - i1)], color=C.ORANGE, lw=3, zorder=5)
    ax.plot([i1, i2], [y1, y2], "o", color=C.ORANGE, ms=11, zorder=6)
    for k, (x, v) in enumerate(((i1, y1), (i2, y2)), 1):
        ax.annotate(f"{'安値' if s > 0 else '高値'}{k}", (x, v), xytext=(0, -16 if s > 0 else 16), textcoords="offset points",
                    ha="center", va="top" if s > 0 else "bottom", fontsize=15, color=C.ORANGE,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1), zorder=7)
    frame = "4時間足" if r.frame == "H4" else "1時間足"
    P.head(ax, f"② {frame}：{name}", f"2つの{'安値' if s > 0 else '高値'}を結んだ線。次に触る所を待つ")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W = v2.World()
    F = pd.read_pickle(Path(sys.argv[1]) / "frames.pkl")
    B = W.B[True]
    P = C.Pics.__new__(C.Pics)
    P.D = own.Data.__new__(own.Data); P.D.B = B; P.D.t = W.D.t
    P.line = C.direction_line(B["D"])
    rng = np.random.default_rng(89)
    for name, label in (("D4", "4時間の線"), ("D1", "1時間の線")):
        d = F[name]
        ix = sorted(rng.choice(len(d), min(6, len(d)), replace=False))
        paths = []
        for n, k in enumerate(ix, 1):
            e = d.iloc[k]; s = int(e.s)
            close = B["M15"]["c"][int(e.u)]
            r = pd.Series(dict(e, close=close, stop_pips=(close - e.stop) * s / PIP,
                               target_pips=(e.target - close) * s / PIP))
            fig = plt.figure(figsize=(C.W, C.H), dpi=100)
            C.title(fig, r, f"{label}{n}", 0.978, 0.955)
            a1, a2, a3 = (fig.add_axes(p) for p in ([0.04, 0.705, 0.92, 0.180], [0.04, 0.370, 0.92, 0.260], [0.04, 0.035, 0.92, 0.260]))
            P.daily(a1, r); place(P, a2, r, B[e.frame]); P.entry(a3, r, False)
            C.footer(fig)
            p = OUT / f"{name}_{n}.png"; fig.savefig(p, dpi=100); plt.close(fig); paths.append(p)
            print(name, n, r.time + pd.Timedelta("9h"), "buy" if s > 0 else "sell", "stop %.1f target %.1f" % (r.stop_pips, r.target_pips))
        C.sheet(paths, OUT / f"{name}_sheet.png")


if __name__ == "__main__":
    main()
