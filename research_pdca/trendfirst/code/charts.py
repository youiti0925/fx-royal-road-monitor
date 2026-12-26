"""30 context charts: every entry the fixed rules produce, plus rejected candidates drawn by seed. + README.md."""
import pickle
import warnings
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.collections import LineCollection, PatchCollection  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402
from matplotlib.transforms import Bbox  # noqa: E402
from lib import *  # noqa: F403
import entries as E  # noqa: E402

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
DOCS = ROOT / "docs" / "research" / "trend_first_charts"
SEED = 20261223
V2 = OUT / "v2"
TYPE = {"P": "押し目買い・戻り売り(P)", "B": "ブレイク後の再テスト(B)", "R": "Dow崩れ後の転換(R)"}
STATE = {1: "上昇", -1: "下降", 0: "転換中"}
REASON = {"target": "利確", "stop": "損切り", "time": "48時間で手仕舞い", "week_end": "週末で手仕舞い", "data_end": "データ末尾"}


def candles(ax, tf, i0, i1):
    if i1 <= i0:
        return
    x = np.arange(i1 - i0)
    o, h, l, c = (a[i0:i1] for a in (tf.o, tf.h, tf.l, tf.c))
    up = c >= o
    col = np.where(up, "#1a9c5b", "#d23b3b")
    ax.add_collection(LineCollection([[(k, l[k]), (k, h[k])] for k in x], colors=col, linewidths=1.1, zorder=2))
    mn = (h.max() - l.min()) * 0.0012
    ax.add_collection(PatchCollection([Rectangle((k - 0.35, min(o[k], c[k])), 0.7, max(abs(c[k] - o[k]), mn)) for k in x],
                                      facecolors=col, edgecolors=col, zorder=3))


def ticks(ax, tf, i0, i1, step, fmt):
    pos = list(range(0, i1 - i0, step))
    ax.set_xticks(pos, [tf.t_open[i0 + k].strftime(fmt) for k in pos], fontsize=12)


class Labels:
    """Text boxes that move away until they overlap neither earlier boxes nor the reserved candles."""

    def __init__(self, fig, ax):
        self.fig, self.ax, self.boxes = fig, ax, []

    def reserve(self, x0, y0, x1, y1):
        a, b = self.ax.transData.transform([(x0, y0), (x1, y1)])
        self.boxes.append(Bbox.from_extents(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))

    def add(self, x, y, text, up, color, size=13, must=True):
        r = self.fig.canvas.get_renderer()
        inside = self.ax.get_window_extent(r)
        sign = 1 if up else -1
        cands = [(dx, sg, 10 + 22 * k) for k in range(14) for sg in (sign, -sign)
                 for dx in ((0, -60, 60, -130, 130, -220, -320) if k else (0,))]
        for n, (dx, sg, dist) in enumerate(cands):
            t = self.ax.annotate(text, (x, y), xytext=(dx, sg * dist), textcoords="offset points", ha="center",
                                 va="bottom" if sg > 0 else "top", fontsize=size, color=color, zorder=11,
                                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=color, lw=0.6, alpha=0.93),
                                 arrowprops=dict(arrowstyle="-", color=color, lw=0.7) if n else None)
            t.update_positions(r)
            t.draw(r)
            e = t.get_bbox_patch().get_window_extent(r).expanded(1.03, 1.08)
            if (not any(e.overlaps(o) for o in self.boxes) and e.y0 >= inside.y0 and e.y1 <= inside.y1
                    and e.x0 >= inside.x0 and e.x1 <= inside.x1):
                self.boxes.append(e)
                return
            t.remove()
        if must:
            raise RuntimeError(f"no free place for label {text}")


def ylimits(lo, hi, extra, pad_lo=0.1, pad_hi=0.1):
    span = hi - lo
    for v in extra:
        if lo - 0.35 * span <= v <= hi + 0.35 * span:
            lo, hi = min(lo, v), max(hi, v)
    span = hi - lo
    return lo - pad_lo * span, hi + pad_hi * span


def right_labels(ax, levels, digits):
    """levels: (price, text, color). Labels in the right margin, spread so that they never overlap."""
    if not levels:
        return
    merged = []
    for v, text, color in levels:
        for k, (w, other, col) in enumerate(merged):
            if abs(v - w) < 10 ** -digits:
                merged[k] = (w, other + " / " + text.split(" ")[0].split("(")[0], col)
                break
        else:
            merged.append((v, text, color))
    levels = merged
    y0, y1 = ax.get_ylim()
    gap = (y1 - y0) * 24 / (ax.get_window_extent().height)
    items = sorted(levels, key=lambda v: v[0])
    pos = []
    for v, _, _ in items:
        q = min(max(v, y0 + gap / 2), y1 - gap / 2)
        pos.append(q if not pos else max(q, pos[-1] + gap))
    over = pos[-1] - (y1 - gap / 2)
    if over > 0:
        pos[-1] -= over
        for k in range(len(pos) - 2, -1, -1):
            pos[k] = min(pos[k], pos[k + 1] - gap)
    tr = ax.get_yaxis_transform()
    for (v, text, color), q in zip(items, pos):
        out = "" if y0 <= v <= y1 else ("  画面外↑" if v > y1 else "  画面外↓")
        ax.annotate(f"{text} {v:.{digits}f}{out}", xy=(1.0, min(max(v, y0), y1)), xycoords=tr, xytext=(1.012, q),
                    textcoords=tr, fontsize=13, color=color, va="center", annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color=color, lw=0.9))


def clusters(cx, p, t, ref):
    """Every confirmed H4/D1 swing high and low within 3 ATR(H4) of ref, merged when closer than 0.25 ATR(H4)."""
    i4, idd = int(cx.i4[t]), int(cx.id[t])
    a = cx.q4.atr[i4]
    lv = [(x.price, "H4", x.kind) for x in cx.q4.confirmed(i4) if x.i >= i4 - 600]
    lv += [(x.price, "D1", x.kind) for x in cx.qd.confirmed(idd) if x.i >= idd - 250]
    lv = sorted(v for v in lv if abs(v[0] - ref) <= 3 * a)
    groups = []
    for v in lv:
        if groups and v[0] - groups[-1][0][0] <= 0.25 * a:
            groups[-1].append(v)
        else:
            groups.append([v])
    out = []
    for g in groups:
        price = min(g, key=lambda v: abs(v[0] - ref))[0]
        tfs = "D1" if any(v[1] == "D1" for v in g) else "H4"
        kinds = {v[2] for v in g}
        name = tfs + ("高値" if kinds == {"H"} else "安値" if kinds == {"L"} else "高安") + (f"×{len(g)}" if len(g) > 1 else "")
        out.append((price, name, "#6d4c41" if tfs == "D1" else "#757575"))
    return out


def draw_levels(ax, levels, wall):
    for v, name, col in levels:
        ax.axhline(v, color=col, lw=1.6 if name.startswith("D1") else 1.0, ls="-", alpha=0.75, zorder=1.4)
    if wall is not None:
        ax.axhline(wall, color="#e65100", lw=3.0, alpha=0.8, zorder=1.45)


def higher_panel(fig, ax, p, tf, q, i_last, nbars, title, pip, levels, wall, dg, sma=True):
    """D1 or H4 panel. Bars across a data gap are drawn with a visible break; swings are never joined over it."""
    j0 = max(0, i_last + 1 - nbars)
    n = i_last + 1 - j0
    candles(ax, tf, j0, i_last + 1)
    seg = q.seg[j0:i_last + 1]
    if sma:
        ax.plot(np.arange(n), q.sma[j0:i_last + 1], color="#f9a825", lw=1.8, zorder=3.5)
    piv = [x for x in q.confirmed(i_last) if x.i >= j0]
    for s in np.unique(seg):
        part = sorted([x for x in piv if x.seg == s], key=lambda x: x.i)
        ax.plot([x.i - j0 for x in part], [x.price for x in part], color="#222222", lw=1.6, zorder=4)
    cur = [x for x in q.current(i_last, 40)]
    lo, hi = tf.l[j0:i_last + 1].min(), tf.h[j0:i_last + 1].max()
    lo, hi = ylimits(lo, hi, [v for v, _, _ in levels] + ([] if wall is None else [wall]), 0.08, 0.24)
    ax.set_ylim(lo, hi)
    ax.set_xlim(-2, n + 2)
    draw_levels(ax, levels, wall)
    ticks(ax, tf, j0, i_last + 1, max(1, nbars // 9), "%y/%m/%d")
    ax.yaxis.set_major_formatter(plt.FormatStrFormatter(f"%.{dg}f"))
    ax.tick_params(axis="y", labelsize=12)
    ax.grid(alpha=0.2)
    ax.set_title(title, fontsize=15, loc="left")
    fig.canvas.draw()
    lab = Labels(fig, ax)
    lab.reserve(-2, hi - (hi - lo) * 0.14, n * 0.42, hi)  # the trend headline
    for k in np.flatnonzero(seg[1:] != seg[:-1]) + 1:
        ax.axvspan(k - 0.9, k - 0.1, color="#000000", alpha=0.85, zorder=5)
        a, b = tf.t_close[j0 + k - 1], tf.t_open[j0 + k]
        lab.add(k - 0.5, lo + (hi - lo) * 0.1, f"データ欠落 {a:%m/%d}〜{b:%m/%d}(波はつながない)", True, "#000000", 12)
    if cur:
        last = max(cur, key=lambda x: x.i)
        c = tf.c[i_last]
        size = (c - last.price) / pip
        atr = q.atr[i_last]
        ax.plot([last.i - j0, n - 1], [last.price, c], color="#d81b60", lw=1.8, ls=":", zorder=4.5)
        lab.add((last.i - j0 + n - 1) / 2, (last.price + c) / 2,
                f"未確定の波 {size:+.0f}pips ({abs(c - last.price) / atr:.1f}ATR)", size < 0, "#d81b60", 12)
    ordered = sorted(cur, key=lambda x: x.i)
    shown = []
    for k, x in enumerate(ordered):
        prev = [y for y in ordered[:k] if y.kind == x.kind]
        if x.i < j0 + 1 or not prev or ordered[k - 1].kind == x.kind:
            continue
        shown.append((x, x.price > prev[-1].price))
    for x, rise in shown[-8:]:
        name = ("高値" if x.kind == "H" else "安値") + ("切上げ" if rise else "切下げ")
        ax.plot(x.i - j0, x.price, "o", color="#111111", ms=5, zorder=5)
        lab.add(x.i - j0, x.price, name, x.kind == "H", "#1b5e20" if rise else "#b71c1c", 11, must=False)
    right_labels(ax, levels + ([] if wall is None else [(wall, "最寄りの壁", "#e65100")]), dg)
    return j0


def headline(ax, text, color):
    ax.text(0.006, 0.965, text, transform=ax.transAxes, fontsize=26, color=color, va="top",
            bbox=dict(fc="white", ec=color, lw=2.2), zorder=12)


def fp(v):
    return "±0.0" if abs(v) < 0.05 else f"{v:+.1f}"


def draw(p, cx, sg, rows, num, path):
    """sg: signal dict. rows: {"1R": trade, "WALL": trade} for an entry, None for a rejected candidate."""
    typ, d, info, t = sg["type"], int(sg["side"]), sg["info"], int(sg["bar"])
    dg = 3 if p.pip == 0.01 else 5
    T = sg["signal_close"]
    i4, idd = int(cx.i4[t]), int(cx.id[t])
    skip = rows is None
    close = p.h1.c[t]
    entry = close if skip else rows["1R"].entry
    stop = sg["stop"]
    wall = info["wall"]
    target = sg["tph"]
    risk = abs(entry - stop)
    levels = clusters(cx, p, t, entry)
    buy = d > 0
    fig = plt.figure(figsize=(20, 22), dpi=100)
    ad = fig.add_axes([0.045, 0.675, 0.775, 0.275])
    a4 = fig.add_axes([0.045, 0.355, 0.775, 0.285])
    a1 = fig.add_axes([0.045, 0.028, 0.775, 0.29])
    col = {1: "#1a9c5b", -1: "#d23b3b", 0: "#616161"}
    j0 = higher_panel(fig, a4, p, p.h4, cx.q4, i4, 150,
                      "H4(4時間足) 150本  黒線=確定した波、桃色点線=未確定、黄線=SMA20  茶=日足の高安 灰=H4の高安 橙太=最寄りの壁",
                      p.pip, levels, wall, dg)
    headline(a4, f"H4: {STATE[int(cx.q4.state[i4])]}", col[int(cx.q4.state[i4])])
    jd = higher_panel(fig, ad, p, p.d1, cx.qd, idd, 160, "D1(日足) 最大160本  紫の帯=下のH4パネルの期間",
                      p.pip, levels, wall, dg, sma=False)
    headline(ad, f"日足: {STATE[int(cx.qd.state[idd])]}", col[int(cx.qd.state[idd])])
    w0 = max(0, int(np.searchsorted(p.d1.tc, np.datetime64(p.h4.t_open[j0], "ns"))) - jd)
    ad.axvspan(w0 - 0.5, idd - jd + 0.5, color="#7e57c2", alpha=0.13, zorder=0)

    # ---- H1 ----
    k0 = max(0, t - 119)
    k1 = min(len(p.h1.c), t + 41)
    end = t + 41 - k0
    xs = t - k0
    candles(a1, p.h1, k0, t + 1 if skip else k1)
    cl = pd.Series(p.h1.c)
    for w, c_ in ((20, "#f9a825"), (75, "#5e35b1")):
        a1.plot(np.arange((t + 1 if skip else k1) - k0), cl.rolling(w).mean().values[k0:t + 1 if skip else k1],
                color=c_, lw=1.5, label=f"SMA{w}", zorder=2.5)
    top_i = t + 1 if skip else k1
    lo, hi = p.h1.l[k0:top_i].min(), p.h1.h[k0:top_i].max()
    lo, hi = min(lo, stop, entry), max(hi, stop, entry)
    lo, hi = ylimits(lo, hi, [target] + ([] if wall is None else [wall]), 0.12, 0.36)
    a1.set_ylim(lo, hi)
    a1.set_xlim(-2, end + 0.5)
    near = [v for v in levels if lo < v[0] < hi]
    draw_levels(a1, near, wall if wall is not None and lo < wall < hi else None)
    key = []
    if typ == "B":
        key.append((info["X"], "ブレイクしたH1" + ("高値" if buy else "安値"), "#00838f"))
    if typ == "R":
        key.append((info["HL"], "割れた押し安値" if d < 0 else "超えた戻り高値", "#8e24aa"))
    else:
        key.append((info["HL"], "押し安値" if buy else "戻り高値", "#8e24aa"))
    for v, _, c_ in key:
        a1.axhline(v, color=c_, lw=1.6, ls="--", zorder=1.6)
    a1.axvspan(xs + 0.5, end + 0.5, color="#bdbdbd", alpha=0.3, zorder=0)
    a1.axvline(xs + 0.5, color="#555555", lw=1.2)
    pips = lambda v: abs(v - entry) / p.pip
    rr = lambda v: abs(v - entry) / risk
    ls = "--" if skip else "-"
    xe = xs + 1
    a1.plot([xe, end], [entry, entry], color="#111111", lw=1.6, ls=ls, zorder=4)
    a1.plot([xe, end], [stop, stop], color="#c62828", lw=2.6, ls=ls, zorder=4)
    a1.plot([xe, end], [target, target], color="#2e7d32", lw=2.6, ls=ls, zorder=4)
    trade_lv = [(entry, "エントリー(仮)" if skip else "エントリー", "#111111"),
                (stop, f"損切り {pips(stop):.0f}pips", "#c62828"),
                (target, f"利確 {pips(target):.0f}pips ({rr(target):.1f}R)", "#2e7d32")]
    if not skip:
        one = entry + d * risk
        a1.plot([xe, end], [one, one], color="#2e7d32", lw=1.4, ls=":", zorder=4)
        trade_lv.append((one, "1R(比較用)", "#558b2f"))
    a1.yaxis.set_major_formatter(plt.FormatStrFormatter(f"%.{dg}f"))
    a1.tick_params(axis="y", labelsize=12)
    ticks(a1, p.h1, k0, k1, 16, "%m/%d %H時")
    a1.grid(alpha=0.2)
    a1.set_title("H1(1時間足) 前120本+後40本(灰色=エントリー時点では不明)  △▽=H1の波(左右5本・1ATR以上)  "
                 "×=決済(壁で利確)  ◆=決済(1R比較)", fontsize=15, loc="left")
    leg = a1.legend(loc="lower left", fontsize=11)

    wall_text = "壁なし(高値・安値の更新圏)。利確は2R" if wall is None else \
        f"最寄りの反対側の壁: {wall:.{dg}f} ({info['wall_tag']}) まで {pips(wall):.0f}pips = {rr(wall):.1f}R"
    a_h4 = cx.q4.atr[i4]
    hi_i = info.get("top_i")
    pb = ""
    if typ != "R" and hi_i is not None:
        m = cx.m1h[d]
        lv = cx.leg(t, d)
        height = m.h[hi_i] - d * lv[0].price
        depth = m.h[hi_i] - m.l[hi_i + 1:t + 1].min()
        pb = f"\n押し(戻り)の深さ: {depth / p.pip:.0f}pips = 直近の波の{depth / height * 100:.0f}% / {depth / a_h4:.1f}ATR(H4)"
    ext = d * (close - cx.q4.sma[i4]) / a_h4
    info_text = wall_text + pb + f"\nSMA20(H4)からの伸び: {ext:+.1f}ATR"
    if skip:
        box = f"見送り(エントリーしない)\n理由: {sg['why']}\n" + info_text
    else:
        res = []
        for key_, nm in (("WALL", "壁で利確"), ("1R", "1R比較")):
            q = rows.get(key_)
            if q is None:
                res.append(f"{nm}: 約定時の値幅不足で対象外")
                continue
            res.append(f"{nm}: {REASON[q.exit_reason]} {fp(q.pips)}pips ({q.R:+.2f}R)")
        box = "結果(後から分かること)  " + " / ".join(res) + "\n" + info_text
    fig.canvas.draw()
    a1.text(0.004, 0.982, box, transform=a1.transAxes, va="top", fontsize=13, zorder=12,
            bbox=dict(fc="#ffebee" if skip else "#fffde7", ec="#555555"))
    fig.canvas.draw()
    lab = Labels(fig, a1)
    lab.boxes += [a1.texts[-1].get_bbox_patch().get_window_extent(), leg.get_window_extent()]
    for i in range(max(k0, t - 9), t + 1):  # labels never cover the last 10 candles before the entry
        lab.reserve(i - k0 - 0.5, p.h1.l[i], i - k0 + 0.5, p.h1.h[i])
    for x in cx.sw:
        if k0 <= x.i and x.conf <= t:
            a1.plot(x.i - k0, x.price + (1 if x.kind == "H" else -1) * (hi - lo) * 0.018,
                    "v" if x.kind == "H" else "^", color="#455a64", ms=6, zorder=5)
    if not skip:
        for key_, mk, c_, ms in (("WALL", "X", "#111111", 14), ("1R", "D", "#666666", 8)):
            q = rows.get(key_)
            if q is not None:
                xx = int(p.h1.t_open.searchsorted(q.exit_time, "right")) - 1 - k0
                if xx < end:
                    a1.plot(xx, q.exit_price, mk, color=c_, ms=ms, mec="white", zorder=7)
    a1.plot(xs + 0.5, entry, ">" , color="#1565c0" if buy else "#ad1457", ms=13, mec="black", zorder=10)
    name = ("買い" if buy else "売り") + ("候補(見送り)" if skip else "エントリー")
    lab.add(xs + 0.5, entry, name, not buy, "#1565c0" if buy else "#ad1457", 15)

    def mark(i, text, low):
        x = i - k0
        if x < 0:
            return
        y = p.h1.l[i] if low else p.h1.h[i]
        a1.plot(x, y, "o", ms=10, mfc="none", mec="#0d47a1", mew=1.8, zorder=6)
        lab.add(x, y, text, not low, "#0d47a1", 12)
    if typ == "P":
        mark(info["pb_i"], "押し目の底" if buy else "戻りの天井", buy)
        mark(info["hl_i"], "H1安値切り上げ" if buy else "H1高値切り下げ", buy)
        mark(info["top_i"], "押す前の高値" if buy else "戻る前の安値", not buy)
    elif typ == "B":
        mark(info["x_i"], "H1高値" if buy else "H1安値", not buy)
        mark(info["break_i"], "0.3ATR超でブレイク", not buy)
        mark(info["rt_i"], "再テスト(触れて戻して引け)", buy)
    else:
        mark(info["rt_i"], "割れた水準への戻りが失敗", buy)
        bk = int(p.h1.t_open.searchsorted(info["break_t"])) - 1
        if bk >= k0:
            a1.axvline(bk - k0, color="#8e24aa", lw=1.3, ls=":")
            lab.add(bk - k0, lo + (hi - lo) * 0.09, "H4が0.5ATR超で割れた/超えた足", True, "#8e24aa", 12)
    right_labels(a1, trade_lv + key + near, dg)
    fig.suptitle(f"No.{num:02d}  {'【見送り】' if skip else ''}{TYPE[typ]}  {p.pair}  {'買い' if buy else '売り'}  "
                 f"シグナル確定 {T:%Y-%m-%d %H:%M} UTC", fontsize=24, x=0.045, ha="left", y=0.978)
    fig.savefig(path)
    plt.close(fig)


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    res = {p: pickle.load(open(V2 / f"p2_{p}.pkl", "rb")) for p in PAIRS}
    tr = pd.concat([res[p]["trades"] for p in PAIRS if len(res[p]["trades"])], ignore_index=True)
    one = tr[tr.tg == "1R"].sort_values(["type", "signal_close", "pair"])
    one = one.assign(k=one["type"].map({"P": 0, "B": 1, "R": 2})).sort_values(["k", "signal_close", "pair"]).reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    items = []  # (type, pair, signal_close, side, rejected signal or None)
    for typ, cap in (("P", 14), ("B", 14), ("R", 14)):
        g = one[one.type == typ]
        if len(g) > cap:
            g = g.iloc[np.sort(rng.choice(len(g), cap, replace=False))]
        items += [(r.type, r.pair, r.signal_close, r.side, None) for r in g.itertuples(index=False)]
    n_entry = len(items)
    rej = [(s["type"], pr, s["signal_close"], s["side"], s) for pr in PAIRS for s in res[pr]["rejects"]]
    need = 30 - n_entry
    counts = {"P": need - 2 * (need // 3), "B": need // 3, "R": need // 3}
    n_rej = {k: sum(x[0] == k for x in rej) for k in counts}
    for typ, n in counts.items():
        g = sorted([x for x in rej if x[0] == typ], key=lambda x: (x[2], x[1]))
        items += [g[i] for i in np.sort(rng.choice(len(g), n, replace=False))]
    for old in DOCS.glob("*.png"):
        old.unlink()
    pairs, rows = {}, []
    for num, (typ, pr, sc, side, sg) in enumerate(items, 1):
        if pr not in pairs:
            p = Pair(pr)
            cx = E.Ctx(p)
            sigs = E.pullback(cx) + E.break_retest(cx) + E.reversal(cx)[0]
            pairs[pr] = (p, cx, {(s["type"], s["signal_close"], s["side"]): s for s in sigs})
        p, cx, sigs = pairs[pr]
        both = None
        if sg is None:
            m = tr[(tr.pair == pr) & (tr.type == typ) & (tr.signal_close == sc) & (tr.side == side)]
            both = {tg: g.iloc[0] for tg, g in m.groupby("tg")}
        s = sg or sigs[(typ, sc, side)]
        name = f"{num:02d}_{'skip_' if sg else ''}{typ}_{pr}_{sc:%Y%m%d_%H}.png"
        with warnings.catch_warnings():
            warnings.filterwarnings("error", message=".*[Gg]lyph.*")
            draw(p, cx, s, both, num, DOCS / name)
        side_nm = "買い" if side > 0 else "売り"
        stop_pips = abs((both["1R"].entry if both else p.h1.c[s["bar"]]) - s["stop"]) / p.pip
        if both:
            w = both.get("WALL")
            out = ["エントリー", "-" if w is None else f"{w.R:+.2f}R", f"{both['1R'].R:+.2f}R"]
        else:
            out = [f"見送り: {s['why']}", "-", "-"]
        rows.append([num, typ, pr, side_nm, f"{sc:%Y-%m-%d %H:%M}", f"{stop_pips:.0f}", *out, f"[{name}]({name})"])
        print(name, flush=True)

    def summary(tg):
        x = tr[tr.tg == tg]
        parts = [f"{k} {len(g)}件 {g.R.mean():+.3f}R" for k, g in x.groupby("type")]
        return "、".join(parts) + f"、合計 {len(x)}件 {x.R.mean():+.3f}R(勝ち {(x.pips > 0).sum()})"

    n_tot = {k: int((one.type == k).sum()) for k in "PBR"}
    txt = f"""# トレンドを先に読むエントリー: チャート30枚(修正版)

王道の順番(上位足の波でトレンドを決める → その方向だけ、見られている水平線で入る)を機械的な定義にしたもののサンプルです。
前の版への指摘を受けて描き方と定義の両方を直し、数字を出し直しました。

**結論: 成績はプラスではありません。しかも件数が少なすぎて、良し悪しを統計的に判断できません。**
2022〜2026年の5通貨ペアで、定義を全部満たしたエントリーは {len(one)} 件だけでした(P {n_tot['P']}、B {n_tot['B']}、R {n_tot['R']})。

- 壁(次の高値・安値)で利確: {summary('WALL')}
- 1R利確(比較用): {summary('1R')}

## 30枚の内訳
- No.01〜{n_entry:02d}: **定義を満たしたエントリーの全部**(結果で選んでいない)。
- No.{n_entry + 1:02d}〜30: **見送った候補**(形はできたが条件で弾いたもの)から乱数の種 {SEED} で抽出。
  見送り候補の総数は P {n_rej['P']}、B {n_rej['B']}、R {n_rej['R']}。結果は載せていません。

## 定義(今回変えたところは【変更】)
- **データ欠落**【変更】: 週末より長い欠落(80時間超)をまたいで波を作らない。区間ごとに計算し直す。
- **トレンド**【変更】: H4の確定した波(ATR3倍)で高値も安値も**3点連続**で切り上げ(下げ)、終値がH4直近150本の値幅の中央より上(下)、
  **日足も同じ向き**(日足はATR1.5倍の波で高値・安値2点ずつ)。満たさなければレンジ扱いでP・Bは取らない。
- **H1の波**【変更】: 左右5本の中で一番高い(安い)足で、振れ幅がATR(H1)以上のものだけ。
- **押しの深さ**【変更】: 直近のH4の波の38%以上、または1ATR(H4)以上の押し(戻り)がないと入らない。
- **伸びすぎ**【変更】: SMA20(H4)から2ATR(H4)超、離れていたら入らない。金曜12時(UTC)以降は入らない。
- **P 押し目買い/戻り売り**: 抜けた高値かSMA20(H4)まで押し、押し安値は割らず、H1で安値切り上げ(上の定義の波)の後、前の足の高値を終値で超える。
- **B ブレイク後の再テスト**【変更】: H1の波の高値を終値で0.3ATR超抜け、2〜12本後の**別の足**が0.1ATR以内まで触れて、水準より上で引ける。
- **R 転換**【変更】: 3本以上の波で続き、日足60本の端に届いたトレンドの押し安値を、H4終値が0.5ATR超割り、次の2本も戻らない。
  その後、割れた水準への最初の戻りが失敗した足で売る(買いは逆)。日足がまだ旧トレンド方向なら入らない。
- **損切り**【変更】: H1の実際の波・押し目の底・割れた水準の外側 − 0.3ATR。最低でも1ATR(H1)かつ15pips。
- **利確**【変更】: 最寄りの反対側のH4/日足の高値(安値)、または直近の波の端の0.1ATR手前。壁がなければ2R。
  壁まで1.5R未満なら見送る。比較用に1R利確も計算。48時間か週末で手仕舞い。

## チャートの見方
- 上段=日足(紫の帯がH4の期間)、中段=H4、下段=H1(灰色はエントリー時点では不明)。
- 茶線=日足の高安、灰線=H4の高安(エントリー価格から3ATR以内。0.25ATR以内は1本にまとめて×本数)。橙の太線=最寄りの壁。
- 黒線の切れ目はデータ欠落。桃色点線は未確定の波(大きさを表示)。

## 正直な限界
- 条件を全部かけると件数が激減します。特にB({n_tot['B']}件)とR({n_tot['R']}件)は、何かを言える数ではありません。
- 定義は指摘(見た目の欠陥)を元に直したもので、同じデータで作り直した2回目です。新しいデータでの確認はしていません。
- 「壁」に数えるのは、買いなら上にある**高値**(と直近の波の端)、売りなら下にある**安値**だけです。
  役割が入れ替わる線(売りの下にある昔の高値など)は描いていますが、見送り判定には入れていません(例: No.18、No.19)。
- 「38%以上**または**1ATR以上」なので、割合としては浅い戻りでも入ります(例: No.08は直近の波の26%)。
- 2022年前半のチャートは、データの始まりが近いため日足の本数が少なめです。
- 斜め線や価格帯(ゾーン)は使っていません。
- 参考: 壁利確版の合計は、同条件の乱数エントリー500通りの下から約2%の位置でした(件数20なので強い結論にはできません)。

## 一覧
""" + md(["No", "型", "通貨", "方向", "シグナル(UTC)", "損切り幅pips", "区分", "壁で利確", "1R比較", "画像"], rows)
    (DOCS / "README.md").write_text(txt)
    print(n_entry, n_tot, n_rej, summary("WALL"), summary("1R"))


if __name__ == "__main__":
    main()
