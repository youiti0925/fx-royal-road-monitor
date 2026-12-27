"""python -B pics.py : 8 small-size E2 RC trades, every N-th (../PREREG.md). EXPERIMENT."""
from rc import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round133"
JST = P0.JST
HOW = {"stop": "最初の損切りに当たった", "cut": "階段の下（上）で実体が終わったので降りた", "end": "期間の終わり"}


def picture(W, ev, no, nth, total, u, path):
    b, t = W.B["M15"], W.t; s = u["sig"]; sg = u["side"]; up = sg > 0
    bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    dur = max(jx - ie, 1)
    a = max(min(s["i1"] - 20, ie - 40), 0)
    e = min(len(b["c"]), jx + max(40, int(.6 * dur)) + 1); n = e - a
    o, h, l, c = (b[k][a:e] for k in "ohlc")
    fig = plt.figure(figsize=(24, 24), dpi=100)
    ax = fig.add_axes([.07, .2, .76, .7])
    P0.candles(ax, o, h, l, c, lw=1.8 if n < 200 else 1.0)
    ys = [l.min(), h.max(), u["stop"]]
    lo, hi = min(ys), max(ys); R = hi - lo
    ax.set_ylim(lo - .12 * R, hi + .12 * R); ax.set_xlim(-2, n + 2)
    xe, xx = ie - a, jx - a
    # staircase: level in force from entry, stepping after the bar at whose close the low became known
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        x = st["known"] - a + .5
        xs += [x, x]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    ax.plot(xs, lv, color="#e06000", lw=6, zorder=7, label="降りる線")
    ax.plot([xe, n + 2], [u["stop"]] * 2, color="#d00000", lw=3, ls="--", zorder=6)
    ax.plot([xe, n + 2], [u["entry"]] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    for k, st in enumerate(u["steps"], 1):
        x = st["bar"] - a
        if x >= -1:
            ax.plot(x, st["price"], "o", ms=20, mfc="none", mec="#e06000", mew=4, zorder=9)
            ax.annotate(f"{k}", (x, st["price"]), xytext=(0, -30 if up else 30), textcoords="offset points", ha="center", va="center", fontsize=26, weight="bold", color="#e06000")
    ax.plot(xe, u["entry"], "^" if up else "v", ms=34, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    side = lambda y, text, col, dy: ax.annotate(text, (n + 2, y), xytext=(n + 2 + .02 * n, y + dy * R), fontsize=28, weight="bold", color=col, va="center",
                                                annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    near = abs(lv[-1] - u["stop"]) < .08 * R
    side(u["stop"], f"最初の損切り\n{u['stop']:.3f}", "#d00000", (-.05 if up else .05) if near else 0)
    side(u["entry"], f"入った値段\n{u['entry']:.3f}", "#1560d0", 0 if abs(u["entry"] - lv[-1]) > .08 * R else (.07 if u["entry"] > lv[-1] else -.07))
    if u["steps"]: side(lv[-1], f"最後の降りる線\n{lv[-1]:.3f}", "#e06000", (.03 if up else -.03) if near else 0)
    yf = .93 if up else .07
    for x, y, text, col, fy in ((xe, u["entry"], "入る", "#1560d0", yf), (xx, u["exit"], "降りる", "#000000", yf - (.09 if up else -.09))):
        ax.annotate(text, (x, y), xytext=(x, lo - .12 * R + fy * 1.24 * R), ha="center", va="center", fontsize=34, weight="bold", color=col,
                    bbox=dict(fc="white", ec=col, lw=3), arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    P0.heads(fig, f"伸びる間は持つ・逆に行ったら降りる　{nth}/8（全{total}回のうち{no}番目）　{'買い' if up else '売り'}　5分足　{tt[xe]:%Y年%m月%d日}【実験】")
    mf = mfe(W, u)
    res = f"取れた ＋{u['pips']:.0f}" if u["pips"] > 0 else f"負けた −{-u['pips']:.0f}"
    fig.text(.03, .145, f"負けたら −{u['stopd'] + .5:.0f} ／ この回の結果：{res}　（pips。1万通貨なら {u['pips'] * 100:+,.0f}円）", fontsize=40, weight="bold",
             color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.03, .115, f"途中で一番いい所は ＋{mf:.0f}。降り方：{HOW[u['how']]}。降りる線が上がった(下がった)回数 {len(u['steps'])}回。", fontsize=30)
    low = "谷" if up else "山"
    fig.text(.03, .03, f"橙の太い階段＝降りる線。橙の丸と番号＝新しい{low}（分かった足の次から線を{'上げる' if up else '下げる'}。線は{low}の少し{'下' if up else '上'}）。\n"
                       f"ローソクの実体がこの線の{'下' if up else '上'}で終わったら、次の足で降りる。ヒゲだけなら降りない。赤い点線＝最初の損切り（触れたら降りる）。\n"
                       "右側のローソクは降りた後の動き（降りる判断には使っていない）。時刻は日本時間。", fontsize=26, linespacing=1.5)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt[xe]), sg, "pips", round(u["pips"], 1), "mfe", round(mf, 1), "stopd", round(u["stopd"], 1), u["how"], "steps", len(u["steps"]), "bars", jx - ie)


def main():
    W, S = load("small")
    ev = {"RC": events(W.B["M15"], 2.0)}
    tr = [u for lo, hi in ends(W.t) for u in run(W, S["E2"], "RC", lo, hi, ev)]
    tr.sort(key=lambda u: u["i"])
    n = len(tr); N = n // 8
    print("trades", n, "N", N)
    for q, idx in enumerate(range(0, 8 * N, N), 1):
        picture(W, ev, idx + 1, q, n, tr[idx], OUT / f"run_cut_{q}.png")


if __name__ == "__main__":
    main()
