"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 16 回:第 15 回の入る回で、損切りに着いた後の「入り直し」(所有者 M671)の表と絵。r15 の表とコードは変えない。
勝ち負け・pips の合計は数えない。入り直しの後の結果は表に書かず、画面にも出さない。
  python -B r16_reentry.py table | check | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r11                                                                   # noqa: E402
import exits                                                                 # noqa: E402
import r15_entries as r15                                                    # noqa: E402
from signals import TABLES, JST, PIP, load, write, np, pd                    # noqa: E402

M5 = pd.Timedelta(minutes=5)
H = pd.Timedelta(hours=1)
EXIT_WAIT, RE_WAIT = 6 * H, 3 * H
OUTSIDE = 0.5 * PIP
MID_N = 20                                                                   # 第 16 回の指定。バンドの中心(21 本、B02)とは別
yn = r11.yn


def bars5():
    """1 分足の Bid と Ask を 5 分足にまとめる。買いは Bid、売りは Ask で降りる(r15 の leave と同じ側)。"""
    m = exits.load_m1()
    d = pd.DataFrame(m)
    g = d.groupby(d.t.dt.floor("5min"), sort=True)
    return pd.DataFrame(dict(bo=g.bo.first(), bh=g.bh.max(), bl=g.bl.min(), ao=g.ao.first(), ah=g.ah.max(), al=g.al.min())).rename_axis("t").reset_index()


def first_touch(q, sg, start, stop, target, wait=EXIT_WAIT):
    """start(入る足の番号)から wait の中で先に着いた方。同じ足で両方なら損切り。60 分以上の空きで打ち切り。-> (名, 番号)"""
    p = "b" if sg > 0 else "a"
    o = q[p + "o"].values
    worst, best = (q.bl.values, q.bh.values) if sg > 0 else (q.ah.values, q.al.values)
    t = q.t.values
    end = t[start] + np.timedelta64(wait)
    for i in range(start, len(t)):
        if t[i] >= end or (i > start and t[i] - t[i - 1] >= exits.GAP):
            break
        if sg * (o[i] - stop) <= 0:
            return "stop", i
        if sg * (o[i] - target) >= 0:
            return "target", i
        if sg * (worst[i] - stop) <= 0:
            return "stop", i
        if sg * (best[i] - target) >= 0:
            return "target", i
    return "none", -1


def mid_line(c, n=MID_N):
    return pd.Series(c).rolling(n).mean().values


def find_re(t, c, mid, sg, stop_i, crossing=True):
    """損切りの足の次から 3 時間以内で、終値が真ん中の線を入る向きへ越えた最初の足。無ければ -1。"""
    end = t[stop_i] + np.timedelta64(M5 + RE_WAIT)
    for i in range(stop_i + 1, len(t)):
        if t[i] >= end:
            break
        if sg * (c[i] - mid[i]) > 0 and (not crossing or sg * (c[i - 1] - mid[i - 1]) <= 0):
            return i
    return -1


def build(prep, q, t15, crossing=True, mid_n=MID_N):
    b, h, x, y, j, jc, v, sq = prep
    env = r15.environment(h, y)
    assert (q.t.values == b.t.values).all()
    t, c = b.t.values, b.c.values
    mid = mid_line(c, mid_n)
    rows = []
    for it in t15.itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(it.k)
        e = k + 1
        assert b.t.iat[e] == it.entry_utc
        name, at = first_touch(q, sg, e, it.stop, it.target)
        row = dict(row=it.row, tactic=it.tactic, side=it.side, entry_utc=it.entry_utc, entry=it.entry, stop=it.stop, target=it.target,
                   first_exit=name, first_exit_utc=b.t.iat[at] if at >= 0 else pd.NaT)
        i = find_re(t, c, mid, sg, at, crossing) if name == "stop" else -1
        if i >= 0:
            entry = c[i]
            edge = b.l.values[e:i + 1].min() if sg > 0 else b.h.values[e:i + 1].max()
            stop = edge - sg * OUTSIDE
            target, centre = v["u2" if sg > 0 else "l2"][i], v["sma"][i]
            risk = sg * (entry - stop) / PIP
            gain, gain_c = sg * (target - entry) / PIP, sg * (centre - entry) / PIP
            better = sg * (it.entry - entry) / PIP
            row.update(re_bar_utc=b.t.iat[i], re_entry_utc=b.t.iat[i] + M5, re_entry_jst=b.t.iat[i] + M5 + JST, re_entry=entry,
                       re_stop=stop, re_target=target, re_target_centre=centre, re_stop_pips=risk, re_target_pips=gain, re_centre_pips=gain_c,
                       rr=gain / risk, rr_centre=gain_c / risk, ok2x=yn(picture_gate.check(sg, entry, stop, target)[0]),
                       env_r14=env[int(jc[i])], minutes=int((b.t.iat[i] + M5 - it.entry_utc) / pd.Timedelta(minutes=1)),
                       re_vs_first_pips=better, re_better=yn(better > 0), k=k, re_i=i, stop_i=at)
        rows.append(row)
    out = pd.DataFrame(rows)
    for col in ("k", "re_i", "stop_i", "minutes"):
        out[col] = out[col].astype("Int64")
    return out


def read15():
    return pd.read_csv(TABLES / "r15_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])


def table():
    prep, q, t15 = r11.prepare(load()), bars5(), read15()
    out = build(prep, q, t15)
    write(out, "r16_reentry.csv")
    got = out[out.re_i.notna()].sort_values(["re_entry_utc", "tactic", "side", "row"])
    n = len(got)
    pick = got.iloc[[int(n / 48 + i * n / 24) for i in range(24)]]
    write(pd.DataFrame(dict(picture=[f"R{i + 1:02d}" for i in range(24)], row=pick.row.values)), "r16_pics.csv")

    stopped = out[out.first_exit == "stop"]
    print("全部", len(out), "損切りに着いた", len(stopped), "入り直しあり", n)
    for c in ("re_stop_pips", "re_target_pips", "re_centre_pips", "rr", "rr_centre", "minutes", "re_vs_first_pips"):
        print(" 真ん中", c, round(float(got[c].median()), 2))
    print("2倍未満(反対の2σ)", int((got.ok2x == "×").sum()), "2σが後ろ", int((got.re_target_pips <= 0).sum()), "中心線が後ろ", int((got.re_centre_pips <= 0).sum()))
    print("入り直しが有利", int((got.re_better == "○").sum()), "env", got.env_r14.value_counts().to_dict())

    # 決め方を変えたら入り直しの足が何回違うか(数だけ)
    for label, kw in (("越えたでなく向こう側にあるだけ", dict(crossing=False)), ("真ん中の線を21本", dict(mid_n=21))):
        alt = build(prep, q, t15, **kw)
        a, z = alt.re_i.fillna(-1), out.re_i.fillna(-1)
        print("比べ", label, "入り直しあり", int((a >= 0).sum()), "足が違う", int((a != z).sum()))


def check():
    """点検:(1) 最初の降り方を r15 の 1 分足の leave と照らす(違う数だけ) (2) 絵の 24 回は、入り直しの足より後を切って作り直す。"""
    m1 = load()
    q, t15 = bars5(), read15()
    out = read()
    full = exits.load_m1()
    allrows = pd.read_csv(TABLES / "r16_reentry.csv", comment="#", parse_dates=["first_exit_utc"])
    diff = 0
    for it, o in zip(t15.itertuples(), allrows.itertuples()):
        assert it.row == o.row
        got = r15.leave(full, it, 1 if it.side == "buy" else -1)
        name = "none"
        if got is not None:
            sg = 1 if it.side == "buy" else -1
            name = "stop" if sg * (got[1] - it.stop) <= 1e-9 else "target" if sg * (got[1] - it.target) >= -1e-9 else "none"
        diff += name != o.first_exit
    print("5分足と1分足で最初の降り方が違う", diff, "/", len(t15))
    keys = ["re_entry", "re_stop", "re_target", "re_target_centre", "env_r14", "first_exit"]
    bad = 0
    for o in out.itertuples():
        part = m1[m1.t < o.re_entry_utc].reset_index(drop=True)
        prep = r11.prepare(part)
        new = build(prep, q[q.t < o.re_entry_utc].reset_index(drop=True), t15[t15.row == o.row])
        g = new.iloc[0]
        same = all(g[c] == getattr(o, c) if isinstance(g[c], str) else abs(g[c] - getattr(o, c)) < 1e-4 for c in keys)
        bad += not same
    print("後を切った点検", len(out), "違う", bad)


def read():
    t = pd.read_csv(TABLES / "r16_reentry.csv", comment="#", parse_dates=["entry_utc", "first_exit_utc", "re_bar_utc", "re_entry_utc"])
    pics = pd.read_csv(TABLES / "r16_pics.csv", comment="#")
    return pics.merge(t, on="row")


# ---------------------------------------------------------------- 絵

def panel(D, ax, lines, mid, ohlc, marks, it, sg, width):
    """marks=(最初の入りの位置, 損切りの足の位置, 入り直しの位置)。右の札は重ならないようにずらす。"""
    first, out_at, re_at = marks
    xs = np.arange(len(lines["sma"]))
    for name, style in (("u3", ":"), ("l3", ":"), ("u2", "-"), ("l2", "-")):
        ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    for m in (1, -1):
        ax.plot(xs, lines["sma"] + m * lines["sd"], color="#7f8fa6", lw=.9, ls="--", zorder=2)
    ax.plot(np.arange(len(mid)), mid, color=D.PINK, lw=1.5, zorder=2)
    D.candles(ax, np.arange(len(ohlc[0])), *ohlc, "#1a9850", "#d73027")
    up = "^" if sg > 0 else "v"
    ax.plot(first, it.entry, up, ms=13, color="#9e9e9e", mec="black", zorder=8)
    ax.hlines(it.stop, first, out_at, colors="#707070", lw=1.8, ls=":", zorder=6)
    ax.plot(out_at, it.stop, "x", ms=11, mew=2.8, color="#606060", zorder=9)
    ax.plot(re_at, it.re_entry, up, ms=13, color="#ff8c00", mec="black", zorder=8)
    left = max(0, re_at - max(6, width // 6))
    for val, color, lw in ((it.re_stop, "#d00000", 2.2), (it.re_target, "#008000", 2.2), (it.re_target_centre, "#008000", 1.1)):
        ax.hlines(val, left, width + .5, colors=color, lw=lw, ls=":", zorder=6)
    values = [it.entry, it.stop, it.re_entry, it.re_stop, it.re_target, it.re_target_centre]
    lo = min(ohlc[2].min(), np.nanmin(lines["l3"]), *values)
    hi = max(ohlc[1].max(), np.nanmax(lines["u3"]), *values)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, width + max(10, width * .17))
    labels = sorted([(it.entry, f"1st entry {it.entry:.3f}", "#555555"), (it.stop, f"1st stop {it.stop:.3f}", "#555555"),
                     (it.re_entry, f"re entry {it.re_entry:.3f}", "#c86400"), (it.re_stop, f"re stop {it.re_stop:.3f}", "#d00000"),
                     (it.re_target, f"re target 2s {it.re_target:.3f}", "#008000"), (it.re_target_centre, f"re mid {it.re_target_centre:.3f}", "#008000")])
    gap = (hi - lo + 2 * pad) * .062                                          # 札 1 行の高さより広く
    ys = []
    for val, _, _ in labels:
        ys.append(val if not ys else max(val, ys[-1] + gap))
    over = max(0, ys[-1] - hi)
    ys = [s - over for s in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - gap)
    for (val, text, color), at in zip(labels, ys):
        ax.plot([width + .5, width + 1.5], [val, at], color=color, lw=.8, zorder=6)
        ax.text(width + 1.8, at, text, fontsize=9.5, color=color, va="center", zorder=7)


def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = r15.DOCS / ("r16_after" if after else "r16")
    out.mkdir(parents=True, exist_ok=True)
    b, h, x, y, j, jc, v, sq = r11.prepare(load())
    q = bars5() if after else None
    mid = mid_line(b.c.values)
    for it in read().iloc[lo:hi].itertuples():
        sg, buy = 1 if it.side == "buy" else -1, it.side == "buy"
        e, i, at = int(it.k) + 1, int(it.re_i), int(it.stop_i)
        jj = int(j[i])
        head = (f"{it.picture}  {'BUY' if buy else 'SELL'}  tactic {1 if it.tactic == 'T1' else 2}  RE-ENTRY  stop {it.re_stop_pips:.1f} pips  "
                f"target 2s {it.re_target_pips:.1f} pips (ratio {it.rr:.2f})  mid {it.re_centre_pips:.1f} pips (ratio {it.rr_centre:.2f})")
        if not picture_gate.check(sg, it.re_entry, it.re_stop, it.re_target)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=13, va="center")
        note = "experiment only / no trading.  " + ("AFTER: 6h after re-entry, black x = exit" if after else "drawn only up to the re-entry bar")
        fig.text(.05, .952, note, fontsize=10, color="#8b0000", va="center")
        top = fig.add_axes([.05, .53, .93, .38])
        low = fig.add_axes([.05, .06, .93, .40])
        end = it.re_entry_utc + EXIT_WAIT
        # 上:60 分足 60 本(右端は入り直しの足までの作りかけ)
        h0 = jj - 58
        if not after:
            part = np.flatnonzero(j[:i + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[i])
            ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][h0:jj + 1], v[n][i]] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        else:
            last = int(np.searchsorted(h.t.values, np.datetime64(end))) - 1
            ohlc = [h[n].values[h0:last + 1] for n in "ohlc"]
            lines = {n: y[n][h0:last + 1] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        hpos = lambda n: int(j[n]) + 1 - h0                                     # その 5 分足がある 60 分足の位置
        hmarks = (hpos(e), hpos(at), hpos(i))
        width = max(60, len(ohlc[0]))
        panel(D, top, lines, lines["sma"], ohlc, hmarks, it, sg, width)
        top.set_title("H1 (60 bars)  solid=+-2 sigma  dashed=+-1  dotted=+-3  pink=mid", fontsize=11)
        ticks = [0, 12, 24, 36, 48, 59]
        top.set_xticks(ticks, [f"{(h.t.iat[h0 + p] if h0 + p <= jj else b.t.iat[i].floor('60min')) + JST:%m/%d %H:%M}" for p in ticks], fontsize=9)
        # 下:5 分足、最初の入りの 1 時間前から入り直しの足まで
        s = e - 12
        z = i + 1 if not after else int(np.searchsorted(b.t.values, np.datetime64(end)))
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        lines = {n: x[n][s:z] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        width = max(36, z - s)
        panel(D, low, lines, mid[s:z], ohlc, (e - s, at - s, i - s), it, sg, width)
        low.plot(np.arange(z - s), v["l2" if buy else "u2"][s:z], color="#ff8c00", lw=1.8, zorder=3)
        low.set_title(f"M5 (from 1h before 1st entry)  pink={MID_N}-bar mean.  orange line = H1 {'-' if buy else '+'}2 sigma.  grey=1st, orange=re-entry", fontsize=11)
        ticks = list(range(0, z - s, max(6, (z - s) // 8)))
        low.set_xticks(ticks, [f"{b.t.iat[s + p] + JST:%m/%d %H:%M}" for p in ticks], fontsize=9)
        if not after:
            top.axvline(hmarks[2] + .5, color="gray", lw=.8, ls="-.")
            low.axvline(i - s + .5, color="gray", lw=.8, ls="-.")
        elif i + 1 < len(q):
            name, n = first_touch(q, sg, i + 1, it.re_stop, it.re_target)
            if name != "none":
                price = it.re_stop if name == "stop" else it.re_target
                for ax, p in ((top, hpos(n)), (low, n - s)):
                    ax.plot(p, price, "x", ms=15, mew=3.5, color="black", zorder=10)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo, "〜", min(hi, len(read())), "最大バイト", max(p.stat().st_size for p in out.glob("R*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode in ("table", "check"):
        globals()[mode]()
    else:
        draw(*map(int, args), after=mode == "after")
