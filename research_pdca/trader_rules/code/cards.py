"""python -B cards.py <scratch dir with sets.pkl> : 6 before-entry cards each for T1a and T1c, seed 90, round79 style."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import rules as R
import own
from own import PIP
sys.path.insert(0, str(R.HERE.parent / "exit_design_pics"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
import cards79 as C

OUT = R.HERE.parents[1] / "docs/research/round84"


def bars_to(W, B, a_min, u):
    """closed frame bars before signal minute u, plus the unfinished bar built from 1m bars up to u only."""
    j = int(np.searchsorted(B["end"], W.t[u] + R.MIN, side="right")) - 1
    o, h, l, c = (list(B[k][:j+1]) for k in "ohlc")
    x0 = int(np.searchsorted(W.t, B["end"][j]))
    if x0 <= u:
        bo, bh, bl, bc = a_min
        o.append(bo[x0]); h.append(bh[x0:u+1].max()); l.append(bl[x0:u+1].min()); c.append(bc[u])
    return [np.array(v) for v in (o, h, l, c)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sets = pd.read_pickle(Path(sys.argv[1]) / "sets.pkl")
    W = R.M(); B = W.W.B[True]
    bid = own.Walk(W.D).bid
    P = C.Pics.__new__(C.Pics)
    P.D = own.Data.__new__(own.Data); P.D.B = B; P.D.t = W.t
    P.line = C.direction_line(B["D"])
    for name, kind, label in (("T1a", "sma", "単純平均"), ("T1c", "ema", "指数平均")):
        d = sets[name]
        ix = sorted(np.random.default_rng(90).choice(len(d), 6, replace=False))
        c = pd.Series(B["H1"]["c"])
        ma = (c.rolling(200).mean() if kind == "sma" else c.ewm(span=200, adjust=False, min_periods=200).mean()).values
        paths = []
        for n, k in enumerate(ix, 1):
            e = d.iloc[k]; s = int(e.s); u = int(e.sig)
            price, stop, tg, px = s * e.line, s * e.stop, s * e.tg, s * e.px
            sd, td = abs(px - stop) / PIP, abs(tg - px) / PIP
            r = pd.Series(dict(s=s, time=pd.Timestamp(W.t[u]) + pd.Timedelta("1min")))
            act, updown = ("買う", "上") if s > 0 else ("売る", "下")
            fig = plt.figure(figsize=(C.W, C.H), dpi=100)
            C.title(fig, r, f"{'A' if name == 'T1a' else 'B'}{n}", 0.978, 0.955)
            a1, a2, a3 = (fig.add_axes(p) for p in ([0.04, 0.705, 0.92, 0.180], [0.04, 0.370, 0.92, 0.260], [0.04, 0.035, 0.92, 0.260]))
            P.daily(a1, r)

            # 1h: the average line, the previous extreme, the last swing
            o, h, l, cl = bars_to(W, B["H1"], bid, u)
            line = np.r_[ma[:int(e.k)], price][:len(cl)]
            q = int(e.q); run0 = int(e.k) - int(e.run)
            lft = max(0, min(q - 10, run0 - 10, len(cl) - 90))
            o, h, l, cl, line = (v[lft:] for v in (o, h, l, cl, line)); m = len(cl)
            C.candles(a2, o, h, l, cl)
            a2.plot(np.arange(m), line, color=C.ORANGE, lw=3, zorder=4)
            sw = B["H1"]["l"][q] if s > 0 else B["H1"]["h"][q]
            word_sw, word_tg = ("直近の安値", "前の高値") if s > 0 else ("直近の高値", "前の安値")
            C.labelled(a2, m, [(price, f"200本の\n{label}の線", C.ORANGE, "-"), (tg, word_tg, C.GREEN, "-"), (sw, word_sw, C.RED, "-")],
                       min(l.min(), stop, tg), max(h.max(), stop, tg), m - 1, room=0.34, height_in=4.4, size=15)
            a2.hlines([tg, sw], 0, m, colors=[C.GREEN, C.RED], linestyles="dashed", lw=1.5, zorder=3)
            a2.plot([q - lft], [sw], "o", color=C.RED, ms=11, zorder=6)
            a2.plot([m - 1], [price], "o", color="black", ms=10, zorder=7)
            P.head(a2, f"② 1時間足：200本の線まで{'下がって' if s > 0 else '上がって'}きた", f"ずっと線の{updown}にいた値段が、初めて線に触れた")

            # 15m: entry
            o, h, l, cl = bars_to(W, B["M15"], bid, u)
            o, h, l, cl = (v[-96:] for v in (o, h, l, cl)); m = len(cl)
            C.candles(a3, o, h, l, cl)
            f = lambda v: f"{v:.1f}" if v < 5 else f"{v:.0f}"
            C.labelled(a3, m, [(tg, f"利確\n{f(td)} pips先", C.GREEN, (0, (5, 2))), (price, "入る所", "black", (0, (5, 2))),
                               (stop, f"損切り\n{f(sd)} pips先", C.RED, (0, (5, 2)))],
                       min(l.min(), stop, tg), max(h.max(), stop, tg), max(0, m - 16), room=0.3, height_in=4.4)
            a3.plot([m - 1], [price], "o", color="black", ms=11, zorder=7)
            P.head(a3, f"③ 15分足：線に触れたら{act}", f"損切りは{word_sw}の少し{'下' if s > 0 else '上'}、利確は{word_tg}")
            fig.text(0.5, 0.020, "他のトレーダーの決まりを試した実験（王道とは別の手法）", fontsize=11, ha="center", color="#444444")
            C.footer(fig)
            p = OUT / f"{name}_{n}.png"; fig.savefig(p, dpi=100); plt.close(fig); paths.append(p)
            print(name, n, pd.Timestamp(r.time) + pd.Timedelta("9h"), "buy" if s > 0 else "sell", "stop %.0f target %.0f" % (sd, td))
        C.sheet(paths, OUT / f"{name}_sheet.png")


if __name__ == "__main__":
    main()
