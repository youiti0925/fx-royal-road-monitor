"""python -B pics.py : 8 small-size E2 trades of row RC+N+F3, every N-th (../PREREG.md). EXPERIMENT."""
from rc2 import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round134"
JST = P0.JST


def reason(u):
    up = u["side"] > 0
    return {"neck": "首の線を割った" if up else "首の線の上に戻った", "stairs": "階段を割った" if up else "階段を上に抜けた",
            "F3": "半分戻された", "stop": "遠い損切りに当たった", "end": "期間の終わり"}[u["how"]]


def picture(W, no, nth, total, u, path):
    b, t = W.B["M15"], W.t; s = u["sig"]; sg = u["side"]; up = sg > 0
    bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a = max(min(s["i1"] - 15, ie - 30), 0)
    e = min(len(b["c"]), jx + max(30, int(.6 * (jx - ie))) + 1); n = e - a
    o, h, l, c = (b[k][a:e] for k in "ohlc")
    neck, entry = u["neck"], u["entry"]
    risk = u["nd"] + .5
    fig = plt.figure(figsize=(24, 24), dpi=100)
    ax = fig.add_axes([.07, .21, .72, .69])
    P0.candles(ax, o, h, l, c, lw=1.8 if n < 200 else 1.0)
    lo, hi = min(l.min(), u["stop"]), max(h.max(), u["stop"]); R = hi - lo
    ax.set_ylim(lo - .14 * R, hi + .14 * R); ax.set_xlim(-2, n + 2)
    xe, xx = ie - a, jx - a
    ax.plot([s["i1"] - a, xx], [neck] * 2, color="#7a1fb4", lw=6, zorder=7)
    ax.plot([xx, n + 2], [neck] * 2, color="#7a1fb4", lw=2, alpha=.45, zorder=6)
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        x = st["known"] - a + .5; xs += [x, x]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    ax.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    # half of the best open profit (F3), once armed
    hx, hy, best, armed = [], [], 0.0, False
    for j in range(ie, jx + 1):
        q0 = max(int(np.searchsorted(t, b["start"][j])), u["i"]); q1 = min(int(np.searchsorted(t, b["end"][j])), u["j"] + 1)
        if j == jx and u["how"] != "stop": break
        if q1 > q0:
            v = W.bh[q0:q1].max() if up else W.al[q0:q1].min()
            best = max(best, sg * (v - entry))
        if best > 0 and best >= u["nd"] * PIP:
            armed = True; hx += [j - a + .5, j - a + 1.5]; hy += [entry + sg * best / 2] * 2
    if armed: ax.plot(hx, hy, color="#0a7a2c", lw=4, ls="-.", zorder=6.4)
    ax.plot([xe, n + 2], [u["stop"]] * 2, color="#d00000", lw=2.5, ls="--", zorder=5)
    ax.plot([xe, n + 2], [entry] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    for x, p in ((s["i1"], s["p1"]), (s["i2"], s["p2"])):
        ax.plot(x - a, p, "o", ms=30, mfc="none", mec="#555555", mew=3, zorder=9)
    ax.annotate("1つ目の" + ("底" if up else "天井"), (s["i1"] - a, s["p1"]), xytext=(0, -45 if up else 45), textcoords="offset points", ha="center", va="center", fontsize=24)
    ax.plot(xe, entry, "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    # right-hand labels, spread so they do not overlap
    items = [(neck, f"首の線 {neck:.3f}\n負けたら −{risk:.0f} pips", "#7a1fb4"), (entry, f"入った値段\n{entry:.3f}", "#1560d0"),
             (u["stop"], f"遠い損切り(予備)\n{u['stop']:.3f}", "#d00000")]
    if u["steps"]: items.append((lv[-1], f"階段の線\n{lv[-1]:.3f}", "#e06000"))
    if armed: items.append((hy[-1], f"一番いい所の半分\n{hy[-1]:.3f}", "#0a7a2c"))
    items.sort(key=lambda z: z[0])
    gap = .085 * R; ys = []
    for y, _, _ in items: ys.append(y if not ys else max(y, ys[-1] + gap))
    shift = np.mean(ys) - np.mean([z[0] for z in items]); ys = [y - shift for y in ys]
    for (y, text, col), yy in zip(items, ys):
        ax.annotate(text, (n + 2, y), xytext=(n + 2 + .03 * n, yy), fontsize=28, weight="bold", color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    top = hi + .08 * R; low = lo - .08 * R
    ax.annotate("入る", (xe, entry), xytext=(xe, top if up else low), ha="center", va="center", fontsize=34, weight="bold", color="#1560d0",
                bbox=dict(fc="white", ec="#1560d0", lw=3), arrowprops=dict(arrowstyle="->", color="#1560d0", lw=2.5), zorder=20)
    ax.annotate("降りる：" + reason(u), (xx, u["exit"]), xytext=(min(max(xx + .12 * n, .2 * n), .84 * n), low if up else top), ha="center", va="center", fontsize=34, weight="bold",
                bbox=dict(fc="white", ec="black", lw=3), arrowprops=dict(arrowstyle="->", color="black", lw=2.5), zorder=20)
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    P0.heads(fig, f"首の線を割ったら降りる版　{nth}/8（全{total}回のうち{no}番目）　{'買い' if up else '売り'}　5分足　{tt[xe]:%Y年%m月%d日}【実験】")
    mf = mfe(W, u)
    res = f"取れた ＋{u['pips']:.0f}" if u["pips"] > 0 else f"負けた −{-u['pips']:.0f}"
    fig.text(.03, .155, f"負けたら −{risk:.0f} pips のつもり　→　結果：{res} pips（1万通貨で {u['pips'] * 100:+,.0f}円）", fontsize=40, weight="bold",
             color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.03, .125, f"降りた理由：{reason(u)}。途中で一番いい所は ＋{mf:.0f}。前の作りの損切り（赤い点線）なら −{u['stopd'] + .5:.0f}。", fontsize=30)
    fig.text(.03, .025, f"紫＝首の線。足の実体がこの線の{'下' if up else '上'}で終わったら次の足で降りる（ヒゲは数えない）。\n"
                       f"橙＝階段（新しい{'谷' if up else '山'}ができるたびに{'上げる' if up else '下げる'}線）。緑の点線＝一番いい所の半分（負ける幅ぶん伸びてから有効）。\n"
                       "右側のローソクは降りた後の動き（降りる判断には使っていない）。時刻は日本時間。", fontsize=26, linespacing=1.6)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt[xe]), sg, "pips", round(u["pips"], 1), "mfe", round(mf, 1), "nd", round(u["nd"], 1), "stopd", round(u["stopd"], 1), u["how"], "bars", jx - ie)


def main():
    m1 = m1_bars(); W, S = load("small")
    ev, hist = events(W.B["M15"], 2.0), hist_of(W.B["M15"])
    tr = [u for lo, hi in ends(W.t) for u in run(W, S["E2"], "E2", "RC+N+F3", ev, hist, lo, hi, m1)]
    tr.sort(key=lambda u: u["i"])
    n = len(tr); N = n // 8
    print("trades", n, "N", N)
    for q, idx in enumerate(range(0, 8 * N, N), 1):
        picture(W, idx + 1, q, n, tr[idx], OUT / f"run_cut2_{q}.png")


if __name__ == "__main__":
    main()
