"""python -B cards.py <scratch dir with sets.pkl> : 6 cards (before / after) for the flagged cells S2x2 and S4, seed 92."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import sm as R
sys.path.insert(0, str(R.HERE.parent / "exit_design_pics"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import cards79 as C
from own import PIP

OUT = R.HERE.parents[1] / "docs/research/round89"
INFO = {"S2x2": ("5min", "5分足", "東京の箱（9時〜15時）", "15時より後に、箱の外で1分足が終わったら入る", "損切りは箱1つ分、利確は箱2つ分。日本の夜12時で終わり"),
        "S4": ("3min", "3分足", "基準の足（9:54〜9:57）の幅", "10時半から15分ごとに見て、足が丸ごと外なら入る", "損切りは東京の安値・高値、利確は損切りの1.5倍。NY17時で終わり")}


def panel(w, ax, name, e, after):
    rule, fname, boxname, when, how = INFO[name]
    s, i, x = int(e.s), int(e.i), int(e.x)
    t0 = w.ix(w.jt(pd.Timestamp(e.jst).normalize(), "08:00"))
    z = min((x + max(30, (x - t0) // 15)) if after else i, w.N)
    m = w.D.m.iloc[t0:z]
    g = m.groupby(m.t.dt.floor(rule)).agg(o=("BidOpen", "first"), h=("BidHigh", "max"), l=("BidLow", "min"), c=("BidClose", "last"))
    o, h, l, c = (g[k].values for k in "ohlc"); n = len(c)
    pos = lambda k: int(np.searchsorted(g.index.values, np.datetime64(pd.Timestamp(w.t[k]).floor(rule), "ns")))
    C.candles(ax, o, h, l, c)
    price, stop, tg = s * e.px, s * e.stop, s * e.tg
    b0, b1 = pos(int(e.box0)), pos(int(e.box1) - 1)
    ax.add_patch(Rectangle((b0 - .5, e.lo), b1 - b0 + 1, e.hi - e.lo, fc=C.BLUE, alpha=0.18, ec=C.BLUE, lw=2, zorder=1))
    ax.hlines([e.hi, e.lo], b0, n, colors=C.BLUE, lw=1.5, zorder=4)
    ax.annotate(boxname, ((b0 + b1) / 2, e.lo), xytext=(0, -6), textcoords="offset points", ha="left", va="top", fontsize=13, color=C.BLUE, zorder=7)
    sd, td = abs(price - stop) / PIP, abs(tg - price) / PIP
    xe = pos(i)
    C.labelled(ax, n, [(tg, f"利確\n{td:.0f} pips先", C.GREEN, (0, (5, 2))), (price, "入る値段", "black", (0, (5, 2))),
                       (stop, f"損切り\n{sd:.0f} pips先", C.RED, (0, (5, 2)))],
               min(l.min(), stop, tg), max(h.max(), stop, tg), max(0, min(xe, n - 1) - 10), room=0.28, height_in=6.0, size=15)
    ax.plot([min(xe, n - .5)], [price], "o", color="black", ms=11, zorder=7)
    for hh in (9, 12, 15, 18, 21, 0, 3):
        k = np.flatnonzero((g.index + pd.Timedelta("9h")).strftime("%H:%M") == f"{hh:02d}:00")
        if len(k):
            ax.text(k[0], -0.012, f"{hh}時", transform=ax.get_xaxis_transform(), fontsize=11, ha="center", va="top", color="#555555")
    act = "買う" if s > 0 else "売る"
    if after:
        p = e.pips0 - 0.5
        how_end = "損切り" if (x < e.E and e.pips0 < 0) else "利確" if x < e.E else "時間切れ"
        ex = price + s * e.pips0 * PIP
        ax.plot([pos(x)], [ex], "*", color=C.GREEN if p > 0 else C.RED, ms=24, mec="white", zorder=9)
        C.Pics.head(None, ax, f"{fname}：そのあと（{how_end}）", "★の所で終わった")
    else:
        C.Pics.head(None, ax, f"② {fname}：ここで{act}", when)


def main():
    scratch = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
    sets = pd.read_pickle(scratch / "sets.pkl")
    w = R.W(); B = w.DB; sma = pd.Series(B["c"]).rolling(20).mean().values
    for name in ("S2x2", "S4"):
        d = sets[name]; d["jst"] = pd.DatetimeIndex(d.time) + R.H9
        ix = sorted(np.random.default_rng(92).choice(len(d), 6, replace=False))
        before, aft = [], []
        for n, k in enumerate(ix, 1):
            e = d.iloc[k]; s = int(e.s)
            r = pd.Series(dict(s=s, time=pd.Timestamp(e.time)))
            label = f"{name} {n}"
            fig = plt.figure(figsize=(C.W, 14.0), dpi=100)
            C.title(fig, r, label, 0.975, 0.947)
            a1 = fig.add_axes([0.04, 0.655, 0.92, 0.215]); a2 = fig.add_axes([0.04, 0.085, 0.92, 0.475])
            j = int(np.searchsorted(B["end"], np.datetime64(e.time, "ns"), side="right")) - 1
            a0 = max(0, j - 79)
            o, h, l, c = (B[q][a0:j+1] for q in "ohlc")
            C.candles(a1, o, h, l, c)
            a1.plot(np.arange(len(c)), sma[a0:j+1], color=C.ORANGE, lw=3, zorder=4)
            C.Pics.head(None, a1, "① 日足（昨日まで）", ("オレンジは20日の平均の線。まだ20日分がない" if np.isnan(sma[j]) else f"オレンジは20日の平均の線。終値は線の{'上' if c[-1] > sma[j] else '下'}"))
            panel(w, a2, name, e, False)
            fig.text(0.5, 0.045, INFO[name][4], fontsize=13, ha="center")
            fig.text(0.5, 0.025, "他の人の手法を試した実験（王道とは別の手法）", fontsize=11, ha="center", color="#444444")
            C.footer(fig)
            p = OUT / f"{name}_{n}.png"; fig.savefig(p, dpi=100); plt.close(fig); before.append(p)

            fig = plt.figure(figsize=(C.W, 9.0), dpi=100)
            C.title(fig, r, label, 0.962, 0.918)
            a = fig.add_axes([0.04, 0.175, 0.92, 0.615])
            panel(w, a, name, e, True)
            p5 = e.pips0 - 0.5
            fig.text(0.5, 0.100, f"勝ち +{p5:.0f} pips" if p5 > 0 else f"負け −{-p5:.0f} pips", fontsize=30, weight="bold",
                     ha="center", color=C.GREEN if p5 > 0 else C.RED)
            fig.text(0.5, 0.045, "売値と買値の差と、追加0.5pipsを引いた数字（実験）", fontsize=12, ha="center")
            C.footer(fig)
            p = OUT / f"{name}_{n}_after.png"; fig.savefig(p, dpi=100); plt.close(fig); aft.append(p)
            print(name, n, e.jst, "buy" if s > 0 else "sell", round(float(p5), 1))
        C.sheet(before, OUT / f"{name}_sheet.png"); C.sheet(aft, OUT / f"{name}_after_sheet.png")


if __name__ == "__main__":
    main()
