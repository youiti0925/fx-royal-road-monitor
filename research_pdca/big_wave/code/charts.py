"""全部の場面(1回目の入り。選ばない)の見本の絵。場面ごとにスマホで一目でわかる3枚と、まとめたページ。
① 大きい波(4時間足の太い線と始まり・端・戻りの帯・ここ) ② 形(15分足の型の点を結んだ線とネック) ③ 入る所(入る・損切り・利確)。
描く値は場面の行と研究のコードからだけ。どの絵も判断の足まで(plain16.check で1分足と突き合わせる)。
斜めの線は描かない(入る・見送るに使っていないため)。成績は計算しない。
使い方: python charts.py --out <フォルダ> [--page <html>]"""
import argparse
import base64
import contextlib
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import run16 as R
import record as Rc
import finder as F
import directions as D
import plain16 as P                      # 足の描き方、できかけの4時間足、足の突き合わせ、保存
from common import mirror, pivot_flags

PAGE = P.REPO / "docs/research/big_wave/charts.html"
BLUE, RED, GREEN, BLACK, BAND = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#ffcc33"
FS = 25                                  # 600px の絵をスマホの幅に縮めても読める大きさ
KINDS = ("wave", "shape", "entry")
TAG = "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません"


# ---------------------------------------------------------------- 字の置き方と点検
def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=P.DPI)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.02)
    fig.suptitle(title, fontsize=30, y=0.975)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_xticks([])
    ax.set_yticks([])
    return fig, ax


def extent(fig, t):
    """字と、その白い(色の)枠の画面上の四角。"""
    r = fig.canvas.get_renderer()
    t.draw(r)
    patch = t.get_bbox_patch()
    return (patch or t).get_window_extent(r)


def line_points(ax, xs, ys, n=300):
    """太い線を細かい点にする(画面の座標)。字が線にかからないかを見るため。"""
    pts = ax.transData.transform(np.c_[xs, ys])
    return np.vstack([a + (b - a) * np.linspace(0, 1, n)[:, None] for a, b in zip(pts[:-1], pts[1:])])


def candle_boxes(ax, d):
    x = np.arange(len(d))
    a = ax.transData.transform(np.c_[x - 0.4, d.l.values])
    b = ax.transData.transform(np.c_[x + 0.4, d.h.values])
    return np.c_[a, b]


def hits(bb, boxes):
    return int(((boxes[:, 0] < bb.x1) & (boxes[:, 2] > bb.x0) & (boxes[:, 1] < bb.y1) & (boxes[:, 3] > bb.y0)).sum()) if len(boxes) else 0


def place(fig, ax, text, xy, color, taken, keep, candles, first=()):
    """点 xy の近くで、他の字・太い線・足にかからない所に字を置き、点へ短い矢印を引く。"""
    fig.canvas.draw()
    cands = list(first) + [(r * np.cos(np.radians(a)), r * np.sin(np.radians(a)))
                           for r in (45, 65, 90, 120, 160) for a in (0, 180, 90, -90, 35, 145, -35, -145, 60, 120, -60, -120)]
    inside = ax.get_window_extent()
    best = None
    for dx, dy in cands:
        t = ax.annotate(text, xy, xytext=(dx, dy), textcoords="offset points", fontsize=FS, ha="center", va="center",
                        color=color, zorder=12, bbox=dict(fc="white", ec=color, lw=2, pad=0.15, boxstyle="square"),
                        arrowprops=dict(arrowstyle="->", color=color, lw=2.2, shrinkA=0, shrinkB=7))
        bb = extent(fig, t)
        out = bb.x0 < inside.x0 + 3 or bb.x1 > inside.x1 - 3 or bb.y0 < inside.y0 + 3 or bb.y1 > inside.y1 - 3
        on_line = int(((keep[:, 0] > bb.x0 - 4) & (keep[:, 0] < bb.x1 + 4) & (keep[:, 1] > bb.y0 - 4) & (keep[:, 1] < bb.y1 + 4)).sum())
        score = (1e9 if out else 0) + 1e6 * sum(bb.overlaps(o) for o in taken) + 1e3 * on_line + hits(bb, candles)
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


def verify(fig, path, taken_lines):
    """字どうしが重ならない・絵からはみ出さない・太い線にかからない、をもう一度数える。"""
    fig.canvas.draw()
    texts = [t for a in fig.axes for t in a.texts] + [fig._suptitle]
    boxes = [extent(fig, t) for t in texts]
    for i, a in enumerate(boxes):
        assert a.x0 >= 0 and a.y0 >= 0 and a.x1 <= fig.bbox.x1 and a.y1 <= fig.bbox.y1, ("はみ出し", path.name, texts[i].get_text())
        for j in range(i + 1, len(boxes)):
            assert not a.overlaps(boxes[j]), ("字の重なり", path.name, texts[i].get_text(), texts[j].get_text())
        if texts[i] is not fig._suptitle and len(taken_lines):
            k = taken_lines
            assert not ((k[:, 0] > a.x0) & (k[:, 0] < a.x1) & (k[:, 1] > a.y0) & (k[:, 1] < a.y1)).any(), \
                ("字が太い線にかかる", path.name, texts[i].get_text())


def no_future(ax, last, levels=()):
    """太い線と点は、判断の足(右端の足)より右に無い。横の線(値段)だけは右の余白へ伸ばしてよい。"""
    for ln in ax.lines:
        x, y = np.asarray(ln.get_xdata(), float), np.asarray(ln.get_ydata(), float)
        if len(x) and x.max() > last + 1e-9:
            assert np.ptp(y) < 1e-9 and any(abs(y[0] - v) < 1e-9 for v in levels), ("判断の足より右に線", x.max(), last)


def window(d, first):
    return d.iloc[first:].reset_index(drop=True)


# ---------------------------------------------------------------- 3枚
def wave_picture(r, path):
    """① 大きい波(4時間足)。右端の足は判断の時までのできかけ。"""
    d, closed = P.upto(r, "M15", "H4")
    cut = closed - min(closed, 2400)
    i0, i1 = int(r.wave_start_h4) - cut, int(r.wave_end_h4) - cut
    first = max(0, min(len(d) - 90, i0 - 8))
    d = window(d, first)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    long = r.side == "long"
    assert 0 <= x0 < x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002
    zone = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in F.ZONES["Z3"])     # record.one と同じ戻りの帯

    fig, ax = frame("① 大きい波")
    P.candles(ax, d)
    ax.axhspan(*zone, color=BAND, alpha=0.30, lw=0, zorder=1)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=8, zorder=5, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=14, zorder=6)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=14, mec="white", mew=2, zorder=7)
    lo, hi = min(d.l.min(), zone[0]), max(d.h.max(), zone[1])
    pad = (hi - lo) * 0.16
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-len(d) * 0.08, last + len(d) * 0.32)
    fig.canvas.draw()
    keep = line_points(ax, [x0, x1], [r.wave_start, r.wave_end])
    boxes, taken = candle_boxes(ax, d), []
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(75, 0), (75, 40), (75, -40)])
    place(fig, ax, "始まり", (x0, r.wave_start), BLUE, taken, keep, boxes)
    place(fig, ax, "端", (x1, r.wave_end), BLUE, taken, keep, boxes)
    no_future(ax, last)
    verify(fig, path, keep)
    P.save(fig, path)


def turns(r, m15):
    """② の線の角(番号の順): 型の谷(山)と、間の山(谷)。finder.shape13 と同じ、左右 G1_K 本で確定した山。"""
    s = 1 if r.side == "long" else -1
    m = m15 if s > 0 else mirror(m15)
    highs = np.nonzero(pivot_flags(m.h.values, m.l.values, F.G1_K)[0])[0]
    p1, a, p2, brk, nb = int(r.test1_i), int(r.anchor_i), int(r.low2_i), int(r.brk_i), int(r.neck_i)
    tests = [p1, p2] if r.form == "double" else [p1, a, p2]
    out, found = [], []
    for x, y in zip(tests[:-1], tests[1:]):
        out.append((x, "test"))
        mid = highs[(highs > x) & (highs < y) & (highs <= brk - F.G1_K)]
        if len(mid):
            j = int(mid[np.argmax(m.h.values[mid])])
            found.append(j)
            out.append((j, "high"))
    out.append((p2, "test"))
    assert nb in found and s * r.neck == m.h.values[nb] == max(m.h.values[found]), ("ネックが合わない", r.scene)
    price = lambda i, kind: (m15.l if (kind == "test") == (s > 0) else m15.h).iat[i]
    return [(i, float(price(i, kind)), kind) for i, kind in out]


def shape_picture(r, m15, path):
    """② 形(15分足)。型の角を結んだ太い線、ネックの横線、抜けた足、(戻りの入りは)入る足まで。"""
    t = int(r.i)
    pts = turns(r, m15.iloc[:t + 1])
    first = max(0, min(pts[0][0] - 10, t - 45))
    d = window(m15.iloc[:t + 1], first)
    last, brk = len(d) - 1, int(r.brk_i) - first
    xs = [i - first for i, _, _ in pts] + ([brk] if brk < last else []) + [last]
    ys = [v for _, v, _ in pts] + ([d.c.iat[brk]] if brk < last else []) + [r.entry]
    assert xs == sorted(xs) and xs[-1] == last and abs(d.c.iat[last] - r.entry) < 0.002

    fig, ax = frame("② 形")
    P.candles(ax, d)
    ax.plot(xs, ys, color=BLUE, lw=6, zorder=5, solid_capstyle="round", solid_joinstyle="round")
    tests = [(i - first, v) for i, v, kind in pts if kind == "test"]
    ax.plot(*zip(*tests), "o", color=BLUE, ms=15, mec="white", mew=2, zorder=6)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=14, mec="white", mew=2, zorder=8)
    lo, hi = min(d.l.min(), r.neck), max(d.h.max(), r.neck)
    pad = (hi - lo) * 0.20
    ax.set_ylim(lo - pad, hi + pad)
    right = last + len(d) * 0.42
    ax.set_xlim(-2, right)
    ax.plot([max(0, xs[0] - 3), right - len(d) * 0.30], [r.neck, r.neck], color=BLACK, lw=3.5, zorder=7)
    fig.canvas.draw()
    keep = np.vstack([line_points(ax, xs, ys), line_points(ax, [max(0, xs[0] - 3), right - len(d) * 0.30], [r.neck, r.neck])])
    t_neck = ax.text(right - len(d) * 0.02, r.neck, "ネック", fontsize=FS, ha="right", va="center", zorder=12,
                     bbox=dict(fc="white", ec=BLACK, lw=2, pad=0.15, boxstyle="square"))
    taken, boxes = [extent(fig, t_neck)], candle_boxes(ax, d)
    up = 1 if r.side == "long" else -1
    place(fig, ax, "ここ", (last, r.entry), BLACK, taken, keep, boxes, first=[(55, 60 * up), (30, 85 * up), (65, -60 * up)])
    no_future(ax, last, levels=[r.neck])
    verify(fig, path, keep)
    P.save(fig, path)


def entry_picture(r, m15, path):
    """③ 入る所(15分足)。利確が絵に入らないほど遠い時は、矢印と pips。"""
    t = int(r.i)
    stop_at = int(r.low2_i) if r.form == "hs" else int(r.anchor_i)    # 損切りを置く谷(山)
    first = max(0, min(stop_at - 8, t - 40))
    d = window(m15.iloc[:t + 1], first)
    last, n = len(d) - 1, len(d)
    up = 1 if r.side == "long" else -1
    assert abs(d.c.iat[last] - r.entry) < 0.002

    fig, ax = frame("③ 入る所")
    P.candles(ax, d)
    lo, hi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = hi - lo
    near = lo - span * 0.5 <= r.g1 <= hi + span * 0.5
    if near:
        lo, hi = min(lo, r.g1), max(hi, r.g1)
    span = hi - lo
    room = (0.12, 0.36) if up > 0 else (0.36, 0.12)          # 利確の側を広くあける
    ylim = (lo - span * room[0], hi + span * room[1])
    ax.set_ylim(*ylim)
    right = last + n * 0.72
    ax.set_xlim(-2, right)
    x_line, x_text = last + n * 0.10, last + n * 0.20
    levels = [r.entry, r.stop] + ([r.g1] if near else [])
    for v, col in zip(levels, (BLACK, RED, GREEN)):
        ax.plot([last - n * 0.10, x_line], [v, v], color=col, lw=4.5, zorder=6, solid_capstyle="butt")
    ax.plot([stop_at - first, last], [r.stop, r.stop], color=RED, lw=2.5, zorder=5)    # 損切りを置く谷(山)から
    ax.plot([stop_at - first], [(d.l if up > 0 else d.h).iat[stop_at - first]], "o", color=RED, ms=12, mec="white", mew=2, zorder=7)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=14, mec="white", mew=2, zorder=8)
    unit = (ylim[1] - ylim[0])
    want = [r.entry, r.stop] + ([r.g1] if near else [])
    ys = P.spread(want, unit * 0.18, ylim[0] + unit * 0.10, ylim[1] - unit * 0.10)
    words = ["入る", f"損切り\n{r.stop_pips:.0f}pips", f"利確\n{r.target_pips:.0f}pips"]
    for v, y, word, col in zip(levels, ys, words, (BLACK, RED, GREEN)):
        ax.plot([x_line, x_text], [v, y], color=col, lw=2.5, zorder=6)
        ax.text(x_text, y, word, fontsize=FS, color="white", ha="left", va="center", zorder=12,
                bbox=dict(fc=col, ec=col, pad=0.15, boxstyle="square"))
    if not near:                                             # 利確は絵の外: 矢印と距離だけ
        up_to = (r.g1 > r.entry)
        assert up_to == (up > 0)
        sgn = 1 if up_to else -1
        edge = ylim[1] - unit * 0.10 if up_to else ylim[0] + unit * 0.10
        x_arrow = last + n * 0.02
        tip = ylim[1] - unit * 0.015 if up_to else ylim[0] + unit * 0.015
        ax.annotate("", (x_arrow, tip), xytext=(x_arrow, tip - sgn * unit * 0.20),
                    arrowprops=dict(arrowstyle="simple,head_length=1.2,head_width=1.6,tail_width=0.7", color=GREEN))
        ax.text(x_text, edge, words[2], fontsize=FS, color="white", ha="left", va="center", zorder=12,
                bbox=dict(fc=GREEN, ec=GREEN, pad=0.15, boxstyle="square"))
    fig.canvas.draw()
    keep = np.vstack([line_points(ax, [last - n * 0.10, x_line], [v, v]) for v in levels])
    verify(fig, path, keep)
    P.save(fig, path)


# ---------------------------------------------------------------- 向きの絵(K13 の記録。ページには出さない)
def bars_plot(ax, d, first):
    for i in range(first, len(d)):
        o, h, l, c = d.o.iat[i], d.h.iat[i], d.l.iat[i], d.c.iat[i]
        col = "#c0392b" if c >= o else "#2c5f8a"
        ax.vlines(i, l, h, color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-3), color=col))
    ax.set_xlim(first - 2, len(d) + 14)
    pos = np.linspace(first, len(d) - 1, 6).astype(int)
    ax.set_xticks(pos, [pd.Timestamp(d.t.iat[i]).strftime("%m/%d %H:%M") for i in pos], fontsize=8)


def dow_figure(book, r, x, path):  # CORE K13
    """4つの足の山と谷(向きを決めるのに使った物)と向き。判断の時までに閉じた足だけ。"""
    T = np.datetime64(pd.Timestamp(r.time))
    fig, axes = plt.subplots(4, 1, figsize=(12, 14), dpi=80)
    for ax, (tf, ja) in zip(axes, (("W", "週足"), ("D", "日足"), ("H4", "4時間足"), ("H1", "1時間足"))):
        d = book.view(1, tf, T)
        swings = x["swings"][tf]
        first = max(0, min([len(d) - 60] + [i - 3 for i, _, _ in swings]))
        bars_plot(ax, d, first)
        for i, price, name in swings:
            ax.plot(i, price, ".", color="black")
            ax.annotate(name, (i, price), fontsize=9, ha="center", va="bottom" if name in ("H", "HH", "LH") else "top")
        ax.set_title(f"{ja}: 向き {D.JA[x['dirs'][tf]]}(HH=高値が上がった LH=下がった HL=安値が上がった LL=下がった)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------- ページ
def page(rows, path):
    css = ("body{margin:0 auto;max-width:600px;padding:8px;font-family:sans-serif;background:#eee;color:#111}"
           ".tag{background:#111;color:#fff;padding:8px;font-weight:bold;text-align:center;font-size:15px}"
           "section{background:#fff;margin:18px 0;padding:8px}h2{font-size:26px;margin:4px 0}"
           "img{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:10px 0;border:1px solid #ccc}")
    secs = []
    for r, files in rows:
        day = P.jst(r.time)
        word = "買い" if r.side == "long" else "売り"
        imgs = "".join(f'<img loading="lazy" alt="{a}" src="data:image/webp;base64,{base64.b64encode(f.read_bytes()).decode()}">'
                       for a, f in zip(("大きい波", "形", "入る所"), files))
        secs.append(f"<section><h2>{r.scene}　{day.year}/{day.month}/{day.day}　{word}</h2>{imgs}</section>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                    f"<title>大きい波の11場面</title><style>{css}</style></head><body>\n<div class=\"tag\">{TAG}</div>\n"
                    + "\n".join(secs) + "\n</body></html>\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--page", default=str(PAGE))
    a = ap.parse_args()
    out, dow = Path(a.out) / "charts", Path(a.out) / "dow"
    out.mkdir(parents=True, exist_ok=True)
    dow.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        book, _, d = Rc.load()
    scenes = R.firsts(d)
    m15 = P.BARS["M15"]
    rows = []
    for r in scenes.itertuples():
        assert str(pd.Timestamp(m15.end.iloc[int(r.i)])) == r.time and abs(m15.c.iloc[int(r.i)] - r.entry) < 0.002
        files = [out / f"s{r.scene:02d}_{k}.webp" for k in KINDS]
        P.CHECKS.append(dict(decision_utc=r.time))
        wave_picture(r, files[0])
        shape_picture(r, m15, files[1])
        entry_picture(r, m15, files[2])
        for k in KINDS:                                      # 描いた足は全部、判断の時より前の1分足まで
            assert pd.Timestamp(P.CHECKS[-1][k + "_last_minute_utc"]) < pd.Timestamp(r.time)
        rows.append((r, files))
        dow_figure(book, r, Rc.one(book, r), dow / f"s{r.scene:02d}_dow.png")
    page(rows, Path(a.page))
    print("scenes", len(rows), "entries", len(d), "pictures", len(rows) * 3,
          "candles match 1-minute data before decision: OK; labels no overlap: OK; page MB",
          round(Path(a.page).stat().st_size / 1e6, 2))


if __name__ == "__main__":
    main()
