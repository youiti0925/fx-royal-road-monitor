"""python -B pics.py : 8 taken trades, small size, T1, plain exit (fixed every-N-th rule in ../PREREG.md). EXPERIMENT."""
from common import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt

OUT = ROOT / "docs/research/round132"
JST, BC = P0.JST, P0.BC
HOW = {"stop": "損切りで終了", "tp": "利確で終了", "end": "期間の終わりで終了"}
ENTJA = {"E1": "2つ目の{w}で{d}始めたら入る（資料にない・AIの仮定）", "E2a": "首の線を抜けたらすぐ入る（比べる用）", "E2": "首の線を抜けたのを確かめて入る", "E3": "首の線まで戻って跳ね返ったら入る"}


def group(o, h, l, c, f):
    if f <= 1: return o, h, l, c
    k = np.arange(0, len(c), f)
    return o[k], np.maximum.reduceat(h, k), np.minimum.reduceat(l, k), c[np.minimum(k + f, len(c)) - 1]


def panel(ax, bars, a, e, f, x_of, W, s, u, marks):
    o, h, l, c = group(*(bars[q][a:e] for q in "ohlc"), f)
    n = len(c)
    P0.candles(ax, o, h, l, c, lw=1.6)
    sg = s["side"]; stop, tg, entry = u.stop, u.target_price, u.entry_price
    xe = (x_of(u.entry_min) - a) / f; xx = (x_of(u.exit_min) - a) / f
    lo_, hi_ = min(l.min(), stop, tg, u.exit_price), max(h.max(), stop, tg, u.exit_price)
    R = hi_ - lo_
    ax.set_ylim(lo_ - .08 * R, hi_ + .08 * R); ax.set_xlim(-2, n + 2 + .2 * n)
    A = s["A"]
    ax.fill_between([-2, n + 2], s["lo"] - .25 * A, s["hi"] + .25 * A, color=BC[sg], alpha=.13, lw=0, zorder=1)
    for y in {s["lo"], s["hi"]}: ax.plot([-2, n + 2], [y, y], color=BC[sg], lw=4, zorder=1.5)
    if marks["band"]:
        blo, bhi = marks["band"]
        ax.fill_between([-2, n + 2], blo, bhi, color="#0a9a3c", alpha=.13, lw=0, zorder=1)
        for y in {blo, bhi}: ax.plot([-2, n + 2], [y, y], color="#0a9a3c", lw=2.5, zorder=1.5)
    x0 = max(xe, 0)
    for y, col, ls in ((stop, "#d00000", "--"), (tg, "#0a7a2c", "-."), (entry, "black", ":")):
        ax.plot([x0, n + 2], [y, y], color=col, lw=4, ls=ls, zorder=6)
    ax.plot(xe, entry, "^" if sg > 0 else "v", ms=30, color="black", mec="white", mew=2, zorder=12)
    ax.plot(min(xx, n - 1), u.exit_price, "X", ms=30, color="#0a9a3c" if u.pips > 0 else "#d00000", mec="white", mew=2, zorder=13)
    return n, xe, xx


def picture(W, pts, no, total, nth, u, s, shown, path):
    b, h1, t = W.B["M15"], W.B["H4"], W.t
    sg = s["side"]; up = sg > 0; w = "底" if up else "天井"; verb = "買い" if up else "売り"
    i, j = int(u.entry_min), int(u.exit_min)
    k = int(np.searchsorted(h1["end"], t[i], side="right"))
    band = next(((lo, hi) for _, lo, hi, r in W.S4[k] if r == -sg and np.isclose(lo if up else hi, u.target_price, atol=.0006)), None)
    t2 = places(W, s, u.entry_price, W.S4, pts, k)[1]
    of = lambda bars: (lambda mi: int(np.searchsorted(bars["start"], t[int(mi)], side="right") - 1))
    fig = plt.figure(figsize=(24, 30), dpi=100)
    head = f"{nth}/8　ドル円　{verb}　二つの{w}　" + ENTJA[s["kind"]].format(w=w, d="上げ" if up else "下げ")
    fig.text(.5, .994, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=32, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .970, head, ha="center", va="top", fontsize=34, weight="bold")
    fig.text(.5, .952, f"取った取引 {total} 回のうち {no} 番目（決まった間隔で選んだ）　【実験】", ha="center", va="top", fontsize=28)
    fig.text(.5, .933, f"損切りまで {u.stop_pips:.0f} ／ 利確まで {u.target_pips:.0f}（pips）　利確は損切りの {u.rr:.1f} 倍遠い", ha="center", va="top", fontsize=40, weight="bold")
    fig.text(.5, .912, f"結果: {HOW[u.how]}　{u.pips:+.0f} pips（{u.pips * 100:+,.0f}円）　"
             f"{pd.Timestamp(t[i]) + JST:%Y/%m/%d %H:%M} に入る → {pd.Timestamp(t[j]) + JST:%m/%d %H:%M} に出る（日本時間）", ha="center", va="top", fontsize=28)
    for row, (bars, unit, title) in enumerate(((h1, 60, "① 広く見る（1本＝{}時間）：利確の緑の帯がどこから来た線か"), (b, 5, "② 近くで見る（1本＝{}分）：二つの{w}の形と入った所"))):
        x_of = of(bars)
        xi, xj, x1 = x_of(i), x_of(j), x_of(np.searchsorted(t, b["start"][s["i1"]]))
        if row == 0:
            a = max(xi - 480, 0); e = min(max(xj + 20, xi + 60), len(bars["c"]))
        else:
            span = max(xi - x1, 20); a = max(x1 - max(span // 2, 30), 0); e = min(max(xj + 12, xi + span), len(bars["c"]))
        f = max(int(np.ceil((e - a) / (520 if row == 0 else 300))), 1)
        ax = fig.add_axes([.065, .515 if row == 0 else .06, .92, .355 if row == 0 else .40])
        n, xe, xx = panel(ax, bars, a, e, f, x_of, W, s, u, dict(band=band))
        val = f * unit // 60 if row == 0 else f * unit
        ax.set_title(title.format(val, w=w), fontsize=30, loc="left")
        lab = [(u.target_price, f"利確 {u.target_price:.3f}\n先の横線\n利確まで {u.target_pips:.0f}", "#0a7a2c"),
               (u.entry_price, f"入った所 {u.entry_price:.3f}", "black"),
               (u.stop, f"損切り {u.stop:.3f}\n損切りまで {u.stop_pips:.0f}", "#d00000")]
        ylo, yhi = ax.get_ylim(); gap = .11 * (yhi - ylo)
        lab.sort(); pos = []
        for y, *_ in lab: pos.append(max(y, pos[-1] + gap) if pos else max(y, ylo + gap / 2))
        over = pos[-1] - (yhi - gap / 2)
        if over > 0: pos = [p - over for p in pos]
        for (y, text, col), py in zip(lab, pos):
            ax.annotate(text, xy=(n + 2, y), xytext=(n + 2 + .015 * n, py), fontsize=28, weight="bold", color=col, va="center", ha="left",
                        arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
        if row == 1:
            if t2 is not None and abs(t2 - u.target_price) > .001 and ylo < t2 < yhi:
                ax.plot([max(xe, 0), n + 2], [t2, t2], color="#777", lw=2.5, ls=(0, (2, 4)), zorder=5)
                ax.text(n * .99, t2, f"参考：手前の{'山' if up else '谷'} {t2:.3f}", fontsize=24, color="#555", va="bottom", ha="right")
            for bi, price, text, dx in ((s["i1"], s["p1"], f"1つ目の{w}", -80), (s["i2"], s["p2"], f"2つ目の{w}", 80)):
                x = (bi - a) / f
                ax.plot(x, price, "o", ms=34, mfc="none", mec="#7b1fa2", mew=5, zorder=9)
                ax.annotate(text, xy=(x, price), xytext=(dx, -65 if up else 65), textcoords="offset points", fontsize=28, weight="bold", color="#7b1fa2",
                            ha="center", va="center", arrowprops=dict(arrowstyle="-", color="#7b1fa2", lw=2), zorder=15)
            ax.plot([(s["i1"] - a) / f, max(xe, 0)], [s["neck"]] * 2, color="#7b1fa2", lw=3, zorder=6)
            ax.text((s["i1"] - a) / f, s["neck"], "首の線", fontsize=26, color="#7b1fa2", va="bottom" if up else "top")
        tt = pd.DatetimeIndex(bars["start"][a:e][::f]) + JST
        ticks = np.linspace(0, n - 1, 6).astype(int)
        ax.set_xticks(ticks, [f"{tt[q].month}/{tt[q].day} {tt[q]:%H:%M}" for q in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    fig.text(.02, .012, f"{'青' if up else '橙'}の帯＝入る根拠の横線　緑の帯＝利確にした先の横線　赤い点線＝損切り（二つの{w}の少し外）　黒い{'▲' if up else '▼'}＝入った所　×＝出た所", fontsize=26)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, u.entry_time_jst, verb, "stop", u.stop_pips, "target", u.target_pips, "rr", u.rr, u.how, u.pips, "band", band, "T2", t2, flush=True)


def main():
    W, S = load("small"); pts = swing_points(W.B["H4"])
    d = pd.read_csv(RR / "tables/trades_small.csv")
    d = d[(d.target == "T1") & (d.group == "taken") & (d.exit == "plain")]
    entry = max(ENTRIES, key=lambda e: (d.entry == e).sum())
    d = d[d.entry == entry].sort_values("entry_min").reset_index(drop=True)
    n = len(d); N = max(n // 8, 1)
    print("entry", entry, "taken", n, "N", N)
    for q, idx in enumerate(range(0, min(8 * N, n), N), 1):
        u = d.iloc[idx]
        m = [s for s in S[entry] if s["side"] == u.side and s["i1"] == u.first_low_bar and s["t"] == u.signal_bar]
        assert len(m) == 1
        picture(W, pts, idx + 1, n, q, u, dict(m[0], kind=entry), None, OUT / f"taken_{q}.png")


if __name__ == "__main__":
    main()
