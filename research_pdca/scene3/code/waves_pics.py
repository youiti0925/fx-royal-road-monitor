"""V1 above V2: 2023-03, 2022-06, 2023-08 (H4) and the daily. No outcomes."""
from draw import *

B = all_bars()
KEY = ["上の段=今までの形(V1)  下の段=直した形(V2)。太い黒=大きい波  細い青=小さい波  点線=まだ決まっていない波",
       "灰色の箱=前の波を8割以上戻したので、まとめて1つの横ばいにした所(終値が箱を出るまで)。8割は AI の仮定",
       "下の帯=その時にシステムが言えたこと(青=上 / だいだい=下 / 灰=レンジ / 白=不明)。波の線は後から見た形"]


def panel(ax, tf, variant, a, z, texts, daily=False):
    b = B[tf]; st, boxes = wave_states(b, variant)
    W = Waves(b)
    for i in range(min(len(b["c"]), z + 40)): W.step(i)
    candles(ax, b, a, z, .75)
    lo, hi = b["l"][a:z].min(), b["h"][a:z].max(); r = hi - lo
    ax.set_ylim(lo - r * .25, hi + r * .16); ax.set_xlim(a - 1, z)
    shown = draw_waves(ax, b, W, boxes if variant == "V2" else [], a, z)
    for x, end in shown:
        xm = (max(x["left"], a) + end) / 2
        if (end - max(x["left"], a)) < (z - a) * .03: continue
        t = ax.annotate("横ばいの箱", (xm, x["top"]), xytext=(0, 24), textcoords="offset points", ha="center", va="center",
                        fontsize=24, zorder=8, bbox=dict(fc="#e4e4df", ec="black"))
        texts.append((t, 1))
    P = W.big
    for n in range(1, len(P)):
        p, q = P[n-1], P[n]
        x0, x1 = max(p[1], a), min(q[1], z - 1)
        if x1 - x0 < (z - a) * (.04 if daily else .025): continue
        if any(x["left"] < x1 and x0 < end for x, end in shown): continue
        up = q[2] > p[2]; word = "大きい上げ" if up else "大きい下げ"
        if n >= 2:
            ratio = abs(q[2] - p[2]) / abs(p[2] - P[n-2][2])
            if ratio < 1: word = f"{'戻り' if up else '押し'} {ratio*100:.0f}%"
        xm = (x0 + x1) / 2; ym = p[2] + (q[2] - p[2]) * (xm - p[1]) / (q[1] - p[1])
        xm = min(max(xm, a + (z - a) * .04), z - (z - a) * .05)
        sg = 1 if n % 2 else -1
        t = ax.annotate(word, (xm, ym), xytext=(0, sg * 60), textcoords="offset points", ha="center", va="center", fontsize=24,
                        zorder=8, bbox=dict(fc="#fffbe0", ec="black", lw=1.5), arrowprops=dict(arrowstyle="-", color="black", lw=1.2))
        texts.append((t, sg))
    band = r * .08; y0 = lo - r * .23; i = a
    s = [x["dir"] for x in st]
    while i < z:
        j = i
        while j < z and s[j] == s[i]: j += 1
        ax.add_patch(Rectangle((i - .5, y0), j - i, band, fc=COL[s[i]], ec="#555" if s[i] == 9 else "none"))
        if (j - i) / (z - a) > .05:
            ax.text((i + j - 1) / 2, y0 + band / 2, WORD[s[i]], ha="center", va="center", color="white" if s[i] in (1, -1) else "black", fontsize=24)
        i = j
    ax.set_title(("V1(今までの形)" if variant == "V1" else "V2(直した形)"), loc="left", fontsize=34)
    dates(ax, b, a, z, daily)


def sheet(name, title, tf, a, z, daily=False):
    w, h = (30 if daily else 24), 25
    fig, axs = plt.subplots(2, 1, figsize=(w, h)); texts = []
    fig.subplots_adjust(left=.05, right=.98, top=1 - 4.2 / h, bottom=.035, hspace=.13)
    fig.text(.5, 1 - .2 / h, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, 1 - .95 / h, title, va="top", fontsize=38)
    for n, s in enumerate(KEY):
        fig.text(.02, 1 - (1.75 + n * .48) / h, s, va="top", fontsize=25)
    for ax, v in zip(axs, ("V1", "V2")):
        panel(ax, tf, v, a, z, texts, daily)
    nudge(fig, texts); fig.savefig(OUT / name, dpi=70); plt.close(fig)


for ym in ("2023-03", "2022-06", "2023-08"):
    w = np.flatnonzero(clock(B["H4"]).strftime("%Y-%m") == ym)
    sheet(f"waves_h4_{ym.replace('-', '')}_v1v2.png", f"ドル円 4時間足 {ym[:4]}年{int(ym[5:])}月", "H4", int(w[0]), int(w[-1]) + 1)
sheet("waves_daily_v1v2.png", "ドル円 日足 2022年2月〜2024年1月", "D", 0, len(B["D"]["c"]), daily=True)
