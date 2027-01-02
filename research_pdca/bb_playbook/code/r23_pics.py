"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 23 回:r22 の「利確 b・s4」の回(重ならない数え方、39 回)の道のりの表と絵。勝ち負け・pips の合計は計算しない。結果の列は書かない。
  含み(float/mfe/mae/+20)= 降りる側の値段(買い Bid、売り Ask)、費用 0.5 を引いた pips。同じ 1 分足なら損切りが先。最長 10 日。
  mid を逆に抜けた = 閉じた足の終値(チャートの Bid)が、前の足は逆側でなく、この足で逆側になった最初の時。入る時すでに逆側かは別の列。
  python -B r23_pics.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r21_follow_daily as r21                                              # noqa: E402
from signals import TABLES, JST, PIP, write, np, pd                        # noqa: E402

DOCS = r21.DOCS
HOURS = (1, 2, 4, 8, 12, 24, 48, 72)
COST = .5
H = pd.Timedelta(hours=1)


def select():
    """check_r22_by_designer.py の「利確 b・s4」と同じ選び方。"""
    e = pd.read_csv(TABLES / "r22_check_by_designer.csv")
    e["t"] = pd.to_datetime(e.entry_utc)
    z = e[e.ok2x_b_s4 == "○"].sort_values("t")
    free, keep = pd.Timestamp("2000-01-01"), []
    for q in z.itertuples():
        if q.t >= free:
            keep.append(q.Index)
            free = q.t + pd.Timedelta(hours=q.hrs_b_s4)
    z = z.loc[keep].copy()
    if len(z) != 39:
        sys.exit(f"39 回でない: {len(z)}")
    k = pd.read_csv(TABLES / "r21_entries.csv", comment="#")[["row", "k"]]
    z = z.merge(k, on="row", how="left")
    z.insert(0, "picture", [f"F{i + 1:02d}" for i in range(len(z))])
    return z


def walk(m1, T, q):
    """入った足の番号 i、10 日の端 end、降りた足 x、値段、時間。"""
    sg = 1 if q.side == "buy" else -1
    i = int(np.searchsorted(T, np.datetime64(q.t)))
    end = int(np.searchsorted(T, np.datetime64(q.t + pd.Timedelta(days=10))))
    hi, lo, cl = ((m1.bh, m1.bl, m1.bc) if sg > 0 else (m1.ah, m1.al, m1.ac))
    hi, lo, cl = hi.values[i:end], lo.values[i:end], cl.values[i:end]
    best, worst = (hi, lo) if sg > 0 else (lo, hi)
    st = (sg * (worst - q.s4) <= 0)
    tg = (sg * (best - q.target_b) >= 0)
    hit = np.flatnonzero(st | tg)
    if len(hit):
        x = int(hit[0])
        why, price, hrs = ("stop", q.s4, x / 60) if st[x] else ("target", q.target_b, x / 60)
    else:
        x, why, price, hrs = len(cl) - 1, "time", cl[-1], len(cl) / 60
    assert abs(hrs - q.hrs_b_s4) < 1e-6 and abs(sg * (price - q.entry) / PIP - COST - q.res_b_s4) < 1e-6, q.picture
    pips = lambda v: sg * (v - q.entry) / PIP - COST
    return dict(sg=sg, i=i, x=x, why=why, price=float(price), hrs=hrs, best=pips(best), worst=pips(worst), close=pips(cl),
                short=why == "time" and T[-1] < np.datetime64(q.t + pd.Timedelta(days=10) - H * 72))


def table():
    z = select()
    p = r21.prepare()
    m1, b, ask, x, d, y = (p[n] for n in ("m1", "b", "ask", "x", "d", "y"))
    assert m1.t.max() < pd.Timestamp("2024-02-01")
    T = m1.t.values
    h1_end = b.t + H
    d_end = d.t + r21.D1 - r21.SHIFT
    rows = []
    for q in z.itertuples():
        w = walk(m1, T, q)
        sg, i, ex = w["sg"], w["i"], w["x"]
        rec = dict(picture=q.picture, row=q.row, side=q.side, entry_utc=q.entry_utc, entry=q.entry, s4=q.s4, target_b=q.target_b,
                   pips_s4=q.pips_s4, gain_b_pips=round(sg * (q.target_b - q.entry) / PIP, 1))
        final = sg * (w["price"] - q.entry) / PIP - COST
        for h in HOURS:
            n = int(np.searchsorted(T, np.datetime64(q.t + H * h))) - i      # その時刻より前の 1 分足の数
            closed = w["why"] != "time" and ex < n
            m = ex if closed else n
            best, worst = list(w["best"][:m]), list(w["worst"][:m])
            if closed:
                best.append(final); worst.append(final)
            # 時間がデータの端より先なら空欄
            past = not closed and (not m or np.datetime64(q.t + H * h) > T[-1])   # 足が無い時も空欄
            rec[f"float_{h}"] = "" if closed or past else round(float(w["close"][n - 1]), 1)
            rec[f"mfe_{h}"] = "" if past else round(float(max(best)), 1)
            rec[f"mae_{h}"] = "" if past else round(float(min(worst)), 1)
        upto = ex if w["why"] == "stop" else ex + 1
        got = np.flatnonzero(w["best"][:upto] >= 20 - 1e-9)
        if w["why"] == "target" and final < 20:
            got = got[got < ex]
        rec["min_to_plus20"] = int((T[i + got[0]] - T[i]) / np.timedelta64(1, "m")) + 1 if len(got) else ""
        rec["hours_to_exit"] = round(w["hrs"], 2)
        out_time = pd.Timestamp(T[i + ex]) if w["why"] != "time" else pd.Timestamp(T[i + ex]) + pd.Timedelta(minutes=1)
        for name, ends, close, mid, cl_exit in (("h1", h1_end, b.c.values, x["sma"], b.c.values if sg > 0 else ask.ac.values),
                                                ("d1", d_end, d.c.values, y["sma"], None)):
            against = sg * (close - mid) < 0
            last = int(np.searchsorted(ends.values, np.datetime64(q.t), side="right")) - 1
            rec[f"{name}_against_at_entry"] = "○" if against[last] else "×"
            hit = [n for n in range(last + 1, len(close)) if ends.iat[n] <= out_time and against[n] and not against[n - 1]]
            rec[f"{name}_cross"] = "○" if hit else "×"
            rec[f"{name}_cross_hour"] = rec[f"{name}_cross_float"] = ""
            if hit:
                n = hit[0]
                rec[f"{name}_cross_hour"] = round((ends.iat[n] - q.t) / H, 2)
                at = int(np.searchsorted(T, np.datetime64(ends.iat[n]))) - 1
                rec[f"{name}_cross_float"] = round(float(sg * ((m1.bc if sg > 0 else m1.ac).iat[at] - q.entry) / PIP - COST), 1)
        rows.append(rec)
    write(pd.DataFrame(rows), "r23_path.csv")
    write(z[["picture", "row"]], "r23_pics.csv")
    print("回数", len(rows), "データの端で切れた回", [q.picture for q in z.itertuples() if walk(m1, T, q)["short"]],
          "10 日の時間切れ", sum(walk(m1, T, q)["why"] == "time" for q in z.itertuples()))


# ---------------------------------------------------------------- 絵

def panel(D, ax, lines, ohlc, at, q, sg, bands, mark=None):
    n = len(ohlc[0])
    xs = np.arange(n)
    if bands:
        for names, style in ((("u2", "l2"), "-"), (("u3", "l3"), ":")):
            for name in names:
                ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    ax.plot(xs, lines["sma"], color=D.PINK, lw=1.6, zorder=2)
    D.candles(ax, xs, *ohlc, "#1a9850", "#d73027")
    ax.plot(at, q.entry, "^" if sg > 0 else "v", ms=12, color="gold", mec="black", zorder=8)
    gain = sg * (q.target_b - q.entry) / PIP
    items = [(q.s4, f"stop s4 {q.s4:.3f} ({q.pips_s4:.1f}p)", "#d00000", (0, (4, 2))),
             (q.target_b, f"target b {q.target_b:.3f} ({gain:.1f}p)", "#0077aa", ":"), (q.entry, f"entry {q.entry:.3f}", "black", "-")]
    lo, hi = min(np.nanmin(ohlc[2]), q.s4, q.target_b), max(np.nanmax(ohlc[1]), q.s4, q.target_b)
    if bands:
        lo, hi = min(lo, np.nanmin(lines["l3"])), max(hi, np.nanmax(lines["u3"]))
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    right = n + max(1, n * .01)
    ax.set_xlim(-1, n + n * .22)
    for val, _, color, style in items[:2]:
        ax.hlines(val, max(0, at - n * .2), right, colors=color, lw=2.0, linestyles=style, zorder=6)
    items.sort(key=lambda t: t[0])
    step = (hi - lo + 2 * pad) * .07
    ys = []
    for val, *_ in items:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    for (val, text, color, _), at_y in zip(items, ys):
        ax.annotate(text, xy=(right, val), xytext=(n + n * .045, at_y - over), fontsize=10, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=1.0), zorder=7)
    if mark is not None:
        ax.plot(mark[0], mark[1], "x", ms=14, mew=3.2, color="black", zorder=10)


def draw(lo_, hi_, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r23_after" if after else "r23")
    out.mkdir(parents=True, exist_ok=True)
    z0 = select()
    p = r21.prepare()
    m1, b, x, d, y, j, v = (p[n] for n in ("m1", "b", "x", "d", "y", "j", "v"))
    assert m1.t.max() < pd.Timestamp("2024-02-01")
    T = m1.t.values
    for q in z0.iloc[lo_:hi_].itertuples():
        sg, k = 1 if q.side == "buy" else -1, int(q.k)
        jj = int(j[k])
        assert b.t.iat[k] + H == q.t
        gain = sg * (q.target_b - q.entry) / PIP
        head = f"{q.picture}  {q.side.upper()}   stop s4 {q.pips_s4:.1f} pips    target b {gain:.1f} pips    entry {q.t + JST:%Y/%m/%d %H:%M} JST"
        assert r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)[0], q.picture   # 2 倍に足りない回は無いはず
        fig = plt.figure(figsize=(14, 10.5), dpi=100)
        fig.text(.05, .977, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 10 days, black x = exit (stop / target b / 10 days)" if after else "drawn only up to the entry bar")
        fig.text(.05, .954, note + "    (times JST)", fontsize=10, color="#8b0000", va="center")
        fig.text(.05, .933, "red dashed = stop s4 (2p outside last 2 closed days + today)      blue dotted = target b (daily 24-bar high/low)",
                 fontsize=10, color="#444444", va="center")
        top = fig.add_axes([.05, .53, .93, .37])
        low = fig.add_axes([.05, .06, .93, .41])
        s, cut = k - 119, max(0, jj - 58)
        names = ("sma", "u2", "l2", "u3", "l3")
        top_mark = low_mark = None
        if not after:
            part = np.flatnonzero(j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[d[n].values[cut:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][cut:jj + 1], v[n][k]] for n in names}
            z = k + 1
        else:
            w = walk(m1, T, q)
            when = pd.Timestamp(T[w["i"] + w["x"]])
            last = int(np.searchsorted(d.t.values, np.datetime64(q.t + pd.Timedelta(days=10) + r21.SHIFT), side="right"))
            ohlc = [d[n].values[cut:last] for n in "ohlc"]
            lines = {n: y[n][cut:last] for n in names}
            z = int(np.searchsorted(b.t.values, np.datetime64(when + pd.Timedelta(days=2)), side="right"))
            qd = int(np.searchsorted(d.t.values, np.datetime64((when + r21.SHIFT).floor("D")))) - cut
            qh = int(np.searchsorted(b.t.values, np.datetime64(when), side="right")) - 1 - s
            top_mark, low_mark = (qd, w["price"]), (qh, w["price"])
        at = jj + 1 - cut
        panel(D, top, lines, ohlc, at + .45, q, sg, True, top_mark)
        nd = len(ohlc[0])
        ticks = list(range(0, nd, max(1, nd // 6)))
        top.set_xticks(ticks, [f"{d.t.iat[cut + n]:%y/%m/%d}" for n in ticks], fontsize=9)
        top.set_title("DAILY (60 bars%s)  solid=+-2 sigma  dotted=+-3  pink=mid" % (" + after" if after else ", last = forming"), fontsize=11)
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        panel(D, low, {"sma": x["sma"][s:z]}, ohlc, k - s + .6, q, sg, False, low_mark)
        low.set_title("H1 (from 5 trading days before%s)  pink = H1 mid (21)  candles = Bid"
                      % (", to exit + 2 days" if after else ""), fontsize=11)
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
    print("描いた", lo_, "〜", min(hi_, len(z0)), "最大バイト", max(f.stat().st_size for f in out.glob("F*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
