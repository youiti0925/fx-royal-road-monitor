"""python -B pics.py : every E2 box (H4, daily) + two-year H4 strips -> docs/research/round110. No trade outcomes."""
from e2 import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round110"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
NAME = dict(D="日足", H4="4時間足")
B = bars(); C = {tf: clock(B[tf]) for tf in ("H4", "D")}
BX = {tf: recognise(B[tf]) for tf in ("H4", "D")}
WHY = dict(close_above="終値が上へ抜けた", close_below="終値が下へ抜けた", open="まだ続いている", short="短い", low="低すぎ",
           tall="高くなりすぎ", cross="横切りが足りない", imbalance="上下に偏った", drift="傾いた", edge="端に触れていない", leg="一方向が長すぎ")


def why(w):
    return "・".join(WHY[k] for k in w.split())


def candles(ax, tf, a, z):
    b = B[tf]; i = np.arange(a, z); o, h, l, c = (b[k][a:z] for k in "ohlc"); up = c >= o
    ax.vlines(i, l, h, color="#555", lw=1)
    ax.bar(i[up], np.maximum(c - o, .003)[up], .7, o[up], color="white", edgecolor="#555", lw=.8, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#555", edgecolor="#555", lw=.8, zorder=2)
    ax.set_xlim(a - 1, z); ax.margins(y=.08); ax.tick_params(labelsize=17)


def ticks(ax, tf, a, z, n):
    s = list(range(a, z, max(1, (z - a) // n)))
    ax.set_xticks(s, [f"{C[tf][i].year % 100}/{C[tf][i].month}/{C[tf][i].day}" for i in s])


def head(fig, h, lines):
    fig.text(.5, 1 - .1 / h, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    for k, s in enumerate(lines):
        fig.text(.015, 1 - (.75 + .45 * k) / h, s, va="top", fontsize=23 if k else 30)


def facts(m):
    return f"高さ{m['atr']:.1f}ATR  真ん中を横切る{m['cross']}回  前半と後半のずれ{m['drift']:+.2f}  上半分{m['upper']*100:.0f}%"


def panel(ax, tf, j, x):
    b = B[tf]; n = len(b["c"]); a, z = span(x, n)
    lo, hi = max(0, a - 40), min(n, z + 26)
    candles(ax, tf, lo, hi)
    ax.add_patch(Rectangle((a - .5, x["bot"]), z - a + 1, x["top"] - x["bot"], fc="#d08a00", alpha=.22, ec="none", zorder=1))
    mid = (x["top"] + x["bot"]) / 2
    ax.hlines([x["top"], x["bot"]], a - .5, z + .5, color="#222", lw=2.5, zorder=3)
    ax.hlines(mid, a - .5, z + .5, color="#222", lw=2, ls=":", zorder=3)
    side = np.sign(b["c"][a:z+1] - mid); prev = 0
    for k, s in enumerate(side):
        if s and prev and s != prev: ax.plot(a + k, mid, "x", ms=14, mew=3, color="#7000a0", zorder=5)
        prev = s or prev
    ax.axvline(x["start"], color="#007a30", lw=3, ls="--")
    end = "まだ続いている" if x["end"] is None else f"{C[tf][x['end']]:%y/%m/%d}に終了({why(x['why'])})"
    ax.set_title(f"箱{j}  {C[tf][a]:%y/%m/%d}から {end}\n"
                 f"全部で{z-a+1}本  分かった時には{late(x, n)*100:.0f}%経過  その後{z-x['start']}本\n"
                 f"分かった時: {facts(x['at_known'])}\n箱全体(後から): {facts(measure(b, a, z))}", loc="left", fontsize=18)
    ticks(ax, tf, lo, hi, 5)


KEY = "橙=箱  実線=天井と床(分かった時に固定)  点線=真ん中  紫×=終値が真ん中を横切った  緑の縦点線=システムが分かった時"
for tf in ("H4", "D"):
    bx = BX[tf]; parts = (len(bx) + 5) // 6
    for p in range(parts):
        fig, axs = plt.subplots(3, 2, figsize=(24, 20))
        fig.subplots_adjust(left=.035, right=.99, top=1 - 3.6 / 20, bottom=.025, hspace=.48, wspace=.09)
        head(fig, 20, [f"E2 の箱すべて {NAME[tf]} ({p+1}/{parts})", KEY, "緑の線より左の橙は、後から塗った部分(その時は箱と分かっていない)。日本時間。"])
        for k, ax in enumerate(axs.flat):
            j = p * 6 + k
            if j < len(bx): panel(ax, tf, j + 1, bx[j])
            else: ax.axis("off")
        fig.savefig(OUT / f"e2_{tf.lower()}_{p+1:02d}.png", dpi=100); plt.close(fig)

# ---- two-year H4 strips with two thin N=40 bands (past 40 bars only, at every bar)
n = len(B["H4"]["c"]); X = immediate(B["H4"], 40)
BANDS = [("ratio", "進み方", 0.0, 0.4), ("height", "帯の高さ", 4.0, 11.0)]
edges = np.linspace(0, n, 11).astype(int); pieces = list(zip(edges[:-1], edges[1:]))
cmap = plt.get_cmap("Greens_r").copy(); cmap.set_bad("#ffffff")
for p in (0, 1):
    h = 3.6 + 5.6 * 5
    fig = plt.figure(figsize=(24, h))
    gs = fig.add_gridspec(5, 1, left=.075, right=.99, top=1 - 3.6 / h, bottom=.35 / h, hspace=.22)
    head(fig, h, [f"4時間足の2年分と E2 の箱 ({p+1}/2)", "橙=E2の箱(番号は一覧と同じ)。緑の縦点線=箱だと分かった時。",
                  "下の細い帯は、その時点までの直近40本だけで計算。濃い緑ほど「値段がどこにも進んでいない」。白=動いている、または計算前。",
                  "進み方=40本の正味の動き÷1本ごとの動きの合計(0で濃、0.4以上で白)。帯の高さ=40本の高値~安値(4ATR以下で濃、11ATR以上で白)。"])
    for k in range(5):
        a, z = pieces[p * 5 + k]
        sub = gs[k].subgridspec(3, 1, height_ratios=[10, .9, .9], hspace=.06)
        ax = fig.add_subplot(sub[0]); candles(ax, "H4", a, z)
        for j, x in enumerate(BX["H4"], 1):
            s, e = span(x, n)
            if e < a or s >= z: continue
            ax.add_patch(Rectangle((s - .5, x["bot"]), e - s + 1, x["top"] - x["bot"], fc="#d08a00", alpha=.3, zorder=1))
            ax.hlines([x["top"], x["bot"]], s - .5, e + .5, color="#222", lw=2)
            if a <= x["start"] < z: ax.axvline(x["start"], color="#007a30", lw=2.5, ls="--")
            ax.text(max(s, a) + .5, x["top"], f"箱{j}", fontsize=22, va="bottom", zorder=6)
        ax.set_title(f"{C['H4'][a]:%Y/%m/%d}~{C['H4'][z-1]:%Y/%m/%d}", loc="left", fontsize=22)
        ax.set_xlim(a - .5, z - .5); ax.set_xticks([])
        for r, (key, label, v0, v1) in enumerate(BANDS):
            bx_ = fig.add_subplot(sub[1 + r])
            bx_.imshow(np.ma.masked_invalid(X[key][a:z])[None, :], aspect="auto", cmap=cmap, vmin=v0, vmax=v1,
                       interpolation="nearest", extent=(a - .5, z - .5, 0, 1))
            bx_.set_yticks([.5], [label], fontsize=20); bx_.set_xlim(a - .5, z - .5)
            if r == 0: bx_.set_xticks([])
            else: ticks(bx_, "H4", a, z, 12); bx_.set_xlim(a - .5, z - .5)
    fig.savefig(OUT / f"c_h4_{p+1}.png", dpi=100); plt.close(fig)
