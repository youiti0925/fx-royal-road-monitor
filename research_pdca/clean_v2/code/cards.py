"""python -B cards.py : before-picture cards (round79 style) of trades only in old / only in v2, seed 88."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import v2, own
from own import PIP
sys.path.insert(0, str(v2.HERE.parent / "exit_design_pics"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import cards79 as C

OUT = v2.HERE.parents[1] / "docs/research/round82"


def wave(P, ax, B, r):
    M = P.D.B["M15"]; u = r.u; s = r.s
    j = int(np.searchsorted(B["end"], M["end"][u], side="right")) - 1
    o, h, l, c = (list(B[k][:j+1]) for k in "ohlc")
    x0 = int(np.searchsorted(M["start"], B["end"][j]))
    if x0 <= u:
        o.append(M["o"][x0]); h.append(M["h"][x0:u+1].max()); l.append(M["l"][x0:u+1].min()); c.append(M["c"][u])
    o, h, l, c = map(np.array, (o, h, l, c))
    iz = int(np.searchsorted(B["start"], M["start"][r.ti], side="right")) - 1
    if M["start"][r.ti] >= B["end"][j]: iz = len(c) - 1
    ia, a, z = r.q, r.wstart, r.wtop
    lft = max(0, min(min(ia, iz) - 15, len(c) - 80))
    ia, iz = ia - lft, iz - lft
    o, h, l, c = (v[lft:] for v in (o, h, l, c))
    n = len(c)
    C.candles(ax, o, h, l, c)
    half, end = z - 0.5 * (z - a), z - 0.786 * (z - a)
    C.labelled(ax, n, [(half, "半分", C.ORANGE, "-"), (end, "78.6%の線", C.RED, "-")],
               min(l.min(), a, z), max(h.max(), a, z), min(ia, iz), height_in=4.4, size=16)
    ax.plot([ia, iz], [a, z], color=C.GREEN, lw=6, zorder=5, alpha=0.85)
    ax.plot([ia, iz], [a, z], "o", color=C.GREEN, ms=11, zorder=6)
    box = dict(fc="white", ec="none", alpha=0.85, pad=1)
    for x, v, text, below in ((ia, a, "始まり", s > 0), (iz, z, "終わり", s < 0)):
        ax.annotate(text, (x, v), xytext=(0, -14 if below else 14), textcoords="offset points", ha="center",
                    va="top" if below else "bottom", fontsize=16, color=C.GREEN, bbox=box, zorder=7)
    name = "4時間足" if r.htf == "H4" else "1時間足"
    P.head(ax, f"② {name}：波（緑の太い線）", "波の半分まで戻るのを待つ")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W = v2.World()
    E = {"old": W.entries(v2.OLD), "v2": W.entries(v2.V2)}
    keys = {k: set(zip(d.s, d.time)) for k, d in E.items()}
    rng = np.random.default_rng(88)
    for ver, other, tag, label in (("old", "v2", "old_only", "古い形だけ"), ("v2", "old", "v2_only", "直した形だけ")):
        d = E[ver]
        d = d[[(s, t) not in keys[other] for s, t in zip(d.s, d.time)]].sort_values("time").reset_index(drop=True)
        ix = sorted(rng.choice(len(d), min(6, len(d)), replace=False))
        print(tag, "pool", len(d))
        B = W.B[ver == "v2"]
        P = C.Pics.__new__(C.Pics)
        P.D = own.Data.__new__(own.Data); P.D.B = B; P.D.t = W.D.t
        P.line = C.direction_line(B["D"])
        paths = []
        for n, k in enumerate(ix, 1):
            e = d.iloc[k]; v, x = e.vis, e.bar; s = int(e.s)
            buf = W.buf(v, x); close = s * x["c"]; stop = s * (x["a"] - buf); target = s * x["z"]
            r = pd.Series(dict(s=s, htf=e.htf, u=int(e.u), q=int(e.q), ti=int(e.ti), time=e.time, wstart=s * x["a"], wtop=s * x["z"],
                               close=close, stop=stop, target=target, stop_pips=(close - stop) * s / PIP,
                               target_pips=(target - close) * s / PIP))
            fig = plt.figure(figsize=(C.W, C.H), dpi=100)
            C.title(fig, r, f"{label}{n}", 0.978, 0.955)
            a1, a2, a3 = (fig.add_axes(p) for p in ([0.04, 0.705, 0.92, 0.180], [0.04, 0.370, 0.92, 0.260], [0.04, 0.035, 0.92, 0.260]))
            P.daily(a1, r); wave(P, a2, B[e.htf], r); P.entry(a3, r, False)
            C.footer(fig)
            p = OUT / f"{tag}_{n}.png"; fig.savefig(p, dpi=100); plt.close(fig); paths.append(p)
            print(tag, n, pd.Timestamp(e.time) + pd.Timedelta("9h"), "buy" if s > 0 else "sell", e.htf,
                  "start %.3f end %.3f stop %.1f target %.1f" % (r.wstart, r.wtop, r.stop_pips, r.target_pips),
                  "end-before-start" if W.D.B["M15"]["start"][int(e.ti)] < B[e.htf]["start"][int(e.q)] else "")
        C.sheet(paths, OUT / f"{tag}_sheet.png")


if __name__ == "__main__":
    main()
