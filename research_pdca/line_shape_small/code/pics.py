"""python -B pics.py : 12 M5 close-ups (fixed rule) + 6 H1 strips. EXPERIMENT. Rules: ../PREREG.md"""
from small import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                    # noqa: E402  (line_turn drawing helpers; runs nothing)
import matplotlib.pyplot as plt

OUT = ROOT / "docs/research/round125"
JST, BC, HOW = P0.JST, P0.BC, P0.HOW
HOWJ = dict(HOW, k14="1時間足の谷(山)割れ")


def get(W, entry):
    x = [u for lo, hi in ends(W.t) for u in trades(W, entry, "mm", "all", lo, hi)]
    return sorted(x, key=lambda u: u["i"])


def closeup(W, u, no, nth, total, q7_by, path):
    b, h1, t = W.B["M15"], W.B["H4"], W.t
    s = u["sig"]; sg = u["side"]; up = sg > 0
    bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
    i1, i2, iN, br, ie, jx = s["i1"], s["i2"], s["iN"], s["br"], bar(u["i"]), bar(u["j"])
    w = max(br - i1, 12)
    a = max(i1 - max(w, 40), 0)
    e = min(len(b["c"]), max(ie + max(w, 40), jx + 10)); e = min(e, a + 260); e = max(e, ie + 25); n = e - a
    o, h, l, c = (b[k][a:e] for k in "ohlc")
    mm, line = W.candidates(s, u["entry"], W.S4, int(np.searchsorted(h1["end"], t[u["i"]], side="right")))
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.07, right=.98, top=.89, bottom=.15)
    P0.candles(ax, o, h, l, c, lw=1.6)
    pts = [l.min(), h.max(), u["stop"], s["meas"]]
    lo_, hi_ = min(pts), max(pts)
    near = line is not None and lo_ - .6 * (hi_ - lo_) <= line <= hi_ + .6 * (hi_ - lo_)
    if near: lo_, hi_ = min(lo_, line), max(hi_, line)
    R = hi_ - lo_; ylo, yhi = lo_ - .2 * R, hi_ + .2 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)
    A, blo, bhi = s["A"], s["lo"], s["hi"]
    ax.fill_between([-2, n + 2], blo - .25 * A, bhi + .25 * A, color=BC[sg], alpha=.1, lw=0, zorder=1)
    for y in {blo, bhi}: ax.axhline(y, color=BC[sg], lw=5, zorder=1.5)
    fy = lambda v: v if up else 1 - v

    def note(x, y, text, col, fx, fyy):
        ax.annotate(text, xy=(x, y), xycoords="data", xytext=(fx, fy(fyy)), textcoords="axes fraction", fontsize=31, weight="bold",
                    color=col, ha="center", va="center", bbox=dict(fc="white", ec=col, alpha=.93), arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    word = "底" if up else "天井"
    for x, y in ((i1 - a, s["p1"]), (i2 - a, s["p2"])):
        ax.plot(x, y, "o", ms=30, mfc="none", mec="#7b1fa2", mew=5, zorder=9)
    note(i1 - a, s["p1"], f"①1つ目の{word}", "#7b1fa2", .13, .05)
    note(i2 - a, s["p2"], f"②2つ目の{word}", "#7b1fa2", .37, .05)
    neck = s["neck"]
    ax.plot([i1 - a, min(ie - a + 8, n)], [neck, neck], color="black", lw=4, zorder=8)
    ax.plot(iN - a, neck, "s", ms=18, color="black", zorder=8)
    note(iN - a, neck, "③首の線", "black", .1, .76)
    ax.plot(br - a, b["c"][br], "*", ms=34, color="#ffd400", mec="black", mew=2, zorder=10)
    note(br - a, b["c"][br], "④首の線を抜けた", "#8a6d00", .22, .9)
    ax.plot(ie - a, u["entry"], "^" if up else "v", ms=32, color=BC[sg], mec="black", mew=2, zorder=12)
    note(ie - a, u["entry"], f"⑤次の足の次で{'買う' if up else '売る'} {u['entry']:.3f}", BC[sg], .52, .95)
    end = min(max(jx, ie + 10) - a, n)
    ax.plot([i2 - a, end], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=7)
    note((ie - a + end) / 2, u["stop"], f"損切り {u['stop']:.3f}（{u['stopd']:.0f}pips）", "#d00000", .66, .05)
    ax.plot([ie - a, n], [s["meas"]] * 2, color="#00796b", lw=4, ls="-.", zorder=7)
    note(n * .94, s["meas"], f"目標A 型の高さぶん {s['meas']:.3f}" + ("\n（入る前に通り過ぎた）" if mm is None else ""), "#00796b", .66, .76)
    if near:
        ax.plot([ie - a, n], [line] * 2, color="#0a9a3c", lw=5, ls=":", zorder=7)
        note(n * .82, line, f"目標B 先の線 {line:.3f}", "#067a2c", .79, .92)
    else:
        txt = "目標B 先の線は無い" if line is None else f"目標B 先の線 {line:.3f}\n（画面の{'上' if up else '下'}の外・{abs(line - u['entry']) / PIP:.0f}pips先）"
        ax.text(.8, fy(.92), txt, transform=ax.transAxes, fontsize=31, weight="bold", color="#067a2c", ha="center", va="center", bbox=dict(fc="white", ec="#067a2c"))
    col = P0.WIN if u["pips"] > 0 else P0.LOSS
    if a <= jx < e:
        ax.plot(jx - a, u["exit"], "X", ms=30, color=col, mec="black", mew=2, zorder=13)
        note(jx - a, u["exit"], f"出口（{HOWJ[u['how']]}）{u['exit']:.3f}", col, .82, .35)
    else:
        ax.text(.82, fy(.35), f"出口は画面の外\n（{pd.Timestamp(t[u['j']]) + JST:%m/%d %H:%M} {HOWJ[u['how']]} {u['exit']:.3f}）", transform=ax.transAxes,
                fontsize=31, weight="bold", color=col, ha="center", bbox=dict(fc="white", ec=col), zorder=20)
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    q = q7_by.get((u["i"], sg))
    res = f"目標A版 {u['pips']:+.0f}pips（{HOWJ[u['how']]}）　" + (f"目標B版 {q['pips']:+.0f}pips（{HOWJ[q['how']]}）" if q else "目標B版は入らない")
    P0.heads(fig, f"小さい版 {nth}/12（{total}回中の{no}回目）　{'買い' if up else '売り'}　5分足　{tt[i1 - a]:%Y/%m/%d}【実験】", res)
    fig.text(.012, .012, f"{'青' if up else '橙'}の太い線=1時間足・4時間足で決めた横線（{blo:.3f}〜{bhi:.3f}）　薄い色の幅=「線の近く」の範囲（±{.25 * A / PIP:.0f}pips）\n"
             f"紫の丸=2つの{word}　黒=首の線　★=抜けた足　赤い破線=損切り　青緑の一点線=目標A　緑の点線=目標B　時刻は日本時間", fontsize=26, va="bottom")
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt[i1 - a]), sg, round(u["pips"]), "stop", round(u["stopd"], 1), "height", round(abs(s["meas"] - neck) / PIP, 1),
          "bars bottom-neck-bottom", iN - i1, i2 - iN, "band", round((bhi - blo) / PIP, 1))


def strip(W, T, t0, t1, title, path):
    h1, t = W.B["H4"], W.t
    j0, j1 = np.searchsorted(h1["start"], np.datetime64(t0 - JST, "ns")), np.searchsorted(h1["start"], np.datetime64(t1 - JST, "ns"))
    n = j1 - j0
    o, h, l, c = (h1[k][j0:j1] for k in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.07, right=.98, top=.905, bottom=.12)
    P0.candles(ax, o, h, l, c, lw=1.4)
    lo, hi = l.min(), h.max(); R = hi - lo
    ylo, yhi = lo - .22 * R, hi + .22 * R
    for x in range(n):
        for _, blo, bhi, g in W.S4[j0 + x]:
            if bhi < ylo or blo > yhi: continue
            if bhi > blo: ax.fill_between([x - .5, x + .5], blo, bhi, color=BC[g], alpha=.2, lw=0, zorder=1)
            ax.plot([x - .5, x + .5], [blo, blo], color=BC[g], lw=2, alpha=.6, zorder=1.5)
            ax.plot([x - .5, x + .5], [bhi, bhi], color=BC[g], lw=2, alpha=.6, zorder=1.5)
    ax.set_xlim(-2, n + 2); ax.set_ylim(ylo, yhi)
    k, count = 0, {}
    for name, mark, U in T:
        for u in U:
            x = int(np.searchsorted(h1["start"], t[u["i"]], side="right") - 1) - j0
            if not 0 <= x < n: continue
            count[name] = count.get(name, 0) + 1
            col = P0.WIN if u["pips"] > 0 else P0.LOSS
            up = u["side"] > 0
            ax.plot(x, u["entry"], mark if mark != "^" else ("^" if up else "v"), ms=28, color=col, mec="black", mew=2, zorder=10)
            y = (lo - .04 * R - .045 * R * (k % 4)) if up else (hi + .04 * R + .045 * R * (k % 4))
            ax.annotate(f"{name}{'買' if up else '売'} {u['pips']:+.0f}", xy=(x, u["entry"]), xytext=(min(max(x, n * .07), n * .93), y), ha="center", va="center",
                        fontsize=26, weight="bold", color=col, bbox=dict(fc="white", ec=col, alpha=.95), arrowprops=dict(arrowstyle="-", color=col, lw=1.5), zorder=12)
            k += 1
    tt = pd.DatetimeIndex(h1["start"][j0:j1]) + JST
    days = [i for i in range(n) if i == 0 or tt[i].day != tt[i - 1].day]
    ax.set_xticks(days, [f"{tt[i].month}/{tt[i].day}" for i in days]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    P0.heads(fig, f"{title}　1時間足と横線の帯【実験】", "　".join([f"抜けで入る {count.get('抜', 0)}回", f"戻りで入る {count.get('戻', 0)}回"]))
    fig.text(.012, .012, "青の帯=下で支える線　橙の帯=上で押さえる線（その時点で分かっていた物）\n△▽=首の線を抜けて入る版　◇=戻りを待って入る版　緑=勝ち　赤=負け（数字はpips、目標A版）　日付は日本時間", fontsize=26, va="bottom")
    fig.savefig(path); plt.close(fig)
    print(path.name, count)


def main():
    W = load()
    br, rt = get(W, "breakout"), get(W, "retest")
    q7 = {(u["i"], u["side"]): u for lo, hi in ends(W.t) for u in trades(W, "breakout", "q7", "all", lo, hi)}
    n = len(br); N = n // 12 if n >= 12 else 1
    for k, idx in enumerate(range(0, min(n, 12 * N), N), 1):
        closeup(W, br[idx], idx + 1, k, n, q7, OUT / f"close_{k:02d}.png")
    for y in (2022, 2023):
        cuts = [pd.Timestamp(y, 6, 1), pd.Timestamp(y, 6, 11), pd.Timestamp(y, 6, 21), pd.Timestamp(y, 7, 1)]
        for k in range(3):
            last = cuts[k + 1] - pd.Timedelta("1D")
            strip(W, [("抜", "^", br), ("戻", "D", rt)], cuts[k], cuts[k + 1], f"{y}年6月{cuts[k].day}日〜{last.day}日",
                  OUT / f"strip_{y}_06_{k + 1}.png")


if __name__ == "__main__":
    main()
