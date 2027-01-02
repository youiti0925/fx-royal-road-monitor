"""python -B pics.py : 8 entry scenes + 4 STOP scenes (seed 102). No outcome is computed or drawn."""
from detect import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = fm.FontProperties(fname="/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf").get_name()
OUT = ROOT / "docs/research/round102"
BG, INK, RED, BLUE = "#131a22", "#e8edf2", "#d8363f", "#2f86e0"
BANNER = "観測専用 / READY通知不可 / 売買未使用(実験)"


def draw(W, i, title, name, before=80):
    a, b = max(0, i - before + 1), i + 1
    x1 = W.S[1]
    fig, ax = plt.subplots(figsize=(16, 9), dpi=100, facecolor=BG); ax.set_facecolor(BG)
    for k, j in enumerate(range(a, b)):
        o, h, l, c = (x1[t][j] for t in "ohlc")
        col = "#ffffff" if c >= o else "#66717e"
        ax.plot([k, k], [l, h], color=col, lw=1.2)
        ax.add_patch(plt.Rectangle((k - .32, min(o, c)), .64, max(abs(c - o), .004), color=col))
    xs = np.arange(b - a)
    ax.plot(xs, x1["s75"][a:b], color=RED, lw=3); ax.plot(xs, x1["s20"][a:b], color=BLUE, lw=3)
    ax.tick_params(colors=INK, labelsize=13); ax.grid(color="#2a3440", lw=.7)
    for sp in ax.spines.values(): sp.set_color("#2a3440")
    ticks = np.arange(0, b - a, 12)
    ax.set_xticks(ticks, [pd.Timestamp(W.start[a + t]).strftime("%m/%d %H時") for t in ticks])
    ax.set_xlim(-1, b - a + 14)
    ax.set_title(title, color=INK, fontsize=21, pad=14)
    fig.text(.5, .975, BANNER, ha="center", va="top", color="#111", fontsize=18, bbox=dict(fc="#f2c200", ec="none"))
    fig.text(.01, .012, "赤 = 75本の平均線   青 = 20本の平均線   白 = 陽線、灰 = 陰線   1時間足 ドル円(時刻は世界標準時)", color=INK, fontsize=14)
    fig.subplots_adjust(left=.055, right=.985, top=.86, bottom=.09)
    return fig, ax, a, b


def note(ax, text, xy, xytext, color=INK):
    ax.annotate(text, xy=xy, xytext=xytext, color=color, fontsize=18, ha="center",
                arrowprops=dict(arrowstyle="->", color=color, lw=2), bbox=dict(fc="#1f2a36", ec=color), zorder=10)


def entry(W, e, num, prefix="", tag="真ん中の読み方"):
    s, i = e["s"], e["i"]; x = W.S[s]
    px = W.D.m["AskOpen" if s > 0 else "BidOpen"].values[W.fill_minute(i)]
    if s > 0: px = max(px, W.D.m.BidOpen.values[W.fill_minute(i)] + .004)
    stop = s * (e["low"] - .25 * (x["c"][i] - e["low"]))
    tp = px + (px - stop)
    up = "上向き" if s > 0 else "下向き"
    fig, ax, a, b = draw(W, i, f"場面{num}  {pd.Timestamp(W.end[i]):%Y-%m-%d %H時}  {'買い' if s > 0 else '売り'}({tag}・損切りはS1)", f"entry_{num}")
    n = b - a; lo, hi = min(ax.get_ylim()[0], stop, tp), max(ax.get_ylim()[1], stop, tp)
    pad = (hi - lo) * .14; ax.set_ylim(lo - pad, hi + pad); span = hi - lo + 2 * pad
    lo, hi = lo - pad, hi + pad
    for price, col, label in ((px, "#f2c200", "入る"), (stop, "#ff6b6b", "損切り"), (tp, "#4fd18b", "利確(1:1)")):
        ax.plot([n - 1.5, n + 6], [price, price], color=col, lw=3)
        ty = px if price == px else px + np.sign(price - px) * max(abs(price - px), span * .085)
        ax.text(n + 6.5, ty, f"{label}\n{price:.3f}", color=col, fontsize=17, va="center")
    top, bot = hi - span * .07, lo + span * .07
    far, near = (top, bot) if s > 0 else (bot, top)
    k75 = n - 14 if prefix else max(8, n - 55)   # F: point at the 75 SMA near the entry
    note(ax, f"75 SMA が{up}", (k75, W.S[1]["s75"][a + k75]), (n * (.3 if prefix else .12), near))
    t = [j for j in range(e["start"], i + 1) if x["l"][j] <= x["s20"][j] + MID["near"] * W.a[j]]
    j = min(t, key=lambda j: x["l"][j])
    note(ax, "20 SMA に寄った", (j - a, s * x["l"][j]), (n - 30, near), BLUE)
    note(ax, f"反発の{'陽線' if s > 0 else '陰線'}(確定)", (n - 1, s * x["h"][i]), (n - 17, far))
    fig.savefig(OUT / f"{prefix}entry_{num}.png", facecolor=BG); plt.close(fig)


def stopscene(W, i, num):
    sl = W.S[1]["slope"][i]
    fig, ax, a, b = draw(W, i, f"STOP{num}  {pd.Timestamp(W.end[i]):%Y-%m-%d %H時}  75 SMA が横ばい → 入らない", f"stop_{num}")
    y0, y1 = ax.get_ylim(); ax.set_ylim(y0, y1 + (y1 - y0) * .2)
    note(ax, f"STOP:75 SMA が横ばい\n(直近24本の動き = ふつうの足の {abs(sl):.1f} 本ぶん。1本未満は横ばい扱い)",
         (b - a - 12, W.S[1]["s75"][b - 12]), ((b - a) * .5, y1 + (y1 - y0) * .1), RED)
    fig.savefig(OUT / f"stop_{num}.png", facecolor=BG); plt.close(fig)


if __name__ == "__main__":
    W = H1(); rng = np.random.default_rng(102)
    E = W.signals()
    pick = sorted(rng.choice(len(E), 8, replace=False))
    for n, k in enumerate(pick, 1): entry(W, E[k], n)
    flat = np.flatnonzero((np.abs(W.S[1]["slope"]) < MID["slope"]) & (W.year > 0))
    ps = sorted(rng.choice(flat, 4, replace=False))
    for n, i in enumerate(ps, 1): stopscene(W, int(i), n)
    pd.DataFrame([dict(pic=f"entry_{n}", side=E[k]["s"], close_time=pd.Timestamp(W.end[E[k]["i"]])) for n, k in enumerate(pick, 1)]
                 + [dict(pic=f"stop_{n}", side=0, close_time=pd.Timestamp(W.end[i])) for n, i in enumerate(ps, 1)]).to_csv(
        ROOT / "research_pdca/sma_1h/tables/picture_scenes.csv", index=False)
    print("signals", len(E), {y: sum(e["year"] == y for e in E) for y in (1, 2)}, "flat bars", len(flat), "of", int((W.year > 0).sum()))
