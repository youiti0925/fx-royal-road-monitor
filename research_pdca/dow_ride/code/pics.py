"""python -B pics.py : pictures only (no totals). EXPERIMENT."""
from dow import *
import importlib.util
spec = importlib.util.spec_from_file_location("pics1", ROOT / "research_pdca/sma_ride/code/pics.py")
p1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(p1)   # fonts, banner, same windows()
plt, Image = p1.plt, p1.Image
OUT = ROOT / "docs/research/round115"
JST = pd.Timedelta("9h")


def panel(ax, W, tf, j0, j1, mode, title):
    x = W.S[tf]; b = W.B[tf]; n = j1 - j0; k = np.arange(n)
    o, h, l, c = (b[q][j0:j1] for q in "ohlc"); up = c >= o
    want, level, P = W.D[tf]
    d, J = W.whole(tf, want if mode == "DOW" else W.want(tf, "A0"))
    ax.vlines(k, l, h, color="#222", lw=1, zorder=3)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#222", lw=.8, zorder=4)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#222", edgecolor="#222", lw=.8, zorder=4)
    lo, hi = l.min(), h.max(); R = hi - lo
    if mode == "A0":
        ax.plot(k, x["s20"][j0:j1], color="#1560c0", lw=3, zorder=5)
        lo = min(lo, np.nanmin(x["s20"][j0:j1])); hi = max(hi, np.nanmax(x["s20"][j0:j1])); R = hi - lo
    ax.set_ylim(lo - .25 * R, hi + .08 * R); ax.set_xlim(-1, n)
    pos = lambda i: int(np.searchsorted(x["start"], W.t[i], side="right") - 1 - j0)
    if mode == "DOW":
        ax.plot([q[1] - j0 for q in P], [q[2] for q in P], color="#6a1b9a", lw=1.8, alpha=.6, zorder=5)
        for typ, bar, price, known in P:
            if not j0 <= bar < j1: continue
            y = price + .025 * R * (1 if typ == "H" else -1)
            ax.plot(bar - j0, y, "o", ms=8, color="#6a1b9a", zorder=6)
            if known < j1:
                ax.plot([bar - j0, known - j0], [y, y], ":", color="#ef6c00", lw=2, zorder=6)
                ax.plot([known - j0] * 2, [y - .016 * R, y + .016 * R], color="#ef6c00", lw=3, zorder=6)
    shown = 0
    for r in d.itertuples():
        p, q = pos(r.i), pos(r.j) + (1 if r.at_end else 0)
        if q <= 0 or p >= n: continue
        col = "#2eaa4f" if r.side > 0 else "#e0403a"
        ax.axvspan(max(p, 0) - .5, min(q, n) - .5, color=col, alpha=.18, lw=0, zorder=1)
        if mode == "DOW":      # level[b-1] is what the close of bar b is tested against
            bars = np.arange(J[r.k0] + 1, (J[r.k1] if not r.at_end else J[-1]) + 1)
            bars = bars[(bars >= j0) & (bars < j1)]
            if len(bars):
                ax.step(np.r_[bars, bars[-1] + 1] - j0 - .5, np.r_[level[bars - 1], level[bars[-1] - 1]], where="post",
                        color="#00701a" if r.side > 0 else "#b00010", lw=4, zorder=7)
        if 0 <= p < n:
            ax.plot(p, l[p] - .06 * R if r.side > 0 else h[p] + .06 * R, marker="^" if r.side > 0 else "v", ms=19,
                    color="#0a9d3c" if r.side > 0 else "#e01018", mec="black", mew=1.5, zorder=9)
        if 0 <= q < n and not r.at_end:
            ax.plot(q, r.exit, "X", ms=18, color="#ffcc00", mec="black", mew=1.8, zorder=10)
        mid = min(max((max(p, 0) + min(q, n)) / 2 - .5, n * .025), n * .975)
        many = mode == "A0"
        yy = lo - .235 * R + (shown % (5 if many else 3)) * (.04 if many else .06) * R
        ax.text(mid, yy, f"{r.pips:+.0f}" + ("*" if p < 0 or q > n else ""), ha="center", va="bottom", fontsize=21 if many else 28,
                weight="bold", color="#0a6b26" if r.side > 0 else "#a0141a", zorder=11)
        shown += 1
    t = pd.DatetimeIndex(x["start"][j0:j1]) + JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    ax.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days]); ax.tick_params(labelsize=22)
    ax.grid(alpha=.2); ax.set_title(title, fontsize=30, loc="left", pad=10)
    return t


BANNER = "観測専用 / READY通知不可 / 売買未使用"
LEGEND = ("▲=ここで買いで乗った　▼=ここで売りで乗った　黄色の×=ここで降りた　緑の背景=買い中　赤の背景=売り中　白=何も持たない\n"
          "太い段々の線=「ここを終値で割ったら降りる」線（押し安値・戻り高値）　紫の丸と線=山と谷　橙の縦棒=その山・谷だと分かった足\n"
          "数字=1回の損益(pips、費用込み)　*=画面の外まで続く回　【実験】")


def figure(W, tf, j0, j1, modes, head, path):
    n = len(modes); H = 14.0 * n + 1.4
    fig, axes = plt.subplots(n, 1, figsize=(24, H), dpi=100, squeeze=False)
    fig.subplots_adjust(left=.045, right=.992, top=1 - 2.1 / H, bottom=1.9 / H, hspace=.14)
    names = {"DOW": "波に乗る（高値を越えたら乗り、押し安値を終値で割ったら降りる）", "A0": "くらべる相手：今まで（終値が20本平均をまたいだら乗り降り。青=20本平均）"}
    t = None
    for ax, m in zip(axes[:, 0], modes):
        t = panel(ax, W, tf, j0, j1, m, names[m])
    fig.text(.5, 1 - .1 / H, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, 1 - .75 / H, f"{head}　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　{'1時間足' if tf == 'H1' else '4時間足'}", ha="center", va="top", fontsize=34)
    fig.text(.01, .12 / H, LEGEND, fontsize=23, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    W = DowWorld()
    win = p1.windows(W); x = W.S["H1"]
    for kind, jp in (("wave", "波が出ている3週間"), ("box", "行ったり来たりの3週間")):
        J = np.flatnonzero((x["start"] >= win[kind]) & (x["start"] < win[kind] + p1.D21))
        figure(W, "H1", J[0], J[-1] + 1, ("DOW", "A0"), jp, OUT / f"h1_{kind}.png")
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    for m, (s, e) in enumerate(zip(edges[:-1], edges[1:]), 1):
        figure(W, "H4", int(t.searchsorted(s)), int(t.searchsorted(e)), ("DOW",), f"ドル円 2年ぶん {m}/10", OUT / f"h4_{m:02d}.png")
