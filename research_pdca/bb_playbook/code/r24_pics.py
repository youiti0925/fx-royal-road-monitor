"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 24 回の絵。月ごとの最初の「利確 b が損切り t2 の 2 倍以上」の回を 24 枚まで。結果は計算しない。
  python -B r24_pics.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r21_follow_daily as r21                                              # noqa: E402
from signals import TABLES, JST, PIP, write, np, pd                        # noqa: E402

DOCS = r21.DOCS
H = r21.H
STOPS = (("t1", "#ff0033", (0, (1, 1))), ("t2", "#d00000", (0, (5, 2))), ("t3", "#7a0000", (0, (7, 2, 1, 2))))
TARGETS = (("a", "#008000"), ("b", "#0077aa"), ("c", "#7b1fa2"))


def load():
    return pd.read_csv(TABLES / "r24_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])


def table():
    e = load()
    pool = e[e.ok2x_b_t2 == "○"].sort_values(["entry_utc", "side"])
    got = pool.groupby(pool.entry_utc.dt.strftime("%Y-%m"), sort=True).head(1)
    if len(got) > 24:
        got = got.iloc[[int(len(got) / 48 + i * len(got) / 24) for i in range(24)]]
    write(pd.DataFrame(dict(picture=[f"G{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r24_pics.csv")
    print("母数", len(pool), "絵", len(got), got.side.value_counts().to_dict())


def panel(D, ax, lines, ohlc, at, q, sg, bands):
    n = len(ohlc[0])
    xs = np.arange(n)
    if bands:
        for names, style in ((("u2", "l2"), "-"), (("u3", "l3"), ":")):
            for name in names:
                ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    ax.plot(xs, lines["sma"], color=D.PINK, lw=1.6, zorder=2)
    D.candles(ax, xs, *ohlc, "#1a9850", "#d73027")
    ax.plot(at, q.entry, "^" if sg > 0 else "v", ms=12, color="gold", mec="black", zorder=8)
    items = [(getattr(q, s), f"{s} {getattr(q, s):.3f} ({getattr(q, 'pips_' + s):.1f}p)", c, ls) for s, c, ls in STOPS]
    items += [(getattr(q, "target_" + t), f"{t} {getattr(q, 'target_' + t):.3f} ({getattr(q, 'pips_' + t):.1f}p)", c, ":") for t, c in TARGETS]
    items.append((q.entry, f"entry {q.entry:.3f}", "black", "-"))
    values = [z[0] for z in items]
    lo, hi = min(np.nanmin(ohlc[2]), *values), max(np.nanmax(ohlc[1]), *values)
    if bands:
        lo, hi = min(lo, np.nanmin(lines["l3"])), max(hi, np.nanmax(lines["u3"]))
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    right = n + max(1, n * .01)
    ax.set_xlim(-1, n + n * .22)
    for val, _, color, style in items:
        ax.hlines(val, max(0, at - n * .25), right, colors=color, lw=1.8, linestyles=style, zorder=6)
    items.sort(key=lambda z: z[0])
    step = (hi - lo + 2 * pad) * .07
    ys = []
    for val, *_ in items:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color, style), at_y in zip(items, ys):
        ax.annotate(text, xy=(right, val), xytext=(n + n * .05, at_y), fontsize=10, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=1.0, ls=style), zorder=7)


def draw(lo_, hi_, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r24_after" if after else "r24")
    out.mkdir(parents=True, exist_ok=True)
    p = r21.prepare()
    b, x, d, y, j, v = (p[n] for n in ("b", "x", "d", "y", "j", "v"))
    t = pd.read_csv(TABLES / "r24_pics.csv", comment="#").merge(load(), on="row")
    for q in t.iloc[lo_:hi_].itertuples():
        sg, k = 1 if q.side == "buy" else -1, int(q.k)
        jj = int(j[k])
        assert b.t.iat[k] == q.signal_utc
        head = (f"{q.picture}  {q.side.upper()}   entry {q.entry_jst[:16]} JST    stop t1 {q.pips_t1:.1f}p  t2 {q.pips_t2:.1f}p  "
                f"t3 {q.pips_t3:.1f}p     target b {q.pips_b:.1f}p (x{q.rr_b_t2:.1f} of t2)")
        fig = plt.figure(figsize=(14, 10.5), dpi=100)
        gate_ok = r21.picture_gate.check(sg, q.entry, q.t2, q.target_b)[0]   # 2 倍に足りない回は絵の上に赤で出す(AI 本人が足した)
        if not gate_ok:
            fig.text(.5, .985, "見送り(利確が損切りの 2 倍に足りない)", color="red", fontsize=16, ha="center", va="top")
        fig.text(.05, .977, head, fontsize=13, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 10 days, gray line = entry" if after else "drawn only up to the entry bar")
        fig.text(.05, .954, note + "    (times JST)", fontsize=10, color="#8b0000", va="center")
        fig.text(.05, .933, "red stops (2p outside): t1 = HL   t2 = PL   t3 = last 2 closed days + today      targets: a green, b blue, c purple",
                 fontsize=10, color="#444444", va="center")
        top = fig.add_axes([.05, .53, .93, .37])
        low = fig.add_axes([.05, .06, .93, .41])
        s, cut = k - 119, max(0, jj - 58)
        assert s <= int(q.pl_i)
        names = ("sma", "u2", "l2", "u3", "l3")
        if not after:
            part = np.flatnonzero(j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[d[n].values[cut:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][cut:jj + 1], v[n][k]] for n in names}
            z = k + 1
        else:
            end = q.entry_utc + 10 * r21.D1
            last = int(np.searchsorted(d.t.values, np.datetime64(end + r21.SHIFT), side="right"))
            ohlc = [d[n].values[cut:last] for n in "ohlc"]
            lines = {n: y[n][cut:last] for n in names}
            z = int(np.searchsorted(b.t.values, np.datetime64(end)))
        at = jj + 1 - cut
        panel(D, top, lines, ohlc, at + .45, q, sg, True)
        nd = len(ohlc[0])
        ticks = list(range(0, nd, max(1, nd // 6)))
        top.set_xticks(ticks, [f"{d.t.iat[cut + n]:%y/%m/%d}" for n in ticks], fontsize=9)
        top.set_title("DAILY (60 bars%s)  solid=+-2 sigma  dotted=+-3  pink=mid" % (" + after" if after else ", last = forming"), fontsize=11)
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        panel(D, low, {"sma": x["sma"][s:z]}, ohlc, k - s + .6, q, sg, False)
        edge = b.l.values if sg > 0 else b.h.values
        peak = b.h.values if sg > 0 else b.l.values
        span = np.ptp(low.get_ylim())
        for name, i, arr, side_ in (("PL", int(q.pl_i), edge, -sg), ("HL", int(q.hl_i), edge, -sg), ("SH", int(q.sh_i), peak, sg)):
            low.plot(i - s, arr[i], "o", ms=11, mfc="none", mec="black", mew=1.8, zorder=9)
            low.text(i - s, arr[i] + side_ * span * .045, name, fontsize=12, fontweight="bold", ha="center", va="center", zorder=9,
                     bbox=dict(fc="white", ec="black", lw=.6, pad=1.2))
        low.hlines(peak[int(q.sh_i)], int(q.sh_i) - s, k - s + .6, colors="black", lw=1.0, zorder=5)
        low.set_title("H1 (from 5 trading days before%s)  pink = H1 mid (21)  candles = Bid  black line = SH (entry = first close beyond it)"
                      % (", up to 10 days after" if after else ""), fontsize=11)
        ticks = list(range(0, z - s, (z - s) // 8))
        low.set_xticks(ticks, [f"{b.t.iat[s + n] + JST:%m/%d %H:%M}" for n in ticks], fontsize=9)
        if after:
            top.axvline(at + .5, color="gray", lw=1, ls="-.")
            low.axvline(k - s + .5, color="gray", lw=1, ls="-.")
        path = out / f"{q.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.picture, path.stat().st_size)
    print("描いた", lo_, "〜", min(hi_, len(t)), "最大バイト", max(f.stat().st_size for f in out.glob("G*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
