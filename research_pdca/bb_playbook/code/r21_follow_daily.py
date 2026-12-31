"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 21 回:r17_follow の決まりのまま足だけを上げる(60 分足 → 日足、5 分足 → 60 分足)。表と絵だけ。勝ち負け・pips の合計は計算しない。
足の置き換えで決めた事:
  日足=UTC 22:00 区切り(日曜の分は月曜に入れる)。日足の線=閉じた 20 本の終値+今の 60 分足の終値(r17 の v と同じ)。
  流れ=r14 の物差し(n, a, c はそのまま)を「閉じた日足+今の値」の線に当てる。ATR は閉じた日足 14 本。閉じた日足だけの版も env_closed に残す。
  押しの切れ目=60 分足の時刻の空き 12 時間以上(5 分足の 60 分以上の 12 倍)。
  損切り=押しの端の 2 pips 外(買いはビッドの安値、売りはアスクの高値)。入る値=合図の 60 分足の終値(買いはアスク)。
  利確 a=日足 2σ、b=閉じた日足 23 本+今の日足の高値・安値、c=日足 3σ。
  4 時間足=UTC 22:00 から 4 時間ごと、閉じた足の 21 本平均が 1 本前より上か下か。週足=閉じた週の 20 本平均の傾き(2022 年の分だけから作る)。
  日足の助走だけ fxcm_m1_old の 2021-11-02 以降を使う。
  python -B r21_follow_daily.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r17_follow as r17                                                     # noqa: E402
import r18_follow2y as r18                                                   # noqa: E402
from signals import DATA, TABLES, JST, PIP, indicators, write, np, pd        # noqa: E402

picture_gate, yn, DOCS = r17.picture_gate, r17.yn, r17.DOCS
H = pd.Timedelta(hours=1)
D1 = pd.Timedelta(days=1)
H4 = pd.Timedelta(hours=4)
SHIFT = pd.Timedelta(hours=2)                       # UTC 22:00 区切り
BUF = 2 * PIP
OLD_FROM = r18.LONG_WARM - 60 * D1


def day_key(t):
    k = (t + SHIFT).dt.floor("D")
    wd = k.dt.dayofweek
    return k + pd.to_timedelta(np.where(wd == 6, 1, np.where(wd == 5, 2, 0)), unit="D")


def group(f, key):
    g = f.groupby(key, sort=True)
    return pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last())).rename_axis("t").reset_index()


def prepare():
    m1 = r18.read_long()                                                       # 2024-02-01 以降は読んだ直後に捨てる
    old = pd.read_csv(DATA.parent / "fxcm_m1_old" / "USDJPY_m1_2021.csv.gz")
    old["t"] = pd.to_datetime(old.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    old = old[old.t >= OLD_FROM].sort_values("t").rename(columns=r18.COLS)
    new = m1.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))

    g = new.groupby(new.t.dt.floor("60min"), sort=True)                       # b = 60 分足(r17 の 5 分足の役)
    b = pd.DataFrame(dict(o=g.o.first(), h=g.h.max(), l=g.l.min(), c=g.c.last())).rename_axis("t").reset_index()
    ask = pd.DataFrame(dict(ah=g.ah.max(), ac=g.ac.last())).reset_index(drop=True)
    x = indicators(b)

    old_b = old.rename(columns=dict(bo="o", bh="h", bl="l", bc="c"))[["t", "o", "h", "l", "c"]]
    f = pd.concat([old_b, new[["t", "o", "h", "l", "c"]]], ignore_index=True)
    d = group(f, day_key(f.t)).iloc[1:].reset_index(drop=True)                 # d = 日足。t は取引日(区切りは前日 22:00)
    y = indicators(d)

    key = day_key(b.t)
    jd = np.searchsorted(d.t.values, key.values)                               # その 60 分足がある日足
    assert (d.t.values[jd] == key.values).all()
    j = jd - 1
    jc = np.searchsorted((d.t + D1 - SHIFT).values, (b.t + H).values, side="right") - 1
    v = {n: np.full(len(b), np.nan) for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
    ok = j >= 19
    w = np.c_[np.lib.stride_tricks.sliding_window_view(d.c.values, 20)[j[ok] - 19], b.c.values[ok]]
    v["sma"][ok], v["sd"][ok] = w.mean(axis=1), w.std(axis=1)
    for n, m in (("u2", 2), ("l2", -2), ("u3", 3), ("l3", -3)):
        v[n] = v["sma"] + m * v["sd"]

    a_, c_, n_ = r17.r14.params()
    closed = r17.r14.measures(d, y)
    env_closed = r17.r14.classify(closed, a_, c_, n_)[jc]
    atr = closed["atr"][j]
    now = {}
    for n in (5, 10):
        for name, line, cur in (("c", y["sma"], v["sma"]), ("u", y["u2"], v["u2"]), ("l", y["l2"], v["l2"])):
            now[f"{name}{n}"] = (cur - line[j + 1 - n]) / atr
    env = r17.r14.classify(now, a_, c_, n_)

    four = group(new, (new.t + SHIFT).dt.floor("4h") - SHIFT)
    week = group(new, day_key(new.t).dt.to_period("W-SUN").dt.start_time)
    return dict(m1=m1, b=b, ask=ask, x=x, d=d, y=y, j=j, jc=jc, v=v, env=env, env_closed=env_closed, four=four, week=week)


def slope(frame, ends, length, done):
    """done までに閉じた足で、length 本平均が 1 本前より上なら +1、下なら -1。足りなければ 0。"""
    i = int(np.searchsorted(ends, np.datetime64(done), side="right")) - 1
    if i < length:
        return 0
    c = frame.c.values
    return int(np.sign(c[i - length + 1:i + 1].mean() - c[i - length:i].mean()))


def table():
    p = prepare()
    b, ask, x, d, y, j, jc, v = (p[n] for n in ("b", "ask", "x", "d", "y", "j", "jc", "v"))
    ends4 = (p["four"].t + H4).values
    endsw = (p["week"].t + 4 * D1 + 22 * H).values
    # r17.pullbacks をそのまま使う。切れ目の「60 分」を 12 時間にするため、時刻を 1/12 に縮めて渡す。
    b2 = b.assign(t=b.t.iat[0] + (b.t - b.t.iat[0]) / 12)
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        near_side = sg * (d.c.values - y["sma"]) / y["sd"] >= 1
        touch = sg * ((d.h if sg > 0 else d.l).values - y["sma"]) / y["sd"] >= 1.8
        lo = b.l.values if sg > 0 else -b.h.values
        want = "up" if sg > 0 else "down"
        for start, low_i, k, how in r17.pullbacks(sg, b2, x):
            done = b.t.iat[k] + H
            if done < r18.LONG_START or done >= r18.LONG_END:
                continue
            jj, q = int(j[k]), int(jc[k])
            entry = ask.ac.iat[k] if sg > 0 else b.c.iat[k]
            edge = b.l.iat[low_i] if sg > 0 else ask.ah.values[start:k + 1].max()
            stop = edge - sg * BUF
            risk = round(sg * (entry - stop) / PIP, 1)
            if risk <= 0:
                continue
            u2, u3 = (v["u2"][k], v["u3"][k]) if sg > 0 else (v["l2"][k], v["l3"][k])
            part = np.flatnonzero(j[max(0, k - 30):k + 1] == jj) + max(0, k - 30)
            if sg > 0:
                recent = max(d.h.values[jj - 22:jj + 1].max(), b.h.values[part].max())
            else:
                recent = min(d.l.values[jj - 22:jj + 1].min(), b.l.values[part].min())
            rec = {}
            for name, target in (("a", u2), ("b", recent), ("c", u3)):
                ok, _, gain, rr = picture_gate.check(sg, entry, stop, target)
                rec.update({f"target_{name}": target, f"pips_{name}": gain, f"rr_{name}": rr, f"ok2x_{name}": yn(ok)})
            seg = slice(start, k + 1)
            mid, sd = sg * x["sma"][seg], x["sd"][seg]
            depth = "-2s" if np.any(lo[seg] <= mid - 2 * sd) else "-1s" if np.any(lo[seg] <= mid - sd) else "mid"
            h4, wk = slope(p["four"], ends4, 21, done), slope(p["week"], endsw, 20, done)
            rows.append(dict(
                side=side, signal_utc=b.t.iat[k], entry_utc=done, entry_jst=done + JST, entry=entry, stop=stop, stop_pips=risk,
                **rec, env_r14=p["env"][k], with_trend=yn(p["env"][k] == want), env_closed=p["env_closed"][k],
                with_trend_closed=yn(p["env_closed"][k] == want), trigger=how, depth_h1=depth,
                walk_d_close_1s=r17.run_length(near_side, q), walk_d_touch_2s=r17.run_length(touch, q),
                h4_ma21_same="?" if h4 == 0 else yn(h4 == sg), week_ma20_same="?" if wk == 0 else yn(wk == sg),
                outside_d_2s=yn(sg * (entry - u2) > 0), entry_from_low_pips=round(sg * (entry - edge) / PIP, 1),
                entry_from_h1mid_pips=round(sg * (entry - x["sma"][k]) / PIP, 1), pull_bars=k - start + 1,
                k=k, low_i=low_i, start_i=start))
    out = pd.DataFrame(rows).sort_values(["signal_utc", "side"]).reset_index(drop=True)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    write(out, "r21_entries.csv")

    trend = out[out.with_trend == "○"]
    pool = trend[trend.ok2x_b == "○"]
    note = "with_trend ∧ b 2倍以上"
    if len(pool) < 24:
        pool, note = trend, "with_trend 全部(2倍以上が 24 未満)"
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    write(pd.DataFrame(dict(picture=[f"D{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r21_pics.csv")

    for name, z in (("全部", out), ("流れと同じ", trend), ("それ以外", out[out.with_trend != "○"])):
        print(name, len(z), z.entry_utc.dt.year.value_counts().sort_index().to_dict(), z.side.value_counts().to_dict(),
              "真ん中 stop", round(float(z.stop_pips.median()), 1), "a b c", [round(float(z[f"pips_{n}"].median()), 1) for n in "abc"],
              "2倍以上 a b c", [int((z[f"ok2x_{n}"] == "○").sum()) for n in "abc"], "後ろ a b c", [int((z[f"pips_{n}"] <= 0).sum()) for n in "abc"])
    print("閉じた日足だけの流れで同じ", int((out.with_trend_closed == "○").sum()), "2 つの版が違う行", int((out.env_r14 != out.env_closed).sum()))
    print("週足 ?", int((out.week_ma20_same == "?").sum()), "4h ?", int((out.h4_ma21_same == "?").sum()), "日足の本数 助走", int((d.t < r18.LONG_START).sum()))
    print("最初", out.entry_utc.min(), "最後", out.entry_utc.max(), "母数", note, len(pool), "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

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
    items = [(it.stop, f"stop {it.stop:.3f}", "#d00000", 2.0), (it.target_a, f"a {it.target_a:.3f}", "#008000", 2.0),
             (it.target_b, f"b {it.target_b:.3f}", "#e07000", 2.0), (it.target_c, f"c {it.target_c:.3f}", "#7b1fa2", 1.5)]
    lo, hi = np.nanmin(ohlc[2]), np.nanmax(ohlc[1])
    if bands:
        lo, hi = min(lo, np.nanmin(lines["l3"])), max(hi, np.nanmax(lines["u3"]))
    values = [z[0] for z in items]
    lo, hi = min(lo, *values), max(hi, *values)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    right = n + max(1, n * .01)
    ax.set_xlim(-1, n + n * .16)
    left = max(0, at - n * .2)
    for val, _, color, lw in items:
        ax.hlines(val, left, right, colors=color, lw=lw, ls=":", zorder=6)
    labels = sorted([(v, t, c) for v, t, c, _ in items] + [(it.entry, f"entry {it.entry:.3f}", "black")])
    step = (hi - lo + 2 * pad) * .068
    ys = []
    for val, _, _ in labels:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color), at_y in zip(labels, ys):
        ax.annotate(text, xy=(right, val), xytext=(n + n * .04, at_y), fontsize=10, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), zorder=7)


def first_touch(m1, it, sg):
    """入ってから 10 日で損切りか利確 b に先に触れた 1 分足(時刻, 値段)。無ければ None。"""
    z = m1[(m1.t >= it.entry_utc) & (m1.t < it.entry_utc + 10 * D1)]
    o, worst, best = (z.bo, z.bl, z.bh) if sg > 0 else (z.ao, z.ah, z.al)
    ahead = it.pips_b > 0
    stopped = (sg * (worst - it.stop) <= 0).values
    reached = (sg * (best - it.target_b) >= 0).values if ahead else np.zeros(len(z), bool)
    hit = np.flatnonzero(stopped | reached)
    if not len(hit):
        return None
    i = hit[0]
    if stopped[i]:
        price = o.iat[i] if sg * (o.iat[i] - it.stop) <= 0 else it.stop
    else:
        price = o.iat[i] if sg * (o.iat[i] - it.target_b) >= 0 else it.target_b
    return z.t.iat[i], price


def draw(lo_, hi_, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r21_after" if after else "r21")
    out.mkdir(parents=True, exist_ok=True)
    p = prepare()
    b, x, d, y, j, v = (p[n] for n in ("b", "x", "d", "y", "j", "v"))
    t = pd.read_csv(TABLES / "r21_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])
    t = pd.read_csv(TABLES / "r21_pics.csv", comment="#").merge(t, on="row")
    for it in t.iloc[lo_:hi_].itertuples():
        sg, k, jj = 1 if it.side == "buy" else -1, int(it.k), int(j[int(it.k)])
        head = (f"{it.picture}  {it.side.upper()}  stop {it.stop_pips:.1f}p    a {it.pips_a:.1f}p x{it.rr_a:.1f}    "
                f"b {it.pips_b:.1f}p x{it.rr_b:.1f}    c {it.pips_c:.1f}p x{it.rr_c:.1f}")
        if not picture_gate.check(sg, it.entry, it.stop, it.target_b)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10.5), dpi=100)
        fig.text(.05, .977, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 10 days, black x = first touch of stop or target b" if after else "drawn only up to the entry bar")
        fig.text(.05, .954, note + f"    daily env={it.env_r14}  trigger={it.trigger}  (times JST)", fontsize=10, color="#8b0000", va="center")
        fig.text(.05, .933, "green dotted = a: daily 2 sigma   orange dotted = b: daily 24-bar high/low   purple dotted = c: daily 3 sigma   "
                 "red dotted = stop (pullback end + 2p)", fontsize=10, color="#444444", va="center")
        top = fig.add_axes([.05, .53, .93, .37])
        low = fig.add_axes([.05, .06, .93, .41])
        h0, s = jj - 58, k - 119
        cut = max(0, h0)
        end = it.entry_utc + 10 * D1
        names = ("sma", "u2", "l2", "u3", "l3")
        if not after:
            part = np.flatnonzero(j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[d[n].values[cut:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][cut:jj + 1], v[n][k]] for n in names}
            z = k + 1
        else:
            last = int(np.searchsorted(d.t.values, np.datetime64(end + r17.pd.Timedelta(hours=2)), side="right"))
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
        low.plot(int(it.low_i) - s, b.l.values[int(it.low_i)] if sg > 0 else b.h.values[int(it.low_i)], "o", ms=13, mfc="none", mec="black", mew=1.6, zorder=9)
        low.set_title("H1 (from 5 trading days before%s)  pink = H1 mid (21)  circle = end of pullback  (entry = close of signal bar)"
                      % (", up to 10 days after" if after else ""), fontsize=11)
        ticks = list(range(0, z - s, (z - s) // 8))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if after:
            top.axvline(at + .5, color="gray", lw=.8, ls="-.")
            low.axvline(k - s + .5, color="gray", lw=.8, ls="-.")
            mark = first_touch(p["m1"], it, sg)
            if mark is not None:
                when, price = mark
                qd = int(np.searchsorted(d.t.values, np.datetime64((when + r17.pd.Timedelta(hours=2)).floor("D")))) - cut
                qh = int(np.searchsorted(b.t.values, np.datetime64(when), side="right")) - 1 - s
                for ax, q in ((top, qd), (low, qh)):
                    ax.plot(q, price, "x", ms=14, mew=3.2, color="black", zorder=10)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo_, "〜", min(hi_, len(t)), "最大バイト", max(q.stat().st_size for q in out.glob("D*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
    else:
        draw(*map(int, args), after=mode == "after")
