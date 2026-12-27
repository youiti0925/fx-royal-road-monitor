"""python -B pics.py : pictures only (no totals). EXPERIMENT."""
from pb import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round118"
JST = pd.Timedelta("9h")
COL = {"X0": "#6e6e6e", "PB1": "#1560d0", "PB2": "#0a9a3c", "PB3": "#f07800"}
NAME = {"X0": "灰 X0 今まで：高値を越えたら", "PB1": "青 PB1 押しが終わったら",
        "PB2": "緑 PB2 青＋上の足も同じ向き", "PB3": "橙 PB3 緑＋前の高値の近くまで押した"}
SIZE = {"X0": 20, "PB1": 23, "PB2": 17, "PB3": 11}
BANNER = "観測専用 / READY通知不可 / 売買未使用"
listing = []


def figure(W, tf, j0, j1, head, path):
    x = W.S[tf]; b = W.B[tf]; n = j1 - j0; k = np.arange(n)
    o, h, l, c = (b[q][j0:j1] for q in "ohlc"); up = c >= o
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(24, 24), dpi=100, gridspec_kw=dict(height_ratios=[2.5, 1.35]), sharex=True)
    fig.subplots_adjust(left=.05, right=.99, top=.925, bottom=.075, hspace=.03)
    ax.vlines(k, l, h, color="#333", lw=1, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444", edgecolor="#333", lw=.8, zorder=3)
    lo, hi = l.min(), h.max(); R = hi - lo
    ax.set_ylim(lo - .06 * R, hi + .06 * R); ax.set_xlim(-1, n)
    P = None
    for P in marks_per_bar(b): pass
    ax.plot([q[1] - j0 for q in P], [q[2] for q in P], color="#8e44ad", lw=2, alpha=.55, zorder=4)
    for typ, bar, price, known in P:
        if j0 <= bar < j1: ax.plot(bar - j0, price, "o", ms=8, color="#8e44ad", zorder=5)
    pos = lambda i: int(np.searchsorted(x["start"], W.t[i], side="right") - 1 - j0)
    for row, v in enumerate(VARS):
        d, J = W.whole(tf, W.V[tf, v][0])
        y = 3 - row
        ax2.axhspan(y - .48, y + .48, color=COL[v], alpha=.07, lw=0)
        ax2.text(-.3, y + .42, NAME[v], fontsize=24, color=COL[v], weight="bold", va="top", zorder=8)
        shown = 0; items = []
        for r in d.itertuples():
            p, q = pos(r.i), pos(r.j) + (1 if r.at_end else 0)
            if q <= 0 or p >= n: continue
            buy = r.side > 0
            out = p < 0 or q > n
            items.append(f"{r.pips:+.0f}" + ("*" if out else ""))
            ax2.plot([max(p, 0), min(q, n - 1)], [y - .08] * 2, color=COL[v], lw=9 if buy else 5, ls="-" if buy else (0, (1.2, .5)), zorder=4)
            if 0 <= p < n:
                for a_, yy in ((ax, r.entry), (ax2, y - .08)):
                    a_.plot(p, yy, "^" if buy else "v", ms=SIZE[v] if a_ is ax else 20, color=COL[v], mec="black", mew=1.3, zorder=9)
            if 0 <= q < n and not r.at_end:
                for a_, yy in ((ax, r.exit), (ax2, y - .08)):
                    a_.plot(q, yy, "X", ms=SIZE[v] - 3 if a_ is ax else 17, color=COL[v], mec="black", mew=1.3, zorder=10)
            mid = min(max((max(p, 0) + min(q, n)) / 2, n * .02), n * .98)
            ax2.text(mid, y - .23 - .16 * (shown % 2), items[-1], ha="center", va="center", fontsize=21,
                     weight="bold", color="black", zorder=11)
            shown += 1
        if not items:
            ax2.text(n / 2, y - .08, "この画面では1回も入らない", ha="center", va="center", fontsize=24, color=COL[v])
        listing.append(dict(file=path.name, var=v, rides=" ".join(items)))
    ax2.set_ylim(-.52, 3.52); ax2.set_yticks([])
    t = pd.DatetimeIndex(x["start"][j0:j1]) + JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    ax2.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days])
    for a_ in (ax, ax2):
        a_.tick_params(labelsize=23); a_.grid(alpha=.22)
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .962, f"{head}　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　{'1時間足' if tf == 'H1' else '4時間足'}　どこで入るか4通り（降り方は全部同じ）【実験】",
             ha="center", va="top", fontsize=32)
    fig.text(.012, .006,
             "▲=買いで入った　▼=売りで入った　×=降りた（色ごと）　下の段の太い実線=買い中、細い点線=売り中　数字=1回の損益(pips、費用込み)　*=画面の外まで続く回\n"
             "紫の丸と線=山と谷（分かるのは少し後。入るのは分かってから）　降り方：押し安値（売りは戻り高値）を終値で割ったら次の足の始値で降りる\n"
             "PB1は「高値が切り上がり、押しの谷も切り上がったと分かった足の次」で入る。売りは上下を逆にした形",
             fontsize=23, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    W = PBWorld(); W.check_no_lookahead()
    x = W.S["H1"]
    for name, a, z, jp in (("h1_wave", "2022-03-14", "2022-04-04", "波が出ている3週間"),
                           ("h1_box", "2023-08-28", "2023-09-18", "行ったり来たりの3週間")):
        J = np.flatnonzero((x["start"] >= np.datetime64(a, "ns")) & (x["start"] < np.datetime64(z, "ns")))
        figure(W, "H1", J[0], J[-1] + 1, jp, OUT / f"{name}.png")
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    for m, (s, e) in enumerate(zip(edges[:-1], edges[1:]), 1):
        figure(W, "H4", int(t.searchsorted(s)), int(t.searchsorted(e)), f"ドル円 2年ぶん {m}/10", OUT / f"h4_{m:02d}.png")
    pd.DataFrame(listing).to_csv(HERE / "tables/picture_rides.csv", index=False)
    print(pd.DataFrame(listing).to_string(index=False))
