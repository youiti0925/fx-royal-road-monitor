"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 22 回:r21 の流れと同じ回(with_trend ○)で、損切りの置き場所だけを 4 案並べる。入る場面・入る値・利確 a/b/c は r21 の表のまま。
止める条件は足さない。勝ち負け・pips の合計は計算しない。
  s1=r21 のまま / s2=入る足まで 60 分足 24 本 / s3=同 72 本 / s4=閉じた日足 2 本+今の日足(入る足まで)。
  どれも端の 2 pips 外。買いは Bid の安値、売りは Ask の高値。
  python -B r22_stops.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r21_follow_daily as r21                                              # noqa: E402
from signals import TABLES, JST, PIP, write, np, pd                        # noqa: E402

picture_gate, yn, DOCS = r21.picture_gate, r21.yn, r21.DOCS
NAMES = ("s1", "s2", "s3", "s4")


def load():
    return pd.read_csv(TABLES / "r21_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])


def table():
    p = r21.prepare()
    b, ask, d, j = (p[n] for n in ("b", "ask", "d", "j"))
    ah = ask.ah.values
    day_ah = pd.Series(ah).groupby(r21.day_key(b.t).values).max()
    src = load()
    src = src[src.with_trend == "○"]
    rows = []
    for it in src.itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(it.k)
        jj = int(j[k])                                                      # 最後に閉じた日足。今の日足は jj+1
        assert b.t.iat[k] == it.signal_utc and k >= 71
        part = np.flatnonzero(j[max(0, k - 30):k + 1] == jj) + max(0, k - 30)
        assert part[-1] == k and j[part[0] - 1] != jj
        if sg > 0:
            edge = dict(s2=b.l.values[k - 23:k + 1].min(), s3=b.l.values[k - 71:k + 1].min(),
                        s4=min(d.l.values[jj - 1:jj + 1].min(), b.l.values[part].min()))
        else:
            edge = dict(s2=ah[k - 23:k + 1].max(), s3=ah[k - 71:k + 1].max(),
                        s4=max(day_ah.loc[list(d.t.values[jj - 1:jj + 1])].values.max(), ah[part].max()))
        stops = dict(s1=it.stop, **{n: round(float(v) - sg * r21.BUF, 6) for n, v in edge.items()})
        rec = dict(row=it.row, side=it.side, entry_utc=it.entry_utc, entry=it.entry,
                   target_a=it.target_a, target_b=it.target_b, target_c=it.target_c)
        for n in NAMES:
            rec[n] = stops[n]
            for t in "abc":
                ok, risk, _, rr = picture_gate.check(sg, it.entry, stops[n], rec[f"target_{t}"])
                rec.update({f"pips_{n}": risk, f"rr_{t}_{n}": rr, f"ok2x_{t}_{n}": yn(ok)})
        rows.append(rec)
    out = pd.DataFrame(rows)
    write(out, "r22_stops.csv")

    pool = out[out.ok2x_c_s3 == "○"].sort_values(["entry_utc", "side"])
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    write(pd.DataFrame(dict(picture=[f"E{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r22_pics.csv")

    print("回数", len(out), out.side.value_counts().to_dict())
    for n in NAMES:
        print(n, "真ん中", round(float(out[f"pips_{n}"].median()), 1), "範囲", out[f"pips_{n}"].min(), out[f"pips_{n}"].max(),
              "2倍以上 a b c", [int((out[f"ok2x_{t}_{n}"] == "○").sum()) for t in "abc"])
    print("s1>s2", int((out.pips_s1 > out.pips_s2).sum()), "s2>s3", int((out.pips_s2 > out.pips_s3).sum()),
          "s2>s4", int((out.pips_s2 > out.pips_s4).sum()), "s3>s4", int((out.pips_s3 > out.pips_s4).sum()))
    print("母数", len(pool), "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

STOP_STYLE = dict(s1=("#ff7b7b", (0, (1, 1))), s2=("#ff0033", (0, (4, 2))), s3=("#a80000", (0, (7, 2, 1, 2))), s4=("#5c0a2e", (0, (2, 3))))
TARGET_COLOR = dict(a="#008000", b="#0077aa", c="#7b1fa2")


def panel(D, ax, lines, ohlc, at, it, sg, bands):
    n = len(ohlc[0])
    xs = np.arange(n)
    if bands:
        for names, style in ((("u2", "l2"), "-"), (("u3", "l3"), ":")):
            for name in names:
                ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    ax.plot(xs, lines["sma"], color=D.PINK, lw=1.6, zorder=2)
    D.candles(ax, xs, *ohlc, "#1a9850", "#d73027")
    ax.plot(at, it.entry, "^" if sg > 0 else "v", ms=12, color="gold", mec="black", zorder=8)
    items = [(getattr(it, s), f"{s} {getattr(it, s):.3f}", *STOP_STYLE[s]) for s in NAMES]
    items += [(getattr(it, f"target_{t}"), f"{t} {getattr(it, 'target_' + t):.3f}", c, ":") for t, c in TARGET_COLOR.items()]
    values = [z[0] for z in items]
    lo, hi = min(np.nanmin(ohlc[2]), *values), max(np.nanmax(ohlc[1]), *values)
    if bands:
        lo, hi = min(lo, np.nanmin(lines["l3"])), max(hi, np.nanmax(lines["u3"]))
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    right = n + max(1, n * .01)
    ax.set_xlim(-1, n + n * .22)
    left = max(0, at - n * .2)
    for val, _, color, style in items:
        ax.hlines(val, left, right, colors=color, lw=2.0, linestyles=style, zorder=6)
    merged = {}                                                             # 同じ値の損切りは札を 1 つにまとめる
    for s in NAMES:
        merged.setdefault(round(getattr(it, s), 3), []).append(s)
    labels = [(val, f"{'='.join(g)} {val:.3f}", *STOP_STYLE[g[-1]]) for val, g in merged.items()]
    labels = sorted(labels + items[len(NAMES):] + [(it.entry, f"entry {it.entry:.3f}", "black", "-")], key=lambda z: z[0])
    step = (hi - lo + 2 * pad) * .07
    ys = []
    for val, *_ in labels:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color, style), at_y in zip(labels, ys):
        ax.annotate(text, xy=(right, val), xytext=(n + n * .08, at_y), fontsize=10, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=1.0, ls=style), zorder=7)


def draw(lo_, hi_, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r22_after" if after else "r22")
    out.mkdir(parents=True, exist_ok=True)
    p = r21.prepare()
    b, x, d, y, j, v = (p[n] for n in ("b", "x", "d", "y", "j", "v"))
    t = pd.read_csv(TABLES / "r22_stops.csv", comment="#", parse_dates=["entry_utc"]).merge(load()[["row", "k"]], on="row")
    t = pd.read_csv(TABLES / "r22_pics.csv", comment="#").merge(t, on="row")
    for it in t.iloc[lo_:hi_].itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(it.k)
        jj = int(j[k])
        gain_c = round(sg * (it.target_c - it.entry) / PIP, 1)
        head = (f"{it.picture}  {it.side.upper()}   stop pips:  s1 {it.pips_s1:.1f}   s2 {it.pips_s2:.1f}   "
                f"s3 {it.pips_s3:.1f}   s4 {it.pips_s4:.1f}      c {gain_c:.1f}p")
        fig = plt.figure(figsize=(14, 10.5), dpi=100)
        fig.text(.05, .977, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 10 days" if after else "drawn only up to the entry bar")
        fig.text(.05, .954, note + "    (times JST)", fontsize=10, color="#8b0000", va="center")
        fig.text(.05, .933, "red lines = stops (2p outside):  s1 pullback end   s2 last 24 H1 bars   s3 last 72 H1 bars   "
                 "s4 last 2 closed days + today      targets: a green, b blue, c purple", fontsize=10, color="#444444", va="center")
        top = fig.add_axes([.05, .53, .93, .37])
        low = fig.add_axes([.05, .06, .93, .41])
        h0, s = jj - 58, k - 119
        cut = max(0, h0)
        end = it.entry_utc + 10 * r21.D1
        names = ("sma", "u2", "l2", "u3", "l3")
        if not after:
            part = np.flatnonzero(j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[d[n].values[cut:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][cut:jj + 1], v[n][k]] for n in names}
            z = k + 1
        else:
            last = int(np.searchsorted(d.t.values, np.datetime64(end + r21.SHIFT), side="right"))
            ohlc = [d[n].values[cut:last] for n in "ohlc"]
            lines = {n: y[n][cut:last] for n in names}
            z = int(np.searchsorted(b.t.values, np.datetime64(end)))
        at = jj + 1 - cut
        panel(D, top, lines, ohlc, at + .45, it, sg, True)
        nd = len(ohlc[0])
        ticks = list(range(0, nd, max(1, nd // 6)))
        top.set_xticks(ticks, [f"{d.t.iat[cut + q]:%y/%m/%d}" for q in ticks], fontsize=9)
        top.set_title("DAILY (60 bars%s)  solid=+-2 sigma  dotted=+-3  pink=mid" % (" + after" if after else ", last = forming"), fontsize=11)
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        panel(D, low, {"sma": x["sma"][s:z]}, ohlc, k - s + .6, it, sg, False)
        low.set_title("H1 (from 5 trading days before%s)  pink = H1 mid (21)  candles = Bid"
                      % (", up to 10 days after" if after else ""), fontsize=11)
        ticks = list(range(0, z - s, (z - s) // 8))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if after:
            top.axvline(at + .5, color="gray", lw=.8, ls="-.")
            low.axvline(k - s + .5, color="gray", lw=.8, ls="-.")
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo_, "〜", min(hi_, len(t)), "最大バイト", max(q.stat().st_size for q in out.glob("E*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
