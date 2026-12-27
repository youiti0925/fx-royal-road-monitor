"""python -B pics.py : 4 small E1 trades of row D1D2 and 4 of antiD1, every N-th (../PREREG.md). EXPERIMENT."""
from td import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round137"
JST = pd.Timedelta("9h")
WORD = {1: "上向き", -1: "下向き", 0: "どちらでもない"}
WCOL = {1: "#1560d0", -1: "#d06000", 0: "#555555"}


def explain(st):
    s, known, marks = st
    if not known: return "山と谷がまだ足りない"
    hi = "切り上げ" if marks[1][2] > marks[0][2] else "切り下げ"
    lo = "切り上げ" if marks[3][2] > marks[2][2] else "切り下げ"
    return f"山は{hi}（{marks[0][2]:.2f}→{marks[1][2]:.2f}）　谷は{lo}（{marks[2][2]:.2f}→{marks[3][2]:.2f}）"


def picture(C, row, no, total, nth, u, path):
    W, D, m, t = C.W, C.D, C.m, C.t; s = u["sig"]; sg = u["side"]; up = sg > 0
    T = m["end"][s["i"]]
    h1 = D.b["H1"]; end1 = int(np.searchsorted(h1["end"], T, side="right"))
    marks = {}
    for name in ("D1", "D2"):
        st = D.at(name, T); tf = D.b[TF[name]]; pts = []
        for typ, i, price, known in st[2]:
            a_ = int(np.searchsorted(h1["start"], tf["start"][i])); b_ = int(np.searchsorted(h1["start"], tf["end"][i]))
            v = h1["h" if typ == "H" else "l"][a_:b_]
            pts.append((typ, a_ + int(np.argmax(v) if typ == "H" else np.argmin(v)), price))
        marks[name] = (st, pts)
    first = min([p[1] for _, pts in marks.values() for p in pts] or [end1])
    a = max(min(first - 24, end1 - 120), 0); n = end1 - a

    fig = plt.figure(figsize=(24, 32), dpi=100)
    fig.text(.5, .995, P0.BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    group = "大きい向き（4時間・1時間）に合っている" if row == "D1D2" else "4時間の向きに逆らっている"
    tt = pd.Timestamp(t[u["i"]]) + JST
    fig.text(.5, .974, f"{group}　{no}/4（全{total}回のうち{nth}番目）　{'買い' if up else '売り'}　{tt:%Y年%m月%d日 %H:%M}　【実験】", ha="center", va="top", fontsize=34, weight="bold")
    # upper: what was visible at entry
    ax = fig.add_axes([.06, .60, .90, .30])
    o, h, l, c = (h1[k][a:end1] for k in "ohlc")
    P0.candles(ax, o, h, l, c, lw=1.6 if n < 250 else 1.0)
    styles = {"D1": ("#8b008b", "s", 26, "4時間の山谷"), "D2": ("#0a7a2c", "o", 18, "1時間の山谷")}
    for name, (st, pts) in marks.items():
        col, mk, ms, lab = styles[name]
        for typ in "HL":
            q = sorted([p for p in pts if p[0] == typ], key=lambda p: p[1])
            if len(q) == 2:
                ax.plot([q[0][1] - a, q[1][1] - a], [q[0][2], q[1][2]], color=col, lw=4 if name == "D1" else 2.5, ls="--", zorder=8)
            for p in q:
                ax.plot(p[1] - a, p[2], mk, ms=ms + (6 if name == "D1" else 0), mfc="none", mec=col, mew=4, zorder=9)
    ax.plot(n - 1, u["entry"], "^" if up else "v", ms=30, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.set_xlim(-2, n + 3)
    T1 = pd.DatetimeIndex(h1["start"][a:end1]) + JST
    ticks = np.linspace(0, n - 1, 7).astype(int)
    ax.set_xticks(ticks, [f"{T1[i].month}/{T1[i].day}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    ax.set_title("上の絵：入る時までに見えていた値動き（1時間足）。▲▼＝入った所", fontsize=30)
    for k, name in enumerate(("D1", "D2")):
        st = marks[name][0]; col, mk, _, lab = styles[name]
        y = .568 - .030 * k
        fig.text(.05, y, f"{'■' if mk == 's' else '●'} {lab}：{explain(st)}", fontsize=28, color=col, va="center")
        fig.text(.96, y, WORD[st[0]], fontsize=40, weight="bold", color=WCOL[st[0]], ha="right", va="center", bbox=dict(fc="white", ec=WCOL[st[0]], lw=3))
    # lower: the M5 trade
    bar = lambda mi: int(np.searchsorted(m["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a5 = max(min(s["i1"] - 15, ie - 40), 0); e5 = min(len(m["c"]), jx + max(30, int(.5 * (jx - ie))) + 1); n5 = e5 - a5
    o, h, l, c = (m[k][a5:e5] for k in "ohlc")
    ax = fig.add_axes([.06, .10, .72, .38])
    P0.candles(ax, o, h, l, c, lw=1.8 if n5 < 200 else 1.0)
    lo, hi = min(l.min(), u["stop"], s["lo"]), max(h.max(), u["stop"], s["hi"]); R = hi - lo
    ax.set_ylim(lo - .12 * R, hi + .12 * R); ax.set_xlim(-2, n5 + 2)
    xe, xx = ie - a5, jx - a5
    ax.axhspan(s["lo"], max(s["hi"], s["lo"] + .004 * R), color="#1560d0" if up else "#f07800", alpha=.25, lw=0, zorder=1)
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        x = st["known"] - a5 + .5; xs += [x, x]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    ax.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    ax.plot([xe, n5 + 2], [u["stop"]] * 2, color="#d00000", lw=3, ls="--", zorder=5)
    ax.plot([xe, n5 + 2], [u["entry"]] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    for x, p, lab in ((s["i1"], s["p1"], "1つ目"), (s["i2"], s["p2"], "2つ目")):
        ax.plot(x - a5, p, "o", ms=30, mfc="none", mec="black", mew=3, zorder=9)
        ax.annotate(lab + ("の底" if up else "の天井"), (x - a5, p), xytext=(0, -48 if up else 48), textcoords="offset points", ha="center", va="center", fontsize=26, zorder=15)
    ax.plot(xe, u["entry"], "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    risk = u["stopd"] + .5
    items = [(u["entry"], f"入った値段\n{u['entry']:.3f}", "#1560d0"), (u["stop"], f"損切り {u['stop']:.3f}\n負けたら −{risk:.0f} pips", "#d00000"),
             ((s["lo"] + s["hi"]) / 2, "待っていた帯\n（上位の線）", "#1560d0" if up else "#f07800")]
    if u["steps"]: items.append((lv[-1], f"階段の線\n{lv[-1]:.3f}", "#e06000"))
    items.sort(key=lambda z: z[0]); gap = .11 * R; ys = []
    for y, _, _ in items: ys.append(y if not ys else max(y, ys[-1] + gap))
    shift = np.mean(ys) - np.mean([z[0] for z in items]); ys = [y - shift for y in ys]
    for (y, text, col), yy in zip(items, ys):
        ax.annotate(text, (n5 + 2, y), xytext=(n5 + 2 + .03 * n5, yy), fontsize=28, weight="bold", color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    T5 = pd.DatetimeIndex(m["start"][a5:e5]) + JST
    ticks = np.linspace(0, n5 - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{T5[i].month}/{T5[i].day} {T5[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    ax.set_title(f"下の絵：5分足の取引。{'二つの底' if up else '二つの天井'}で{'買い' if up else '売り'}。×＝降りた所", fontsize=30)
    how = {"stairs": "階段の線を越えた", "stop": "損切りに当たった", "end": "期間の終わり", "neck": "首の線を割った"}[u["how"]]
    res = f"取れた ＋{u['pips']:.1f}" if u["pips"] > 0 else f"負けた −{-u['pips']:.1f}"
    fig.text(.05, .058, f"負けたら −{risk:.0f} pips のつもり　→　結果：{res} pips（1万通貨で {u['pips'] * 100:+,.0f}円）", fontsize=38, weight="bold",
             color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.05, .022, f"降りた理由：{how}。橙＝階段（新しい{'谷' if up else '山'}ができるたびに{'上げる' if up else '下げる'}線）。赤い点線＝最初の損切り。\n"
                        "向きの言葉は「山も谷も切り上げ＝上向き、両方切り下げ＝下向き、それ以外＝どちらでもない」（AIの仮の決め方）。時刻は日本時間。", fontsize=26, linespacing=1.7)
    fig.savefig(path); plt.close(fig)
    print(path.name, row, nth, str(tt), sg, "pips", round(u["pips"], 1), "D1", WORD[marks["D1"][0][0]], explain(marks["D1"][0]), "D2", WORD[marks["D2"][0][0]], explain(marks["D2"][0]), u["how"], flush=True)


def main():
    C = Ctx("small")
    for row, tag in (("D1D2", "with"), ("antiD1", "against")):
        tr = sorted([u for y in (0, 1) for u in C.trades("E1", row, y)], key=lambda u: u["i"])
        n = len(tr); N = n // 4
        print(row, "trades", n, "N", N)
        for q in range(4):
            picture(C, row, q + 1, n, 1 + q * N, tr[q * N], OUT / f"triple_dir_{tag}_{q + 1}.png")


if __name__ == "__main__":
    main()
