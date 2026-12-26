"""見本の絵。この調査のコード(rules.py が残した入りと record.py の記録)から描く。どの絵も判断の足まで。成績は計算しない。
使い方: python charts.py            全部の入り(版1)を ../charts/ に描き、点検の表を出す
        python charts.py 1 5        番号を選んで描く
1つの入りに5枚: 1_wave 大きい波 / 2_shape 形 / 3_entry 入る所 / 4_dirs 4つの足の向き / 5_lines 線。
点検(コード): 描いた足が判断の時より前の1分足だけでできているか、字が字・太い線にかからないか、はみ出さないか。"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import directions as D
import finder as F
import lines as L
import record as Rc
import rules as Q
from common import mirror, pivot_flags

CHARTS = Path(__file__).resolve().parents[1] / "charts"
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
BLUE, RED, GREEN, BLACK, BAND, PURPLE, GREY, ORANGE = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33", "#7b1fa2", "#777777", "#d9730d"
DPI = 100
ARROWS = {}                                       # 字から点への矢印。ほかの字を横切らないようにする


class Bars:
    """判断の時までの足だけを渡す。右端は、できかけの足(1分足から作った入る足で作る)。"""

    def __init__(self, book):
        self.bars = book.bars

    def upto(self, i, tf):
        base = self.bars["E"]
        cols = ["t", "o", "h", "l", "c"]
        if tf == "E":
            return base.iloc[:i + 1][cols].astype({k: float for k in "ohlc"}).reset_index(drop=True)
        n = int(np.searchsorted(self.bars[tf].end.values, base.end.values[i], side="right"))
        d = self.bars[tf].iloc[:n][cols]
        part = base.iloc[int(np.searchsorted(base.t.values, self.bars[tf].end.values[n - 1])):i + 1]
        if len(part):
            d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
        return d.astype({k: float for k in "ohlc"}).reset_index(drop=True)


def candles(ax, d):
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(len(d))
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values, width=0.72,
           color=np.where(d.c.values >= d.o.values, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)


def frame(title, d):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=DPI)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.02)
    fig.suptitle(title, fontsize=27, y=0.975)
    candles(ax, d)
    return fig, ax


def extent(fig, t):
    r = fig.canvas.get_renderer()
    t.draw(r)
    return (t.get_bbox_patch() or t).get_window_extent(r)


def points_on(ax, xs, ys, n=300):
    pts = ax.transData.transform(np.c_[xs, ys])
    return np.vstack([a + (b - a) * np.linspace(0, 1, n)[:, None] for a, b in zip(pts[:-1], pts[1:])])


def candle_boxes(ax, d):
    x = np.arange(len(d))
    return np.c_[ax.transData.transform(np.c_[x - 0.4, d.l.values]), ax.transData.transform(np.c_[x + 0.4, d.h.values])]


def place(fig, ax, text, xy, color, taken, keep, boxes, first=(), size=24, radii=(40, 60, 85, 115, 150, 190, 235), others=()):
    """点の近くで、ほかの字・太い線にかからず、足にもできるだけかからない所に字を置く。"""
    cands = list(first) + [(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
                           for r in radii for a in (90, -90, 0, 180, 60, 120, -60, -120, 35, 145, -35, -145)]
    inside, best = ax.get_window_extent(), None
    for dx, dy in cands:
        t = ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", fontsize=size, ha="center", va="center",
                        color=color, zorder=12, bbox=dict(fc="white", ec=color, lw=1.8, pad=0.15, boxstyle="square"),
                        arrowprops=dict(arrowstyle="->", color=color, lw=2, shrinkA=0, shrinkB=5))
        bb = extent(fig, t)
        out = bb.x0 < inside.x0 + 3 or bb.x1 > inside.x1 - 3 or bb.y0 < inside.y0 + 3 or bb.y1 > inside.y1 - 3
        on = int(((keep[:, 0] > bb.x0 - 4) & (keep[:, 0] < bb.x1 + 4) & (keep[:, 1] > bb.y0 - 4) & (keep[:, 1] < bb.y1 + 4)).sum()) if len(keep) else 0
        tip, mid = ax.transData.transform(xy), np.array([(bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2])
        arrow = mid + (tip - mid) * np.linspace(0, 1, 60)[:, None]
        crossed = sum(((arrow[:, 0] > o.x0 - 2) & (arrow[:, 0] < o.x1 + 2) & (arrow[:, 1] > o.y0 - 2) & (arrow[:, 1] < o.y1 + 2)).any() for o in taken)
        crossed += sum(((a[:, 0] > bb.x0 - 2) & (a[:, 0] < bb.x1 + 2) & (a[:, 1] > bb.y0 - 2) & (a[:, 1] < bb.y1 + 2)).any() for a in ARROWS.get(id(ax), []))
        for q in others:                                                     # ほかの点の上を矢印や字が通らない
            px, py = ax.transData.transform(q)
            crossed += (np.hypot(arrow[:, 0] - px, arrow[:, 1] - py) < 7).any() and np.hypot(tip[0] - px, tip[1] - py) > 1
        hit = int(((boxes[:, 0] < bb.x1) & (boxes[:, 2] > bb.x0) & (boxes[:, 1] < bb.y1) & (boxes[:, 3] > bb.y0)).sum())
        score = (1e9 if out else 0) + 1e6 * sum(bb.overlaps(o) for o in taken) + 1e5 * crossed + 1e3 * on + hit
        if best is None or score < best[0]:
            if best:
                best[1].remove()
            best = (score, t, bb, arrow)
        else:
            t.remove()
        if score == 0:
            break
    assert best[0] < 1e3, ("字を置けない", text, best[0])
    taken.append(best[2])
    ARROWS.setdefault(id(ax), []).append(best[3])


def finish(fig, axes, path, when, m1, log):
    """axes: [(ax, 描いた足 d, 字を置いてはいけない線の点, 横に引いた値段)]。通らなければ止まる。"""
    fig.canvas.draw()
    texts = [t for ax, *_ in axes for t in ax.texts] + ([fig._suptitle] if fig._suptitle else []) + [ax.title for ax, *_ in axes if ax.get_title()]
    boxes = [extent(fig, t) for t in texts]
    for i, a in enumerate(boxes):
        assert a.x0 >= 0 and a.y0 >= 0 and a.x1 <= fig.bbox.x1 and a.y1 <= fig.bbox.y1, ("はみ出し", path.name, texts[i].get_text())
        for j in range(i + 1, len(boxes)):
            assert not a.overlaps(boxes[j]), ("字の重なり", path.name, texts[i].get_text(), texts[j].get_text())
    T = m1.t.values
    cut = int(np.searchsorted(T, np.datetime64(when)))
    drawn = 0
    for ax, d, keep, levels in axes:
        for t, a in zip(texts, boxes):
            if t.axes is ax and t is not ax.title and len(keep):
                assert not ((keep[:, 0] > a.x0) & (keep[:, 0] < a.x1) & (keep[:, 1] > a.y0) & (keep[:, 1] < a.y1)).any(), ("字が線にかかる", path.name, t.get_text())
        last = len(d) - 1
        for ln in ax.lines:
            x, y = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
            if ln.get_gid() != "label" and len(x) and x.max() > last + 1e-9:
                assert np.ptp(y) < 1e-9 and any(abs(y[0] - v) < 1e-9 for v in levels), ("判断の足より右に線", path.name)
        seg, body = ax.collections[0].get_segments(), list(ax.containers[0])
        a = np.searchsorted(T[:cut], d.t.values)
        assert len(seg) == len(body) == len(d) and (np.diff(a) > 0).all() and a[-1] < cut, path
        assert np.allclose(np.maximum.reduceat(m1.h.values[:cut], a), [s[1][1] for s in seg]), path
        assert np.allclose(np.minimum.reduceat(m1.l.values[:cut], a), [s[0][1] for s in seg]), path
        o, c = m1.o.values[a], m1.c.values[np.r_[a[1:], cut] - 1]
        assert np.allclose([p.get_y() for p in body], np.minimum(o, c)), path
        drawn += len(d)
    ARROWS.clear()
    fig.savefig(path, format="png")
    plt.close(fig)
    log.append(dict(chart=path.name, decision_utc=str(when), candles=drawn, last_minute_utc=str(pd.Timestamp(T[cut - 1])),
                    later_bar=bool(T[cut - 1] >= np.datetime64(when)), labels=len(texts), label_overlaps=0))


def wave_picture(view, r, x, name):  # CORE K09
    """大きい波(始まり・端)と、上の足の戻り帯。"""
    d = view.upto(int(r.i), "H4")
    i0, i1 = int(r.wave_start_h4), int(r.wave_end_h4)
    ig = int(r.g_bar)                                        # 利確にした山(谷)の4時間足
    assert r.g_tf == "H4" and 0 <= ig < len(d)
    first = max(0, min(len(d) - 90, i0 - 8, i1 - 8, ig - 8))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last, long = i0 - first, i1 - first, len(d) - 1, r.side == "long"
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002 and abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002
    assert abs((d.h.iloc[x0:].max() if long else d.l.iloc[x0:].min()) - r.wave_end) < 0.002, "端が一番端でない"
    s = 1 if long else -1
    zone = sorted(s * v for v in x["zone"])
    fig, ax = frame("① 大きい波", d)
    xg = ig - first
    assert abs((d.h if long else d.l).iloc[xg] - r.g1) < 0.002, "利確の山が合わない"
    ax.axhspan(*zone, color=BAND, alpha=0.30, lw=0, zorder=1)
    # CORE K31: 始まりから端(上げは安値→高値、下げは高値→安値)の 50〜61.8% の帯 = 根拠A
    prime = sorted(r.wave_end - k * (r.wave_end - r.wave_start) for k in Rc.ZONE_AXIS)
    ax.axhspan(*prime, color=ORANGE, alpha=0.40, lw=0, zorder=1.5)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=6, zorder=5, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=12, zorder=6)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=13, mec="white", mew=2, zorder=7)
    xl = max(0, min(xg, last - int(len(d) * 0.15)))          # 近い山でも線が見える長さにする(高さは同じ)
    ax.plot([xl, last], [r.g1, r.g1], color=GREEN, lw=4, zorder=4, solid_capstyle="butt")
    lo, hi = min(d.l.min(), zone[0]), max(d.h.max(), zone[1])
    pad = (hi - lo) * 0.16
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-len(d) * 0.08, last + len(d) * 0.34)
    t = ax.text(last + len(d) * 0.32, zone[1] - (hi - lo) * 0.045, "戻り帯", fontsize=20, color="#8a6100", ha="right", va="center", zorder=11)
    fig.canvas.draw()
    keep, boxes, taken = np.vstack([points_on(ax, [x0, x1], [r.wave_start, r.wave_end]), points_on(ax, [xl, last], [r.g1, r.g1])]), candle_boxes(ax, d), [extent(fig, t)]
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(75, 0), (75, 40), (75, -40)])
    place(fig, ax, "始まり", (x0, r.wave_start), BLUE, taken, keep, boxes)
    place(fig, ax, "端", (x1, r.wave_end), BLUE, taken, keep, boxes)
    place(fig, ax, "利確の線", ((xl + last) / 2, r.g1), GREEN, taken, keep, boxes, size=20)
    place(fig, ax, "A 50〜61.8%", (last * 0.55, (prime[0] + prime[1]) / 2), "#8a4b00", taken, keep, boxes, size=18)   # CORE K29
    return fig, [(ax, d, keep, [r.g1])]


def turns(r, m15):
    """型の角: 谷(山)と、その間の山(谷)。"""
    s = 1 if r.side == "long" else -1
    m = m15 if s > 0 else mirror(m15)
    highs = np.nonzero(pivot_flags(m.h.values, m.l.values, F.PIVOT)[0])[0]
    p1, a, p2, brk, nb = int(r.test1_i), int(r.anchor_i), int(r.low2_i), int(r.brk_i), int(r.neck_i)
    tests = [p1, p2] if r.form == "double" else [p1, a, p2]
    out, found = [], []
    for u, v in zip(tests[:-1], tests[1:]):
        out.append((u, "test"))
        mid = highs[(highs > u) & (highs < v) & (highs <= brk - F.PIVOT)]
        if len(mid):
            j = int(mid[np.argmax(m.h.values[mid])])
            if r.form == "hs" and F.FIX:                  # 斜めの首は、首の線の2点そのもの
                j = int(r.neck1_i) if u == p1 else nb
            found.append(j)
            out.append((j, "high"))
    out.append((p2, "test"))
    at = int(r.i) if r.kind == "B" else brk                 # 首の値段は、抜けの足(戻りは判断の足)の所の線の値段
    assert nb in found and abs(s * r.neck - s * neck_at(r, m15, at)) < 0.002, "ネックが合わない"
    price = lambda i, kind: (m15.l if (kind == "test") == (s > 0) else m15.h).iat[i]
    return [(i, float(price(i, kind)), kind) for i, kind in out]


def neck_at(r, m15, x):
    """首の線の、足 x の所の値段(実際の値段)。三尊は2つの押し安値(戻り高値)を結ぶ線、二番底は水平。"""
    d = m15.h if r.side == "long" else m15.l
    n1, n2 = int(r.neck1_i), int(r.neck_i)
    return float(d.iat[n2]) if n1 == n2 or "line" not in F.FIX else float(d.iat[n1] + (d.iat[n2] - d.iat[n1]) * (x - n1) / (n2 - n1))


def shape_picture(view, r, x, name):  # CORE K39
    """形の点・ネック(線)・抜けた足。点は探す部品(finder.py・shapes.py)が使った足そのもの。"""
    m15 = view.upto(int(r.i), "E")
    t, brk, up = int(r.i), int(r.brk_i), (1 if r.side == "long" else -1)
    ohlc = ["t", "o", "h", "l", "c"]
    if r.kind not in Rc.SHAPES:
        pts = turns(r, m15)
        first = max(0, min(pts[0][0] - 10, t - 45))
        d = m15.iloc[first:][ohlc].reset_index(drop=True)
        last, b = len(d) - 1, brk - first
        xs = [i - first for i, _, _ in pts] + ([b] if b < last else []) + [last]
        ys = [v for _, v, _ in pts] + ([d.c.iat[b]] if b < last else []) + [r.entry]
        assert xs == sorted(xs) and abs(d.c.iat[last] - r.entry) < 0.002
        fig, ax = frame("② B " + ({"double": "二番底", "hs": "逆三尊"} if up > 0 else {"double": "二番天井", "hs": "三尊"})[r.form], d)
        ax.plot(xs, ys, color=BLUE, lw=4.5, zorder=5, solid_capstyle="round", solid_joinstyle="round")
        ax.plot([i - first for i, _, k in pts if k == "test"], [v for _, v, k in pts if k == "test"], "o", color=BLUE, ms=12, mec="white", mew=2, zorder=6)
        right = last + len(d) * 0.42
        ax.set_xlim(-2, right)
        x_a, x_b = max(0, xs[0] - 3), last
        ya, yb = neck_at(r, m15, x_a + first), neck_at(r, m15, x_b + first)
        lo, hi = min(d.l.min(), ya, yb), max(d.h.max(), ya, yb)
        ax.plot([x_a, x_b], [ya, yb], color=BLACK, lw=3, zorder=7)
        t_neck = (right - len(d) * 0.02, yb, "ネック")
        lines_xy = [(xs, ys), ([x_a, x_b], [ya, yb])]
        levels, broke = [], (b, float(d.c.iat[b]))
    else:
        s, c1 = int(r.s), int(r.c1)
        first = max(0, min(t - 60, s - max(8, (t - s) // 3)))
        d = m15.iloc[first:][ohlc].reset_index(drop=True)
        last, b = len(d) - 1, brk - first
        fig, ax = frame("② " + {"flag": "旗", "tri_flat": "三角", "tri_sym": "三角", "wedge": "くさび"}[r.shape], d)
        upper = ((s - first, b), (r.up0, r.up1)) if r.kind == "S" else ((s - first, b, last), (r.up0, r.up1, r.neck))   # 戻りは線を今まで延ばす
        ends = [(*upper, BLUE), ((c1 - first, b), (r.lo0, r.lo1), PURPLE)]
        for xx, yy, col in ends:
            ax.plot(xx, yy, color=col, lw=4, zorder=5)
        for side, ids, col in (("h" if up > 0 else "l", r.tu, BLUE), ("l" if up > 0 else "h", r.tl, PURPLE)):
            ii = [int(v) for v in str(ids).split(";")]
            ax.plot([i - first for i in ii], [float(m15[side].iat[i]) for i in ii], "o", color=col, ms=11, mec="white", mew=2, zorder=6)
        ys_ = [r.lo0, r.lo1, r.up0, r.up1] + ([r.neck] if r.kind == "T" else [])
        lo, hi = min(d.l.min(), *ys_), max(d.h.max(), *ys_)
        ax.set_xlim(-2, last + len(d) * 0.36)
        t_neck, lines_xy, levels, broke = None, [(xx, yy) for xx, yy, _ in ends], [], (b, float(d.c.iat[b]))
    pad = (hi - lo) * 0.24
    ax.set_ylim(lo - pad, hi + pad)
    ax.plot([broke[0]], [broke[1]], "D", color=ORANGE, ms=11, mec="white", mew=1.5, zorder=8)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=13, mec="white", mew=2, zorder=9)
    taken = []
    fig.canvas.draw()
    if t_neck:
        taken.append(extent(fig, ax.text(*t_neck, fontsize=24, ha="right", va="center", zorder=12, bbox=dict(fc="white", ec=BLACK, lw=1.8, pad=0.15, boxstyle="square"))))
    keep, boxes = np.vstack([points_on(ax, a, b_) for a, b_ in lines_xy]), candle_boxes(ax, d)
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(60, 60 * up), (35, 85 * up), (65, -60 * up)])
    if broke[0] != last:
        place(fig, ax, "抜け", broke, ORANGE, taken, keep, boxes, first=[(-40, 60 * up), (0, 70 * up), (-60, 40 * up), (0, 100 * up)])
    return fig, [(ax, d, keep, levels)]


def spread(want, gap, lo, hi):
    order = np.argsort(want)
    ys = np.clip(np.array(want, float)[order], lo, hi)
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    ys -= max(0, ys[-1] - hi)
    out = np.empty(len(ys))
    out[order] = ys
    return out


def entry_picture(view, r, x, name):  # CORE K60
    """入る値段・損切り・利確。損切りの線は、損切りを取った足(型の端)から引く。"""
    t, up = int(r.i), (1 if r.side == "long" else -1)
    stop_at = int(r.low_i) if r.kind in Rc.SHAPES else (int(r.low2_i) if r.form == "hs" else int(r.anchor_i))
    first = max(0, min(stop_at - 8, t - 40))
    d = view.upto(t, "E").iloc[first:].reset_index(drop=True)
    last, n = len(d) - 1, len(d)
    assert abs(d.c.iat[last] - r.entry) < 0.002
    fig, ax = frame("③ 入る所", d)
    lo, hi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    near = lo - (hi - lo) * 0.5 <= r.g1 <= hi + (hi - lo) * 0.5
    if near:
        lo, hi = min(lo, r.g1), max(hi, r.g1)
    room = (0.12, 0.36) if up > 0 else (0.36, 0.12)
    ylim = (lo - (hi - lo) * room[0], hi + (hi - lo) * room[1])
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + n * 0.72)
    x_line, x_text, unit = last + n * 0.10, last + n * 0.20, ylim[1] - ylim[0]
    levels = [r.entry, r.stop] + ([r.g1] if near else [])
    for v, col in zip(levels, (BLACK, RED, GREEN)):
        ax.plot([last - n * 0.10, x_line], [v, v], color=col, lw=4.5, zorder=6, solid_capstyle="butt")
    ax.plot([stop_at - first, last], [r.stop, r.stop], color=RED, lw=2.5, zorder=5)
    ax.plot([stop_at - first], [(d.l if up > 0 else d.h).iat[stop_at - first]], "o", color=RED, ms=12, mec="white", mew=2, zorder=7)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=14, mec="white", mew=2, zorder=8)
    words = ["入る", f"損切り\n{r.stop_pips:.0f}銭", f"利確\n{r.target_pips:.0f}銭"]
    white = dict(fontsize=24, color="white", ha="left", va="center", zorder=12)
    for v, y, word, col in zip(levels, spread(levels, unit * 0.18, ylim[0] + unit * 0.10, ylim[1] - unit * 0.10), words, (BLACK, RED, GREEN)):
        ax.plot([x_line, x_text], [v, y], color=col, lw=2.5, zorder=6, gid="label")       # 字へ引く短い線(値段の線ではない)
        ax.text(x_text, y, word, bbox=dict(fc=col, ec=col, pad=0.15, boxstyle="square"), **white)
    if not near:                                                                       # 利確が絵の外: 向きの矢印と幅だけ
        assert (r.g1 > r.entry) == (up > 0)
        edge, tip = (ylim[1] - unit * 0.10, ylim[1] - unit * 0.015) if up > 0 else (ylim[0] + unit * 0.10, ylim[0] + unit * 0.015)
        ax.annotate("", (last + n * 0.02, tip), xytext=(last + n * 0.02, tip - up * unit * 0.20),
                    arrowprops=dict(arrowstyle="simple,head_length=1.2,head_width=1.6,tail_width=0.7", color=GREEN))
        ax.text(x_text, edge, words[2], bbox=dict(fc=GREEN, ec=GREEN, pad=0.15, boxstyle="square"), **white)
    fig.canvas.draw()
    return fig, [(ax, d, np.vstack([points_on(ax, [last - n * 0.10, x_line], [v, v]) for v in levels]), levels)]


def direction_picture(view, r, x, name):  # CORE K13
    """週足・日足・4時間足・1時間足の向きと、使った山と谷(HH 高値更新・HL 安値切り上げ・LH 高値切り下げ・LL 安値更新)。"""
    fig, grid = plt.subplots(2, 3, figsize=(18, 12), dpi=DPI)
    grid.flat[5].axis("off")
    fig.subplots_adjust(left=0.015, right=0.985, top=0.885, bottom=0.015, hspace=0.12, wspace=0.03)
    fig.suptitle("④ 足ごとの向き", fontsize=30, y=0.985)
    out = []
    for ax, (tf, ja) in zip(grid.flat, (("W", "週足"), ("D", "日足"), ("H4", "4時間足"), ("H1", "1時間足"), ("E", "入る足"))):
        d, sw = view.upto(int(r.i), tf), x["swings"][tf]
        first = max(0, min((sw[0][0] if sw else len(d)) - 4, len(d) - 30))
        d = d.iloc[first:].reset_index(drop=True)
        candles(ax, d)
        fav = x["favour"].get(tf, 0)
        head = D.JA[x["dirs"][tf]] + {1: "(同じ向き)", -1: "(逆向き)", 0: ""}[fav] + " / " if tf in x["dirs"] else ""
        ax.set_title(f"{ja}: {head}山谷の形 {D.JA[x['dow'][tf]]}",   # CORE K13
                     fontsize=21, color={1: GREEN, -1: RED, 0: GREY}[fav], pad=6)
        last, lo, hi = len(d) - 1, d.l.min(), d.h.max()
        ax.set_ylim(lo - (hi - lo) * 0.16, hi + (hi - lo) * 0.16)
        ax.set_xlim(-max(2, len(d) * 0.05), last + max(3, len(d) * 0.13))
        xs, ys = [i - first for i, _, _ in sw], [p for _, p, _ in sw]
        if len(xs) > 1:
            ax.plot(xs, ys, color=BLUE, lw=2.5, zorder=5)
        ax.plot(xs, ys, "o", color=BLUE, ms=8, mec="white", mew=1.2, zorder=6)
        ax.plot([last], [r.entry], "o", color=BLACK, ms=12, mec="white", mew=2, zorder=7)
        fig.canvas.draw()
        keep = points_on(ax, xs, ys) if len(xs) > 1 else np.empty((0, 2))
        boxes, taken = candle_boxes(ax, d), []
        highs = {i: abs(d.h.iat[i] - p) < 0.002 for i, p in zip(xs, ys)}
        for i, p, (_, _, w) in zip(xs, ys, sw):
            place(fig, ax, {"H": "山", "L": "谷"}.get(w, w), (i, p), BLUE, taken, keep, boxes, size=16, first=[(0, 24 if highs[i] else -24)],
                  radii=(24, 32, 42, 54, 70, 90, 120, 150))
        out.append((ax, d, keep, []))
    return fig, out


def line_picture(view, r, x, name):  # CORE K22
    """4時間足の線: 所有者の決まりの斜めの線(点=端の2点とタッチ)、落とした線(うすく)、転換の線の3つの時点、3回以上止まった損切りの線。"""
    s = 1 if r.side == "long" else -1
    full = view.upto(int(r.i), "H4")
    flips = x["flips"]
    use = max(flips, key=lambda z: z["r"]) if flips else None
    first = max(0, len(full) - L.PERIOD - 1)
    d = full.iloc[first:].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame("⑤ 線(4時間足)", d)
    lo, hi = d.l.min(), d.h.max()
    ax.set_ylim(lo - (hi - lo) * 0.18, hi + (hi - lo) * 0.18)
    ax.set_xlim(-len(d) * 0.05, last + len(d) * 0.20)
    keep_xy, marks = [], []
    for role, col, word in (("support", BLUE, "下の線" if s > 0 else "上の線"), ("resistance", PURPLE, "上の線" if s > 0 else "下の線")):
        side = x["lines"][role]
        for ln in side["all"]:
            best = ln is side["final"]
            xa, xe = ln["a"] - first, last if best else ln["b"] - first
            ya, ye = s * ln["ya"], s * L.at(ln, xe + first)
            ax.plot([xa, xe], [ya, ye], color=col, lw=3.5 if best else 1.2, alpha=1 if best else 0.35, zorder=5 if best else 3)
            if best:
                ids = [ln["a"], ln["b"], *ln["touches"]]
                hl = "l" if (role == "support") == (s > 0) else "h"
                ax.plot([i - first for i in ids], [full[hl].iat[i] for i in ids], "o", color=col, ms=9, mec="white", mew=1.5, zorder=6)
                keep_xy.append(([xa, xe], [ya, ye]))
                marks.append((word, ((xa + xe) / 2, (ya + ye) / 2), col))
    if use:
        band = sorted((s * use["lo"], s * use["hi"]))
        mid = sum(band) / 2
        x0 = max(0, use["a"] - first)
        ax.fill_between([x0, last], *band, color=ORANGE, alpha=0.45, lw=0, zorder=4)
        ax.plot([x0, last], [mid, mid], color=ORANGE, lw=3, zorder=4)
        keep_xy.append(([x0, last], [mid, mid]))
        for i in (use["a"], use["b"], use["m"], use["r"]):            # 2回抑え・突破・役目が逆の4つの足
            ax.plot([i - first], [mid], "s", color=ORANGE, ms=9, mec="white", mew=1.2, zorder=7)
        marks.append(("C 役目が逆の線", (use["r"] - first, mid), ORANGE))     # CORE K29
    if not use and any(h["strong"] for h in x["horizontal"].values()):        # 転換の線が無い時は、3回以上止まった値段の線を使っている
        key = next(k for k in ("損切り", "ネック", "利確") if x["horizontal"][k]["strong"])
        v = {"損切り": r.stop, "ネック": r.neck, "利確": r.g1}[key]
        ax.plot([0, last], [v, v], color=BLACK, lw=3, zorder=5)
        keep_xy.append(([0, last], [v, v]))
        marks.append((f"{x['horizontal'][key]['touches']}回止まった", (last * 0.5, v), BLACK))
    assert keep_xy, "使った線が無い"
    ax.plot([last], [r.entry], "o", color=BLACK, ms=13, mec="white", mew=2, zorder=8)
    fig.canvas.draw()
    keep, boxes, taken = np.vstack([points_on(ax, a, b) for a, b in keep_xy]), candle_boxes(ax, d), []
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, size=20, first=[(45, 40), (45, -40), (40, 70), (40, -70)])
    for word, xy, col in marks:
        place(fig, ax, word, xy, col, taken, keep, boxes, size=18, radii=(24, 32, 40, 55, 70, 90, 120, 150, 190, 235, 290), others=[m[1] for m in marks if m[2] == ORANGE and m[1] != xy])
    return fig, [(ax, d, keep, [])]


KINDS = (("1_wave", wave_picture), ("2_shape", shape_picture), ("3_entry", entry_picture), ("4_dirs", direction_picture), ("5_lines", line_picture))
SEED, MOST = 20261226, 40


def sample(n):
    """入りが MOST より多い時は、種 SEED で MOST 個を引く(良い例を選ばない)。"""
    return sorted(random.Random(SEED).sample(range(1, n + 1), min(n, MOST)))


def main():
    judge = Q.load()
    d = judge.choose(False)
    second = {(a, b, c) for a, b, c in zip(*(judge.choose(True)[k] for k in ("side", "time", "kind")))}
    view, log = Bars(judge.book), []
    CHARTS.mkdir(exist_ok=True)
    want = {int(a) for a in sys.argv[1:]}
    picked = set(sample(len(d)))
    if not want:
        for old in CHARTS.glob("e*.png"):
            old.unlink()
    for n, r in enumerate(d.itertuples(), 1):
        if n not in (want or picked):
            continue
        x, when = judge.record(r), pd.Timestamp(r.time)
        assert np.datetime64(when) == judge.book.bars["E"].end.values[int(r.i)]
        for kind, fn in KINDS:
            fig, axes = fn(view, r, x, f"{n}番")
            finish(fig, axes, CHARTS / f"e{n:02d}_{kind}.png", when, judge.book.bars["M1"], log)
            log[-1].update(entry_no=n, side=r.side, kind=r.kind, in_version2=(r.side, r.time, r.kind) in second)
    out = pd.DataFrame(log)
    if not want:
        out.to_csv(CHARTS / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print("絵", len(out), "判断より後の足がある絵", int(out.later_bar.sum()), "字の重なり", int(out.label_overlaps.sum()))


if __name__ == "__main__":
    main()
