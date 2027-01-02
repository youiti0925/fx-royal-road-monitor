"""round40 の絵(① 4時間足と線 / ② 形 / ③ 入る所)。描き方は code_round33/draw33.py と同じ。どの絵も判断の足まで。
新しい入り方ごとに、種を固定したくじで12(12より少なければ全部)。python draw40.py。成績は計算しない。"""
import io

import lib40 as B
from lib40 import F, np, pd
import gen40 as N
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
from common import mirror, pivot_flags

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
PNG = B.OUT / "pictures"
BLUE, RED, GREEN, BLACK, BAND, PURPLE = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33", "#7b1fa2"
FS, DPI, SEED, PICKS = 25, 100, 40, 12
K = None


def upto(i, tf):
    """判断の5分足 i の時点の上の足(右端はできかけ)。戻り値: 足, 閉じた本数。"""
    base = K.bars["E"]
    n = int(np.searchsorted(K.bars[tf].end.values, base.end.values[i], side="right"))
    d = K.bars[tf].iloc[:n]
    part = base.iloc[int(np.searchsorted(base.t.values, d.end.values[-1])):i + 1]
    d = d[["t", "o", "h", "l", "c"]]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    return d.astype({k: float for k in "ohlc"}).reset_index(drop=True), n


def frame(title, d):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=DPI)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.02)
    fig.suptitle(title, fontsize=30, y=0.975)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)
    return fig, ax


def extent(fig, t):
    r = fig.canvas.get_renderer()
    t.draw(r)
    return (t.get_bbox_patch() or t).get_window_extent(r)


def line_points(ax, xs, ys, n=300):
    pts = ax.transData.transform(np.c_[xs, ys])
    return np.vstack([a + (b - a) * np.linspace(0, 1, n)[:, None] for a, b in zip(pts[:-1], pts[1:])])


def candle_boxes(ax, d):
    x = np.arange(len(d))
    return np.c_[ax.transData.transform(np.c_[x - 0.4, d.l.values]), ax.transData.transform(np.c_[x + 0.4, d.h.values])]


def place(fig, ax, text, xy, color, taken, keep, candles, first=()):
    """点の近くで、他の字・太い線・足にかからない所に字を置き、短い矢印を引く。"""
    fig.canvas.draw()
    cands = list(first) + [(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
                           for r in (45, 65, 90, 120, 160, 210) for a in (0, 180, 90, -90, 35, 145, -35, -145, 60, 120, -60, -120)]
    inside = ax.get_window_extent()
    best = None
    for dx, dy in cands:
        t = ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", fontsize=FS, ha="center", va="center",
                        color=color, zorder=12, bbox=dict(fc="white", ec=color, lw=2, pad=0.15, boxstyle="square"),
                        arrowprops=dict(arrowstyle="->", color=color, lw=2.2, shrinkA=0, shrinkB=7))
        bb = extent(fig, t)
        out = bb.x0 < inside.x0 + 3 or bb.x1 > inside.x1 - 3 or bb.y0 < inside.y0 + 3 or bb.y1 > inside.y1 - 3
        on_line = int(((keep[:, 0] > bb.x0 - 4) & (keep[:, 0] < bb.x1 + 4) & (keep[:, 1] > bb.y0 - 4) & (keep[:, 1] < bb.y1 + 4)).sum())
        hit = int(((candles[:, 0] < bb.x1) & (candles[:, 2] > bb.x0) & (candles[:, 1] < bb.y1) & (candles[:, 3] > bb.y0)).sum())
        score = (1e9 if out else 0) + 1e6 * sum(bb.overlaps(o) for o in taken) + 1e3 * on_line + hit
        if best is None or score < best[0]:
            if best:
                best[1].remove()
            best = (score, t, bb)
        else:
            t.remove()
        if score == 0:
            break
    assert best[0] < 1e3, ("字を置けない", text, best[0])
    taken.append(best[2])
    return best[1]


def finish(fig, ax, d, path, when, keep, levels, log):
    """点検: 字の重なり・はみ出し・太い線、判断の足より右に線が無いか、描いた足が判断より前の1分足と一致するか。"""
    fig.canvas.draw()
    texts = [t for t in ax.texts] + [fig._suptitle]
    boxes = [extent(fig, t) for t in texts]
    for i, a in enumerate(boxes):
        assert a.x0 >= 0 and a.y0 >= 0 and a.x1 <= fig.bbox.x1 and a.y1 <= fig.bbox.y1, ("はみ出し", path.name, texts[i].get_text())
        for j in range(i + 1, len(boxes)):
            assert not a.overlaps(boxes[j]), ("字の重なり", path.name, texts[i].get_text(), texts[j].get_text())
        if texts[i] is not fig._suptitle and len(keep):
            assert not ((keep[:, 0] > a.x0) & (keep[:, 0] < a.x1) & (keep[:, 1] > a.y0) & (keep[:, 1] < a.y1)).any(), ("字が線にかかる", path.name, texts[i].get_text())
    last = len(d) - 1
    for ln in ax.lines:
        x, y = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
        if ln.get_gid() != "label" and len(x) and x.max() > last + 1e-9:
            assert np.ptp(y) < 1e-9 and any(abs(y[0] - v) < 1e-9 for v in levels), ("判断の足より右に線", path.name, x.max(), last)
    M1 = K.bars["M1"]
    T = M1.t.values
    seg = ax.collections[0].get_segments()
    body = list(ax.containers[0])
    assert len(seg) == len(body) == len(d)
    stop = int(np.searchsorted(T, np.datetime64(when)))
    a = np.searchsorted(T[:stop], d.t.values)
    assert (np.diff(a) > 0).all() and a[-1] < stop, path
    assert np.allclose(np.maximum.reduceat(M1.h.values[:stop], a), [s[1][1] for s in seg]), path
    assert np.allclose(np.minimum.reduceat(M1.l.values[:stop], a), [s[0][1] for s in seg]), path
    o, c = M1.o.values[a], M1.c.values[np.r_[a[1:], stop] - 1]
    bot = np.array([p.get_y() for p in body])
    assert np.allclose(bot, np.minimum(o, c)) and np.allclose(bot + [p.get_height() for p in body], np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.001)), path
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(48, dither=Image.Dither.NONE).convert("RGB").save(path, "WEBP", lossless=True, method=6)
    log.append(dict(file=path.name, decision_utc=str(when), candles=len(d), last_minute_utc=str(pd.Timestamp(T[stop - 1])),
                    bar_after_decision=bool(T[stop - 1] >= np.datetime64(when))))


def spread_y(want, gap, lo, hi):
    order = np.argsort(want)
    ys = np.clip(np.array(want, float)[order], lo, hi)
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    ys -= max(0, ys[-1] - hi)
    out = np.empty(len(ys))
    out[order] = ys
    return out


def has_line(r):
    return "z_lo" in r._fields and r.z_lo == r.z_lo


def band(ax, r, x0, x1):
    """昔の線(横)。実際の値段。"""
    y = (r.z_lo + r.z_hi) / 2
    ax.plot([x0, x1], [y, y], color=PURPLE, lw=4, zorder=5)
    return y


def wave_picture(r, path, when, log):
    d, closed = upto(int(r.i), "H4")
    i0, i1 = int(r.wave_start_h4), int(r.wave_end_h4)
    line = has_line(r)
    first = max(0, min([len(d) - 90, i0 - 8] + ([int(r.z_a) - 4] if line else [])))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    long, use_zone = r.side == "long", r.type in ("T0", "T2", "T4")
    if r.type != "T6":
        assert 0 <= x0 < x1 <= last and abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002 and abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002
        assert abs((d.h.iloc[x0:].max() if long else d.l.iloc[x0:].min()) - r.wave_end) < 0.002, "端が一番端でない"
    fig, ax = frame("① 4時間足の波" + ("と昔の線" if line else ""), d)
    lo, hi = d.l.min(), d.h.max()
    if use_zone:
        zone = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in F.ZONE)
        ax.axhspan(*zone, color=BAND, alpha=0.30, lw=0, zorder=1)
        lo, hi = min(lo, zone[0]), max(hi, zone[1])
    keep, pts = np.zeros((0, 2)), []
    if r.type != "T6":
        ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=7, zorder=5, solid_capstyle="round")
        ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=13, zorder=6)
        pts.append(([x0, x1], [r.wave_start, r.wave_end]))
    if line:
        y = band(ax, r, int(r.z_a) - first, last)
        cols = (d.h if long else d.l)
        ab = [int(r.z_a) - first, int(r.z_b) - first]
        ax.plot(ab, [cols.iloc[q] for q in ab], "o", color=PURPLE, ms=12, mec="white", mew=2, zorder=6)
        pts.append(([int(r.z_a) - first, last], [y, y]))
    ax.plot([last], [r.entry], "o", color=BLACK, ms=13, mec="white", mew=2, zorder=7)
    pad = (hi - lo) * 0.16
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-len(d) * 0.08, last + len(d) * 0.32)
    fig.canvas.draw()
    keep = np.vstack([line_points(ax, *p) for p in pts])
    boxes, taken = candle_boxes(ax, d), []
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(75, 0), (75, 40), (75, -40)])
    if r.type != "T6":
        place(fig, ax, "始まり", (x0, r.wave_start), BLUE, taken, keep, boxes)
        place(fig, ax, "端", (x1, r.wave_end), BLUE, taken, keep, boxes)
    if line:
        place(fig, ax, "昔の線", (int(r.z_a) - first + (last - int(r.z_a) + first) * 0.4, y), PURPLE, taken, keep, boxes)
    finish(fig, ax, d, path, when, keep, [], log)


def turns(r, m5):
    """型の角。big_wave/code/charts.py と同じ。"""
    s = 1 if r.side == "long" else -1
    m = m5 if s > 0 else mirror(m5)
    highs = np.nonzero(pivot_flags(m.h.values, m.l.values, F.PIVOT)[0])[0]
    p1, a, p2, brk, nb = int(r.test1_i), int(r.anchor_i), int(r.low2_i), int(r.brk_i), int(r.neck_i)
    tests = [p1, p2] if r.form == "double" else [p1, a, p2]
    out, found = [], []
    for x, y in zip(tests[:-1], tests[1:]):
        out.append((x, "test"))
        mid = highs[(highs > x) & (highs < y) & (highs <= brk - F.PIVOT)]
        if len(mid):
            j = int(mid[np.argmax(m.h.values[mid])])
            found.append(j)
            out.append((j, "high"))
    out.append((p2, "test"))
    assert nb in found and abs(s * r.neck - m.h.values[nb]) < 0.002, "ネックが合わない"
    price = lambda i, kind: (m5.l if (kind == "test") == (s > 0) else m5.h).iat[i]
    return [(i, float(price(i, kind)), kind) for i, kind in out]


def shape_picture(r, path, when, log):
    t, up = int(r.i), 1 if r.side == "long" else -1
    if r.type == "T5":
        return slant_picture(r, path, when, log)
    m5 = K.bars["E"]
    pts, lines, dots, words = [], [], [], []
    if r.type in ("T1", "T2") and r.kind in ("A", "B"):
        title, p = "② 形(5分足)", turns(r, m5.iloc[:t + 1])
        first = max(0, min(p[0][0] - 10, t - 45))
        brk = int(r.brk_i)
        xs = [i - first for i, _, _ in p] + ([brk - first] if brk < t else []) + [t - first]
        ys = [v for _, v, _ in p] + ([float(m5.c.iat[brk])] if brk < t else []) + [r.entry]
        lines = [(xs, ys, BLUE, 5), ([max(0, xs[0] - 3), t - first], [r.neck, r.neck], BLACK, 3.5)]
        dots = [(i - first, v, BLUE) for i, v, kind in p if kind == "test"]
        words = [("ネック", (max(0, xs[0] - 3) + 2, r.neck), BLACK)]
    elif r.type in ("T1", "T2"):
        title, s, b, c1, brk = "② 形と線(5分足)", int(r.s), int(r.b), int(r.c1), int(r.brk_i)
        first = max(0, min(t - 60, s - max(8, (t - s) // 3)))
        lines = [([s - first, brk - first], [r.up0, r.up1], BLUE, 4), ([c1 - first, brk - first], [r.lo0, r.lo1], BLACK, 4)]
        for col, ids, c in (("h" if up > 0 else "l", r.tu, BLUE), ("l" if up > 0 else "h", r.tl, BLACK)):
            dots += [(int(v) - first, float(m5[col].iat[int(v)]), c) for v in str(ids).split(";")]
        words = [("抜けた線", (s - first + (brk - s) * 0.4, r.up0 + (r.up1 - r.up0) * 0.4), BLUE)]
    elif r.type in ("T3", "T4"):
        title = "② 反転の足(5分足)"
        first = max(0, min(int(r.low_i), int(r.rev_i)) - 50)
        u = int(r.rev_i)
        dots = [(u - first, float((m5.l if up > 0 else m5.h).iat[u]), BLUE)]
        words = [("反転", (u - first, float((m5.l if up > 0 else m5.h).iat[u])), BLUE)]
    else:
        title = "② ためて抜け(5分足)"
        first = max(0, int(r.brk_i) - 60)
        for col, ids, c in (("h" if up > 0 else "l", r.push, PURPLE), ("l" if up > 0 else "h", r.rise, BLUE)):
            dots += [(int(v) - first, float(m5[col].iat[int(v)]), c) for v in str(ids).split(";")]
        q = [x for x in dots if x[2] == BLUE]
        lines = [([a[0] for a in q], [a[1] for a in q], BLUE, 4)]
    d = m5.iloc[first:t + 1][["t", "o", "h", "l", "c"]].astype({k: float for k in "ohlc"}).reset_index(drop=True)
    last = len(d) - 1
    if has_line(r):
        lines.append(([0, last], [(r.z_lo + r.z_hi) / 2] * 2, PURPLE, 4))
        words.append(("昔の線", (last * 0.25, (r.z_lo + r.z_hi) / 2), PURPLE))
    compose(r, title, d, lines, dots, words, path, when, log)


def compose(r, title, d, lines, dots, words, path, when, log):
    last, up = len(d) - 1, 1 if r.side == "long" else -1
    assert abs(d.c.iat[last] - r.entry) < 0.002
    fig, ax = frame(title, d)
    for xs, ys, col, lw in lines:
        ax.plot(xs, ys, color=col, lw=lw, zorder=5, solid_capstyle="round", solid_joinstyle="round")
    for x, y, col in dots:
        ax.plot([x], [y], "o", color=col, ms=12, mec="white", mew=2, zorder=6)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=13, mec="white", mew=2, zorder=8)
    allv = [v for _, ys, _, _ in lines for v in ys]
    lo, hi = min([d.l.min()] + allv), max([d.h.max()] + allv)
    pad = (hi - lo) * 0.24
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-2, last + len(d) * 0.34)
    fig.canvas.draw()
    keep = np.vstack([line_points(ax, xs, ys) for xs, ys, _, _ in lines])
    boxes, taken = candle_boxes(ax, d), []
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(60, 50 * up), (65, 0), (40, 85 * up)])
    for w, xy, col in words:
        place(fig, ax, w, xy, col, taken, keep, boxes, first=[(0, 70 * up), (0, -70 * up)])
    finish(fig, ax, d, path, when, keep, [], log)


def slant_picture(r, path, when, log):
    """T5: 15分足。昔の線(横)と、斜めの線(始点から触れた足まで)。"""
    d, closed = upto(int(r.i), "M15")
    p0, k, up = int(r.sl_p0), int(r.sl_k), 1 if r.side == "long" else -1
    first = max(0, p0 - 8)
    d = d.iloc[first:].reset_index(drop=True)
    last = len(d) - 1
    at = [int(v) for v in str(r.sl_t).split(";")]
    dots = [(q - first, float((d.l if up > 0 else d.h).iat[q - first]), BLUE) for q in [p0] + at + [k]]
    y = (r.z_lo + r.z_hi) / 2
    lines = [([0, last], [y, y], PURPLE, 4), ([p0 - first, k - first], [r.sl_y0, r.sl_y1], BLUE, 5)]
    words = [("昔の線", (last * 0.15, y), PURPLE), ("斜めの線", (p0 - first + (k - p0) * 0.35, r.sl_y0 + (r.sl_y1 - r.sl_y0) * 0.35), BLUE)]
    compose(r, "② 2つの線(15分足)", d, lines, dots, words, path, when, log)


def entry_picture(r, path, when, log):
    m15 = K.bars["E"]
    t = int(r.i)
    stop_at = int(r.low2_i) if r.form == "hs" and r.type in ("T1", "T2") else (int(r.low_i) if r.kind not in ("A", "B") else int(r.anchor_i))
    first = max(0, min(stop_at - 8, t - 40))
    d = m15.iloc[first:t + 1][["t", "o", "h", "l", "c"]].astype({k: float for k in "ohlc"}).reset_index(drop=True)
    last, n = len(d) - 1, len(d)
    up = 1 if r.side == "long" else -1
    assert abs(d.c.iat[last] - r.entry) < 0.002
    fig, ax = frame("③ 入る所(5分足)", d)
    lo, hi = min(d.l.min(), r.stop3), max(d.h.max(), r.stop3)
    span = hi - lo
    near = lo - span * 0.5 <= r.g <= hi + span * 0.5
    if near:
        lo, hi = min(lo, r.g), max(hi, r.g)
    span = hi - lo
    room = (0.12, 0.36) if up > 0 else (0.36, 0.12)
    ylim = (lo - span * room[0], hi + span * room[1])
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + n * 0.72)
    x_line, x_text = last + n * 0.10, last + n * 0.20
    levels = [r.entry, r.stop3] + ([r.g] if near else [])
    for v, col in zip(levels, (BLACK, RED, GREEN)):
        ax.plot([last - n * 0.10, x_line], [v, v], color=col, lw=4.5, zorder=6, solid_capstyle="butt")
    ax.plot([stop_at - first, last], [r.stop3, r.stop3], color=RED, lw=2.5, zorder=5)
    ax.plot([stop_at - first], [(d.l if up > 0 else d.h).iat[stop_at - first]], "o", color=RED, ms=12, mec="white", mew=2, zorder=7)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=14, mec="white", mew=2, zorder=8)
    unit = ylim[1] - ylim[0]
    ys = spread_y(levels, unit * 0.18, ylim[0] + unit * 0.10, ylim[1] - unit * 0.10)
    words = ["入る", f"損切り\n{r.stop_pips:.0f}銭", f"利確\n{r.dist:.0f}銭"]
    for v, y, word, col in zip(levels, ys, words, (BLACK, RED, GREEN)):
        ax.plot([x_line, x_text], [v, y], color=col, lw=2.5, zorder=6, gid="label")   # 字へ引く短い線(値段の線ではない)
        ax.text(x_text, y, word, fontsize=FS, color="white", ha="left", va="center", zorder=12, bbox=dict(fc=col, ec=col, pad=0.15, boxstyle="square"))
    if not near:
        assert (r.g > r.entry) == (up > 0)
        edge = ylim[1] - unit * 0.10 if up > 0 else ylim[0] + unit * 0.10
        x_arrow = last + n * 0.02
        tip = ylim[1] - unit * 0.015 if up > 0 else ylim[0] + unit * 0.015
        ax.annotate("", (x_arrow, tip), xytext=(x_arrow, tip - up * unit * 0.20),
                    arrowprops=dict(arrowstyle="simple,head_length=1.2,head_width=1.6,tail_width=0.7", color=GREEN))
        ax.text(x_text, edge, words[2], fontsize=FS, color="white", ha="left", va="center", zorder=12, bbox=dict(fc=GREEN, ec=GREEN, pad=0.15, boxstyle="square"))
    fig.canvas.draw()
    keep = np.vstack([line_points(ax, [last - n * 0.10, x_line], [v, v]) for v in levels])
    finish(fig, ax, d, path, when, keep, levels, log)




def picks(d):
    """くじ。新しい入り方ごとに、遠い線・近い線のどちらかで2倍以上の入り(絵の利確は、資料の「直近の主要S/R」に近い方の線。2倍に足りなければ遠い線)。"""
    d = d[(d.part == "main") & (d.type != "T0")]
    out = []
    for kind, g in d.groupby("type"):
        g = g.sort_values(["time", "target"], ascending=[True, False]).drop_duplicates(["time", "side", "kind"])      # near が先
        out.append(g.sample(min(PICKS, len(g)), random_state=SEED).sort_values("time"))
    p = pd.concat(out).reset_index(drop=True)
    p["no"] = p.index + 1
    p["g"], p["dist"] = [r[f"g_{r.target}"] for _, r in p.iterrows()], [r[f"dist_{r.target}"] for _, r in p.iterrows()]
    return p


def draw(r, folder, log):
    when = pd.Timestamp(K.bars["E"].end.iloc[int(r.i)])
    assert str(when) == r.time
    for kind, fn in (("wave", wave_picture), ("shape", shape_picture), ("entry", entry_picture)):
        fn(r, folder / f"n{r.no:02d}_{r.type}_{kind}.webp", when, log)


if __name__ == "__main__":
    PNG.mkdir(parents=True, exist_ok=True)
    for f in PNG.glob("*.webp"):
        f.unlink()
    K = N.Kit("USDJPY")
    p = picks(pd.read_pickle(B.SCR / "table_USDJPY.pkl"))
    p.to_csv(B.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    log = []
    for r in p.itertuples():
        draw(r, PNG, log)
    o = pd.DataFrame(log)
    o.to_csv(B.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(p.groupby("type").size().to_dict(), "pictures", len(o), "with later bar", int(o.bar_after_decision.sum()),
          "MB", round(sum(f.stat().st_size for f in PNG.glob("*.webp")) / 1e6, 2))
