"""python -B pics.py : every E box (H4, daily) + two-year H4 strips -> docs/research/round109. No trade outcomes."""
from e import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round109"; OUT.mkdir(parents=True, exist_ok=True)
BANNER = "観測専用 / READY通知不可 / 売買未使用"
NAME = dict(D="日足", H4="4時間足")
B = bars()
BX = {(v, tf): recognise(B[tf], MINLEN[v]) for v in MINLEN for tf in ("H4", "D")}
T_ = {tf: clock(B[tf]) for tf in ("H4", "D")}


def candles(ax, tf, a, z):
    b = B[tf]; i = np.arange(a, z); o, h, l, c = (b[k][a:z] for k in "ohlc"); up = c >= o
    ax.vlines(i, l, h, color="#555", lw=1)
    ax.bar(i[up], np.maximum(c - o, .003)[up], .7, o[up], color="white", edgecolor="#555", lw=.8, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#555", edgecolor="#555", lw=.8, zorder=2)
    ax.set_xlim(a - 1, z); ax.margins(y=.08); ax.tick_params(labelsize=17)


def ticks(ax, tf, a, z, n):
    s = list(range(a, z, max(1, (z - a) // n)))
    ax.set_xticks(s, [f"{T_[tf][i].year % 100}/{T_[tf][i].month}/{T_[tf][i].day}" for i in s])


def shade(ax, a, z, x, color, alpha=.22):
    ax.add_patch(Rectangle((a - .5, x["bot"]), z - a + 1, x["top"] - x["bot"], fc=color, alpha=alpha, ec="none", zorder=1))


def head(fig, h, lines):
    fig.text(.5, 1 - .1 / h, BANNER, ha="center", va="top", fontsize=26, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    for k, s in enumerate(lines):
        fig.text(.015, 1 - (.75 + .42 * k) / h, s, va="top", fontsize=22 if k else 28)


def facts(m):
    return (f"真ん中を横切る{m['cross']}回 上半分{m['upper']*100:.0f}% ずれ{m['drift']:+.2f} "
            f"上端{m['top_bars']}本/下端{m['bot_bars']}本 最長の一方向{m['leg']*100:.0f}% 高さ{m['atr']:.1f}ATR")


def panel(ax, tf, j, x):
    b = B[tf]; n = len(b["c"]); a, z = span(x, n)
    lo, hi = max(0, a - 40), min(n, z + 26)
    candles(ax, tf, lo, hi); shade(ax, a, z, x, "#d08a00")
    mid = (x["top"] + x["bot"]) / 2
    ax.hlines([x["top"], x["bot"]], a - .5, z + .5, color="#222", lw=2.5, zorder=3)
    ax.hlines(mid, a - .5, z + .5, color="#222", lw=2, ls=":", zorder=3)
    side = np.sign(b["c"][a:z+1] - mid); prev = 0
    for k, s in enumerate(side):
        if s and prev and s != prev: ax.plot(a + k, mid, "x", ms=14, mew=3, color="#7000a0", zorder=5)
        prev = s or prev
    ax.axvline(x["start"], color="#007a30", lw=2.5, ls="--")
    end = "まだ続いている" if x["end"] is None else f"{T_[tf][x['end']]:%y/%m/%d}に{'上' if x['side'] == 1 else '下'}へ抜けた"
    ax.set_title(f"{tf}箱{j}  {NAME[tf]}  {T_[tf][a]:%y/%m/%d}から {end}  {z-a+1}本 分かった時には{late(x, n)*100:.0f}%経過\n"
                 f"分かった時: {facts(x['at_known'])}\n箱全体(後から): {facts(measure(b, a, z))}", loc="left", fontsize=16)
    ticks(ax, tf, lo, hi, 5)


KEY = "橙=箱 実線=天井と床(分かった時に固定) 点線=真ん中 紫×=終値が真ん中を横切った 緑の縦点線=システムが分かった時。日本時間。"
for tf in ("H4", "D"):
    bx = BX["E", tf]; parts = (len(bx) + 5) // 6
    for p in range(parts):
        fig, axs = plt.subplots(3, 2, figsize=(24, 19))
        fig.subplots_adjust(left=.035, right=.99, top=1 - 3.3 / 19, bottom=.025, hspace=.42, wspace=.09)
        head(fig, 19, [f"E の箱すべて {NAME[tf]} ({p+1}/{parts})", KEY, "緑の線より左の橙は、後から塗った部分(その時は箱と分かっていない)。"])
        for k, ax in enumerate(axs.flat):
            j = p * 6 + k
            if j < len(bx): panel(ax, tf, j + 1, bx[j])
            else: ax.axis("off")
        fig.savefig(OUT / f"e_{tf.lower()}_{p+1:02d}.png", dpi=100); plt.close(fig)

# ---- two-year H4 strips
n = len(B["H4"]["c"]); E, EE = BX["E", "H4"], BX["E-early", "H4"]
inE = np.zeros(n, bool)
for x in E:
    a, z = span(x, n); inE[a:z+1] = True
edges = np.linspace(0, n, 11).astype(int); pieces = list(zip(edges[:-1], edges[1:]))
for p in (0, 1):
    h = 2.6 + 4.6 * 5
    fig, axs = plt.subplots(5, 1, figsize=(24, h))
    fig.subplots_adjust(left=.035, right=.99, top=1 - 2.6 / h, bottom=.4 / h, hspace=.3)
    head(fig, h, [f"4時間足の2年分と E の箱 ({p+1}/2)", "橙=E の箱(番号は E箱の一覧と同じ)。緑の縦点線=E が分かった時。",
                  "青=E-early(最短12本)だけが足す区間(天井と床は E-early のもの)。"])
    for k, ax in enumerate(axs):
        a, z = pieces[p * 5 + k]; candles(ax, "H4", a, z)
        for j, x in enumerate(E, 1):
            s, e = span(x, n)
            if e < a or s >= z: continue
            shade(ax, s, e, x, "#d08a00", .3)
            ax.hlines([x["top"], x["bot"]], s - .5, e + .5, color="#222", lw=2)
            if a <= x["start"] < z: ax.axvline(x["start"], color="#007a30", lw=2, ls="--")
            ax.text(max(s, a) + .5, x["top"], f"箱{j}", fontsize=21, va="bottom", zorder=6)
        for x in EE:
            s, e = span(x, n)
            add = [i for i in range(max(s, a), min(e + 1, z)) if not inE[i]]
            for i in add: shade(ax, i, i, x, "#1565d8", .4)
        ax.set_title(f"4時間足 {p*5+k+1}  {T_['H4'][a]:%Y/%m/%d}~{T_['H4'][z-1]:%Y/%m/%d}", loc="left", fontsize=22)
        ax.set_xlim(a - 1, z); ticks(ax, "H4", a, z, 12)
    fig.savefig(OUT / f"c_h4_{p+1}.png", dpi=100); plt.close(fig)
