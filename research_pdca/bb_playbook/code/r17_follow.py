"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 17 回:60 分足が沿って動いている向きに付いて行く入り方の、入る回の表と絵。勝ち負け・pips の合計は計算しない。
資料にある所:順張り・押し目買い/戻り売り(スライド 4・6)、合図=平均足の色反転か 5EMA が中心線を抜ける(11・13・14、B29)、
              損切り=直近安値の少し下(13)、利確の線=2σ(8・13)と +3σ(5、バンドウォーク)。
AI の仮の所:押し=5 分足が中心線(21 本)に触れる/割る、1 回の押しに 1 回、0.5 pips、入る値=合図の足の終値、利確 b=60 分足 24 本の高安。
  python -B r17_follow.py table | draw 開始 終了 | after 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import picture_gate                                                          # noqa: E402
import r11                                                                   # noqa: E402
import r14                                                                   # noqa: E402
import exits                                                                 # noqa: E402
from signals import TABLES, HERE, JST, PIP, START, END, load, write, np, pd   # noqa: E402

DOCS = HERE.parent.parent / "docs" / "research" / "bb_playbook"
M5 = pd.Timedelta(minutes=5)
H = pd.Timedelta(hours=1)
BUF = 0.5 * PIP
yn = r11.yn


def prepare():
    """5 分足・60 分足(r11 と同じ)と、5 分足のアスクの高値・安値・終値、1 分足。"""
    b, h, x, y, j, jc, v, sq = r11.prepare(load())
    full = exits.load_m1()
    f = pd.DataFrame({n: full[n] for n in ("t", "ah", "al", "ac")})
    g = f.groupby(f.t.dt.floor(M5), sort=True)
    ask = pd.DataFrame(dict(ah=g.ah.max(), al=g.al.min(), ac=g.ac.last()))
    assert (ask.index.values == b.t.values).all()
    return b, h, x, y, j, jc, v, ask, full


def pullbacks(sg, b, x, ai=False):
    """押し 1 回につき合図 1 つ。足 i は i までの値だけ。返り値 (押しの始め, 端の足, 合図の足, 合図の名)。
    ai=False:資料の合図(平均足の色反転か 5EMA)。ai=True:AI の仮の形(陽線で前の足の高値越え)。"""
    lo = b.l.values if sg > 0 else -b.h.values
    hi = b.h.values if sg > 0 else -b.l.values
    o, c = sg * b.o.values, sg * b.c.values
    m, e = sg * x["sma"], sg * x["ema"]
    blue = sg * x["ha_c"] > sg * x["ha_o"]
    flip = np.r_[False, blue[1:] & ~blue[:-1]]
    cross = np.r_[False, (e[1:] > m[1:]) & (e[:-1] <= m[:-1])]
    gap = np.r_[False, np.diff(b.t.values) >= np.timedelta64(60, "m")]
    out, p, armed = [], None, True
    for i in range(130, len(c)):
        if gap[i]:                                                             # 週末などの空きで押しは切る
            p, armed = None, True
        if p is None:
            if not armed:
                armed = lo[i] > m[i]                                           # 一度、線から離れるまで次の押しを始めない
                continue
            if lo[i] <= m[i]:
                p = dict(start=i, low_i=i, low=lo[i])
            continue
        if lo[i] < p["low"]:
            p.update(low=lo[i], low_i=i)
            continue
        up = c[i] > o[i] and c[i] > hi[i - 1]
        if (up if ai else flip[i] or cross[i]):
            how = "prev_high" if ai else "both" if flip[i] and cross[i] else "heikin_flip" if flip[i] else "ema_cross"
            out.append((p["start"], p["low_i"], i, how))
            p, armed = None, bool(lo[i] > m[i])
    return out


def run_length(flags, q):
    n = 0
    while q - n >= 0 and flags[q - n]:
        n += 1
    return n


def table(ai=False):
    b, h, x, y, j, jc, v, ask, _ = prepare()
    a_, c_, n_ = r14.params()
    env = r14.classify(r14.measures(h, y), a_, c_, n_)
    mins_gap = b.t.values[1:][np.diff(b.t.values) >= np.timedelta64(60, "m")]
    rows = []
    for sg, side in ((1, "buy"), (-1, "sell")):
        near_side = sg * (h.c.values - y["sma"]) / y["sd"] >= 1                 # 終値が同じ側の 1σ より外
        touch = (sg * ((h.h if sg > 0 else h.l).values - y["sma"]) / y["sd"]) >= 1.8
        lo = b.l.values if sg > 0 else -b.h.values
        for start, low_i, k, how in pullbacks(sg, b, x, ai):
            done = b.t.iat[k] + M5
            if done < START or done >= END:
                continue
            q, jj = int(jc[k]), int(j[k])
            entry = ask.ac.iat[k] if sg > 0 else b.c.iat[k]                    # 合図の足の終値(買いはアスク)
            low_px = b.l.iat[low_i] if sg > 0 else ask.ah.values[start:k + 1].max()   # 売りの損切りはアスクで当たる
            stop = low_px - sg * BUF
            risk = round(sg * (entry - stop) / PIP, 1)
            if risk <= 0:
                continue
            u2, u3 = (v["u2"][k], v["u3"][k]) if sg > 0 else (v["l2"][k], v["l3"][k])
            part = np.flatnonzero(j[max(0, k - 20):k + 1] == jj) + max(0, k - 20)
            if sg > 0:
                recent = max(h.h.values[jj - 22:jj + 1].max(), b.h.values[part].max())
            else:
                recent = min(h.l.values[jj - 22:jj + 1].min(), b.l.values[part].min())
            rec = {}
            for name, target in (("a", u2), ("b", recent), ("c", u3)):
                ok, _, gain, rr = picture_gate.check(sg, entry, stop, target)
                rec.update({f"target_{name}": target, f"pips_{name}": gain, f"rr_{name}": rr, f"ok2x_{name}": yn(ok)})
            seg = slice(start, k + 1)
            mid, sd = sg * x["sma"][seg], x["sd"][seg]
            depth = "-2s" if np.any(lo[seg] <= mid - 2 * sd) else "-1s" if np.any(lo[seg] <= mid - sd) else "mid"
            vm2 = sg * v["sma"][seg] + 1.8 * v["sd"][seg]                       # 60 分足の同じ側 2σ 付近(見える線)
            want = "up" if sg > 0 else "down"
            rows.append(dict(
                side=side, signal_utc=b.t.iat[k], entry_utc=done, entry_jst=done + JST, entry=entry, stop=stop, stop_pips=risk,
                **rec, env_r14=env[q], with_trend=yn(env[q] == want), trigger=how, depth_m5=depth,
                walk_h1_close_1s=run_length(near_side, q), walk_h1_touch_2s=run_length(touch, q),
                outside_h1_2s=yn(sg * (entry - u2) > 0), pull_reached_h1_2s=yn(np.any(lo[seg] <= vm2)),
                entry_from_low_pips=round(sg * (entry - low_px) / PIP, 1), entry_from_m5mid_pips=round(sg * (entry - x["sma"][k]) / PIP, 1),
                pull_bars=k - start + 1, after_gap=yn(np.any((mins_gap <= np.datetime64(done)) & (np.datetime64(done) - mins_gap < np.timedelta64(60, "m")))),
                k=k, low_i=low_i, start_i=start))
    out = pd.DataFrame(rows).sort_values(["signal_utc", "side"]).reset_index(drop=True)
    out.insert(0, "row", np.arange(1, len(out) + 1))
    write(out, "r17_entries_ai_trigger.csv" if ai else "r17_entries.csv")

    trend = out[out.with_trend == "○"]
    print("---", "AI の仮の合図(前の足超え)" if ai else "資料の合図")
    pool = trend[trend.ok2x_b == "○"]
    if len(pool) < 24:
        pool = out[out.ok2x_b == "○"]
    got = pool.iloc[[int(len(pool) / 48 + i * len(pool) / 24) for i in range(24)]] if len(pool) > 24 else pool
    if not ai:                                                                 # 絵は資料の合図の表から
        write(pd.DataFrame(dict(picture=[f"F{i + 1:02d}" for i in range(len(got))], row=got.row.values)), "r17_pics.csv")

    print("全部", len(out), "env×side", out.groupby(["env_r14", "side"]).size().to_dict())
    for name, z in (("全部", out), ("向きに付いて行く回", trend)):
        print(name, len(z), "中央値 stop", round(float(z.stop_pips.median()), 1), "a", round(float(z.pips_a.median()), 1),
              "b", round(float(z.pips_b.median()), 1), "c", round(float(z.pips_c.median()), 1),
              "2倍未満 a b c", [int((z[f"ok2x_{n}"] == "×").sum()) for n in "abc"], "b が後ろ", int((z.pips_b <= 0).sum()),
              "a が後ろ", int((z.pips_a <= 0).sum()))
    print("付いて行く回 trigger", trend.trigger.value_counts().to_dict(), "depth", trend.depth_m5.value_counts().to_dict(),
          "2σより外", int((trend.outside_h1_2s == "○").sum()))
    print("絵の母数", len(pool), "絵", len(got), got.side.value_counts().to_dict())


# ---------------------------------------------------------------- 絵

def read():
    t = pd.read_csv(TABLES / "r17_entries.csv", comment="#", parse_dates=["signal_utc", "entry_utc"])
    return pd.read_csv(TABLES / "r17_pics.csv", comment="#").merge(t, on="row")


def leave(m1, it, sg):
    """入ってから 6 時間で損切りか利確 b に先に触れた所。どちらも無ければ 6 時間の最後の値。表には残さない。"""
    p = "b" if sg > 0 else "a"
    worst, best = (m1["bl"], m1["bh"]) if sg > 0 else (m1["ah"], m1["al"])
    o, t = m1[p + "o"], m1["t"]
    i0 = int(np.searchsorted(t, np.datetime64(it.entry_utc)))
    i1 = int(np.searchsorted(t, np.datetime64(it.entry_utc + 6 * H)))
    for i in range(i0, i1):
        if sg * (o[i] - it.stop) <= 0 or sg * (o[i] - it.target_b) >= 0:
            return t[i], o[i]
        if sg * (worst[i] - it.stop) <= 0:
            return t[i], it.stop
        if sg * (best[i] - it.target_b) >= 0:
            return t[i], it.target_b
        if i + 1 < i1 and t[i + 1] - t[i] >= exits.GAP:
            return t[i], m1[p + "c"][i]
    return (t[i1 - 1], m1[p + "c"][i1 - 1]) if i1 > i0 else None


STYLE = dict(stop=("#d00000", 2.2), a=("#008000", 2.2), b=("#008000", 1.1), c=("#7b1fa2", 1.3))


def panel(D, ax, lines, ohlc, at, it, sg, total):
    xs = np.arange(len(lines["sma"]))
    for name, style in (("u3", ":"), ("l3", ":"), ("u2", "-"), ("l2", "-")):
        ax.plot(xs, lines[name], color=D.NAVY, lw=1.3, ls=style, zorder=2)
    for m in (1, -1):
        ax.plot(xs, lines["sma"] + m * lines["sd"], color="#7f8fa6", lw=.9, ls="--", zorder=2)
    ax.plot(xs, lines["sma"], color=D.PINK, lw=1.5, zorder=2)
    D.candles(ax, np.arange(len(ohlc[0])), *ohlc, "#1a9850", "#d73027")
    ax.plot(at, it.entry, "^" if sg > 0 else "v", ms=13, color="gold", mec="black", zorder=8)
    left = max(0, at - max(6, total // 6))
    items = [(it.stop, "stop", "stop"), (it.target_a, "a", "target a (H1 2s)"), (it.target_b, "b", "target b (H1 24 bars)"),
             (it.target_c, "c", "target c (H1 3s)")]
    for val, key, _ in items:
        color, lw = STYLE[key]
        ax.hlines(val, left, total + .5, colors=color, lw=lw, ls=":", zorder=6)
    values = [v for v, _, _ in items] + [it.entry]
    lo = min(ohlc[2].min(), np.nanmin(lines["l2"]), *values)
    hi = max(ohlc[1].max(), np.nanmax(lines["u2"]), *values)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, total + max(12, total * .2))
    labels = sorted([(v, f"{name} {v:.3f}", STYLE[key][0]) for v, key, name in items] + [(it.entry, f"entry {it.entry:.3f}", "black")])
    step = (hi - lo + 2 * pad) * .065                                          # 札 1 行の高さより広く
    ys = []
    for val, _, _ in labels:
        ys.append(val if not ys else max(val, ys[-1] + step))
    over = max(0, ys[-1] - (hi + pad * .5))
    ys = [v - over for v in ys]
    for i in range(len(ys) - 2, -1, -1):
        ys[i] = min(ys[i], ys[i + 1] - step)
    for (val, text, color), at_y in zip(labels, ys):
        ax.annotate(text, xy=(total + .5, val), xytext=(total + 1.8, at_y), fontsize=9.5, color=color, va="center",
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), zorder=7)


def draw(lo, hi, after=False):
    import draw as D
    plt, Image = D.plt, D.Image
    out = DOCS / ("r17_after" if after else "r17")
    out.mkdir(parents=True, exist_ok=True)
    b, h, x, y, j, jc, v, _, full = prepare()
    for it in read().iloc[lo:hi].itertuples():
        sg, k = 1 if it.side == "buy" else -1, int(it.k)
        jj = int(j[k])
        head = (f"{it.picture}  {it.side.upper()} (follow)  stop {it.stop_pips:.1f}p   a {it.pips_a:.1f}p x{it.rr_a:.1f}   "
                f"b {it.pips_b:.1f}p x{it.rr_b:.1f}   c {it.pips_c:.1f}p x{it.rr_c:.1f}")
        if not picture_gate.check(sg, it.entry, it.stop, it.target_b)[0]:
            head = "SKIP(<2x)  " + head
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, head, fontsize=14, va="center")
        note = "experiment only / no trading.  " + ("AFTER: up to 6h, exit at target b / stop, x = exit" if after else "drawn only up to the entry bar")
        fig.text(.05, .952, note + f"   H1 env={it.env_r14}  trigger={it.trigger}", fontsize=10, color="#8b0000", va="center")
        top = fig.add_axes([.05, .53, .93, .38])
        low = fig.add_axes([.05, .06, .93, .40])
        mark = leave(full, it, sg) if after else None
        end = it.entry_utc + 6 * H
        h0 = jj - 58
        if not after:
            part = np.flatnonzero(j[:k + 1] == jj)
            forming = (b.o.values[part[0]], b.h.values[part].max(), b.l.values[part].min(), b.c.values[k])
            ohlc = [np.r_[h[n].values[h0:jj + 1], f] for n, f in zip("ohlc", forming)]
            lines = {n: np.r_[y[n][h0:jj + 1], v[n][k]] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        else:
            last = int(np.searchsorted(h.t.values, np.datetime64(end))) - 1
            ohlc = [h[n].values[h0:last + 1] for n in "ohlc"]
            lines = {n: y[n][h0:last + 1] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        panel(D, top, lines, ohlc, 59, it, sg, max(60, len(ohlc[0])))
        top.set_title("H1 (60 bars, last = forming)  solid=+-2 sigma  dashed=+-1  dotted=+-3  pink=mid", fontsize=11)
        ticks = [0, 12, 24, 36, 48, 59]
        top.set_xticks(ticks, [f"{h.t.iat[h0 + q] + JST:%m/%d %H:%M}" if h0 + q <= jj else f"{b.t.iat[k].floor('60min') + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        s = k - 35
        z = k + 1 if not after else int(np.searchsorted(b.t.values, np.datetime64(end)))
        ohlc = [b[n].values[s:z] for n in "ohlc"]
        lines = {n: x[n][s:z] for n in ("sma", "sd", "u2", "l2", "u3", "l3")}
        panel(D, low, lines, ohlc, 35.6, it, sg, max(37, z - s))
        li = int(it.low_i) - s                                                 # 押しの端
        if li >= 0:
            low.plot(li, b.l.values[int(it.low_i)] if sg > 0 else b.h.values[int(it.low_i)], "o", ms=13, mfc="none", mec="black", mew=1.6, zorder=9)
        low.set_title("M5 (3h before entry)  pink = M5 mid (21)  circle = end of pullback  (entry = close of signal bar)", fontsize=11)
        ticks = list(range(0, z - s, max(6, (z - s) // 8)))
        low.set_xticks(ticks, [f"{b.t.iat[s + q] + JST:%m/%d %H:%M}" for q in ticks], fontsize=9)
        if not after:
            for ax, at in ((top, 59), (low, 35)):
                ax.axvline(at + 1, color="gray", lw=.8, ls="-.")
        else:
            low.axvline(35.5, color="gray", lw=.8, ls="-.")
            if mark is not None:
                when, price = pd.Timestamp(mark[0]), mark[1]
                qh = int(np.searchsorted(h.t.values, np.datetime64(when), side="right")) - 1 - h0
                qm = int(np.searchsorted(b.t.values, np.datetime64(when), side="right")) - 1 - s
                for ax, q in ((top, qh), (low, qm)):
                    ax.plot(q, price, "x", ms=15, mew=3.5, color="black", zorder=10)
        path = out / f"{it.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        assert path.stat().st_size <= 300_000, (it.picture, path.stat().st_size)
    print("描いた", lo, "〜", min(hi, len(read())), "最大バイト", max(p.stat().st_size for p in out.glob("F*.png")))


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "table":
        table()
        table(ai=True)
    else:
        draw(*map(int, args), after=mode == "after")
