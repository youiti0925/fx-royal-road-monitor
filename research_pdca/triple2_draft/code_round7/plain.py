"""round7(描き方は code_round5/plain.py と同じ): 絵と問いの絵とページ。
値は cand.csv(場面の表)からだけ取る。判断の足より後は渡さない・描かない。成績は計算しない。
使い方: python plain.py
"""
import base64
import io
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

from common import OUT, REPO, load_bars
from run import TFS, m15_bars, make, pick

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

PAGE = REPO / "docs/research/round7/index.html"
BLUE, RED, GREEN, BAND, BLACK, PURPLE = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111", "#8b2fc9"
P = make("P5")
BARS = load_bars(P)
BASE = {"P5": BARS["M5"], "P15": m15_bars(make("P15"))}
H1, H4 = BARS["H1"], BARS["H4"]
TFNAME = {"P5": "5分足", "P15": "15分足"}


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


def candles(ax, d):
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    face = np.where(up, "#ffffff", "#b4b4b4")
    ax.vlines(x, d.l.values, d.h.values, color="#a8a8a8", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values,
           width=0.72, color=face, edgecolor="#a8a8a8", lw=0.6, zorder=2)


def clean(ax):
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_yticks([])


def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=150)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.07)
    fig.suptitle(title, fontsize=23, y=0.965)
    clean(ax)
    return fig, ax


def dates(ax, d, fmt, fs=13):
    pos = [int((len(d) - 1) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime(fmt) for i in pos], fontsize=fs, color="#777777")
    ax.tick_params(length=0)


def box(ax, x, y, text, color, fs=18, ha="left", va="center", fill=False):
    ax.text(x, y, text, color="white" if fill else color, fontsize=fs, ha=ha, va=va, zorder=10,
            bbox=dict(fc=color if fill else "white", ec=color, lw=2, pad=3))


def save(fig, path):
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(64, dither=Image.Dither.NONE).save(path, optimize=True)


def band(ax, r, alpha=1.0):
    """帯 = 50%〜78.6%(濃い所は 50%〜61.8%)。"""
    lo50 = r.fib_50
    for a, b, al in ((lo50, r.fib_618, 0.38), (r.fib_618, r.fib_786, 0.18)):
        y0, y1 = sorted([a, b])
        ax.axhspan(y0, y1, color=BAND, alpha=al * alpha, lw=0, zorder=1)
    return sorted([r.fib_50, r.fib_786])


def line_band(ax, r):
    y0, y1 = r.line_lo, r.line_hi
    pad = max(0.0, 0.012 - (y1 - y0)) / 2
    ax.axhspan(y0 - pad, y1 + pad, color=PURPLE, alpha=0.30, lw=0, zorder=1)
    for y in (y0, y1):
        ax.axhline(y, color=PURPLE, lw=1.6, zorder=3)


def line_word(r):
    return "前の高値の線" if r.side == "long" else "前の安値の線"


def upto(r, tfbars, dur):
    """大きい足: 確定した足 + できかけの足(型の足の判断の足まで)。"""
    base, t = BASE[r.ptf], int(r.decision_i)
    close = base.end.iloc[t]
    d = tfbars[tfbars.end <= close]
    part = base.iloc[:t + 1]
    part = part[part.t >= d.end.iloc[-1]]
    d = d[["t", "o", "h", "l", "c"]]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(),
                                             l=part.l.min(), c=part.c.iloc[-1])])])
    return d.reset_index(drop=True)


def big_picture(n, r, path):
    d = upto(r, H4, "4h")
    i0 = int(r.fib_start_h4)
    first = max(0, min(len(d) - 120, i0 - 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, int(r.fib_end_h4) - first, len(d) - 1
    x1 = min(x1, last)
    short = r.side == "short"
    assert abs((d.h if short else d.l).iloc[x0] - r.fib_start) < 0.002, ("start", n)
    assert abs((d.l if short else d.h).iloc[x1] - r.fib_end) < 0.002, ("end", n)
    fig, ax = frame(f"{n}番 {'売り' if short else '買い'}　① 大きく見た図(4時間足)")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.fib_start, r.fib_end], color=BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.fib_start, r.fib_end], "o", color=BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo, r.entry), max(d.h.max(), bhi, r.entry)
    pad = (yhi - ylo) * 0.12
    ax.set_ylim(ylo - pad, yhi + pad)
    right = last + len(d) * 0.34
    ax.set_xlim(-2, right)
    mid = (r.fib_50 + r.fib_618) / 2
    box(ax, last + len(d) * 0.05, mid, "帯", "#8a6500")
    down = r.entry < mid
    yt = r.entry - (yhi - ylo) * 0.22 if down else r.entry + (yhi - ylo) * 0.22
    yt = min(max(yt, ylo - pad * 0.4), yhi + pad * 0.4)
    ax.annotate("いまここ", (last, r.entry), xytext=(last + len(d) * 0.18, yt), fontsize=20, color=BLACK,
                ha="center", va="center", zorder=9, bbox=dict(fc="white", ec=BLACK, lw=2, pad=3),
                arrowprops=dict(arrowstyle="simple,head_length=1,head_width=1,tail_width=0.35", fc=BLACK, ec=BLACK))
    dates(ax, d, "%Y/%m/%d")
    save(fig, path)


def middle_picture(n, r, path):
    d = upto(r, H1, "1h").iloc[-120:].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{n}番　② 中くらいの図(1時間足・約5日)")
    candles(ax, d)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    if r.line_ok:
        ylo, yhi = min(ylo, r.line_lo), max(yhi, r.line_hi)
    blo, bhi = band(ax, r)
    # 帯が全部外れる時も、近い端は見せる
    near = bhi if r.entry > bhi else blo if r.entry < blo else None
    if near is not None and abs(near - r.entry) < 2 * (yhi - ylo):
        ylo, yhi = min(ylo, near), max(yhi, near)
    pad = (yhi - ylo) * 0.10
    ax.set_ylim(ylo - pad, yhi + pad)
    ax.set_xlim(-2, last + 34)
    y0, y1 = max(blo, ylo - pad), min(bhi, yhi + pad)
    if y1 > y0:
        box(ax, last + 4, y0 + (y1 - y0) * 0.5, "帯", "#8a6500")
    if r.line_ok:
        line_band(ax, r)
        ax.text(1, r.line_hi + pad * 0.25, line_word(r), color=PURPLE, fontsize=17, va="bottom", zorder=8,
                bbox=dict(fc="white", ec=PURPLE, lw=1.5, pad=2))
    ax.plot([last], [r.entry], "o", color=BLACK, ms=10, zorder=9)
    ax.annotate("いまここ", (last, r.entry), xytext=(last + 20, r.entry + (yhi - ylo) * 0.16 * (1 if r.entry < (ylo + yhi) / 2 else -1)),
                fontsize=18, ha="center", va="center", zorder=9, bbox=dict(fc="white", ec=BLACK, lw=2, pad=3),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.5))
    dates(ax, d, "%-m/%-d %H時")
    save(fig, path)


def shape_of(ax, r, base, first, lw=4.0):
    short = r.side == "short"
    pts, necks = json.loads(r.points), json.loads(r.neck_points)
    for i, p in pts:
        assert abs((base.h if short else base.l).iloc[i] - p) < 0.002, ("pt", r.pattern_id)
    for i, p in necks:
        assert abs((base.l if short else base.h).iloc[i] - p) < 0.002, ("neck", r.pattern_id)
    shape = sorted(pts + necks)
    ax.plot([i - first for i, _ in shape], [p for _, p in shape], color=BLUE, lw=lw, zorder=4,
            solid_capstyle="round", solid_joinstyle="round")
    ax.plot([i - first for i, _ in pts], [p for _, p in pts], "o", color=BLUE, ms=10, zorder=5)
    ax.plot([i - first for i, _ in necks], [p for _, p in necks], "o", color=BLUE, ms=7, zorder=5)
    return pts, necks


def neck_line(ax, r, first, end):
    pts = json.loads(r.points)
    nx = np.array([min(i for i, _ in pts) - 5, end])
    ny = r.neck_y0 + r.neck_slope * (nx - r.neck_x0)
    ax.plot(nx - first, ny, color=BLACK, lw=2.6, zorder=3)
    return nx - first, ny


def spread(values, gap, lo, hi):
    """箱の高さを重ならないようにずらす。"""
    order = np.argsort(values)
    y = np.array(values, float)[order]
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + gap)
    y -= max(0, y[-1] - hi)
    for i in range(len(y) - 2, -1, -1):
        y[i] = min(y[i], y[i + 1] - gap)
    out = np.empty(len(y))
    out[order] = y
    return out


def entry_picture(n, r, path):
    base, t = BASE[r.ptf], int(r.decision_i)
    assert str(base.t.iloc[t]) == r.decision_open_utc and abs(base.c.iloc[t] - r.entry) < 0.002
    pts = json.loads(r.points)
    first = max(0, min(t - 95, min(i for i, _ in pts) - 12))
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    word = "売り" if r.side == "short" else "買い"
    fig, ax = frame(f"{n}番 {word}　③ 入る所({TFNAME[r.ptf]})")
    candles(ax, d)
    band(ax, r)
    shape_of(ax, r, base, first)
    nx, ny = neck_line(ax, r, first, t)
    ylo = min(d.l.min(), r.entry, r.stop)
    yhi = max(d.h.max(), r.entry, r.stop)
    span = yhi - ylo
    near = ylo - span <= r.target <= yhi + span
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    if r.line_ok:
        ylo, yhi = min(ylo, r.line_lo), max(yhi, r.line_hi)
    span = yhi - ylo
    ylim = (ylo - span * 0.14, yhi + span * 0.14)
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    right = last + len(d) * 0.62
    ax.set_xlim(-2, right)
    if r.line_ok:
        line_band(ax, r)
        ax.text(0, r.line_lo - step * 0.012, line_word(r), color=PURPLE, fontsize=15, va="top", zorder=8,
                bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    x_from = last - 18
    ax.hlines(r.stop, x_from, right, color=RED, lw=3.5, zorder=6)
    tshow = r.target if near else (ylim[1] - step * 0.04 if r.target > r.entry else ylim[0] + step * 0.04)
    if near:
        ax.hlines(r.target, x_from, right, color=GREEN, lw=3.5, zorder=6)
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    arrow = "" if near else (" ↑上" if r.target > r.entry else " ↓下")
    ys = spread([r.stop, r.entry, tshow], step * 0.085, ylim[0] + step * 0.05, ylim[1] - step * 0.05)
    xr = right - len(d) * 0.015
    box(ax, xr, ys[0], f"損切り {r.stop:.3f}", RED, ha="right")
    box(ax, xr, ys[2], f"利確 {r.target:.3f}{arrow}", GREEN, ha="right", fill=not near)
    ax.annotate(f"{word} {r.entry:.3f}", (last + 0.8, r.entry), xytext=(xr, ys[1]), fontsize=19, color="white",
                ha="right", va="center", zorder=10, bbox=dict(fc=BLACK, ec=BLACK, pad=5),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=3))
    i = 0 if nx[0] > 0 else None
    xn = max(nx[0], 0.5)
    yn = r.neck_y0 + r.neck_slope * (xn + first - r.neck_x0)
    ax.text(xn, yn + step * 0.012, "ネック", color=BLACK, fontsize=14, va="bottom", zorder=8,
            bbox=dict(fc="white", ec="none", pad=1, alpha=0.8))
    dates(ax, d, "%-d日%H:%M")
    save(fig, path)


# ---------------------------------------------------------------- 問いの絵
def two(title):
    fig, axes = plt.subplots(1, 2, figsize=(12, 7.4), dpi=150)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.77, bottom=0.10, wspace=0.05)
    fig.suptitle(title, fontsize=38, y=0.965)
    for ax in axes:
        clean(ax)
    return fig, axes


def window(r, T, lead):
    """時刻 T に確定した足まで。型の左に lead 本。"""
    base = BASE[r.ptf]
    t = int(np.searchsorted(base.end.values, np.datetime64(T), side="right") - 1)
    pts = json.loads(r.points)
    assert max(i for i, _ in pts) <= t
    first = max(0, min(i for i, _ in pts) - lead)
    return base, base.iloc[first:t + 1].reset_index(drop=True), first, t


def q1(r5, r15, path):
    T = max(pd.Timestamp(r5.decision_close_utc), pd.Timestamp(r15.decision_close_utc))
    T = pd.Timestamp(r15.decision_close_utc)
    fig, axes = two("どちらが、あなたの言う型ですか？")
    wins = []
    for ax, r, name in zip(axes, (r5, r15), ("左　5分足の型", "右　15分足の型")):
        base, d, first, t = window(r, T, 14)
        candles(ax, d)
        pts, necks = shape_of(ax, r, base, first, lw=5)
        span = pts[-1][0] - min(i for i, _ in pts)
        hours = (base.end.iloc[int(r.break_i)] - base.t.iloc[min(i for i, _ in pts)]) / pd.Timedelta("1h")
        word = f"約{hours:.0f}時間" if hours >= 1.5 else "約1時間"
        ax.set_title(f"{name}\n(型の長さ {word})", fontsize=28, pad=10)
        neck_line(ax, r, first, t)
        ax.set_xlim(-1, len(d) + 1)
        dates(ax, d, "%-m/%-d %H:%M", 14)
        wins.append((base, d, first))
    (_, dl, _), (bb, dr, fr) = wins
    a = int(np.searchsorted(bb.t.values, dl.t.iloc[0].to_datetime64())) - fr
    part = dr.iloc[max(a, 0):]
    ax = axes[1]
    y0, y1 = dl.l.min(), dl.h.max()
    ax.add_patch(plt.Rectangle((max(a, 0) - 0.5, y0), len(part), y1 - y0, fill=False, ec=RED, lw=3, ls="--", zorder=8))
    ax.text(len(dr) - 1, y0 - (dr.h.max() - dr.l.min()) * 0.02, "左の図はこの中", color=RED, fontsize=20,
            ha="right", va="top", zorder=9, bbox=dict(fc="white", ec=RED, lw=2, pad=3))
    lo, hi = min(dr.l.min(), y0), max(dr.h.max(), y1)
    ax.set_ylim(lo - (hi - lo) * 0.12, hi + (hi - lo) * 0.10)
    fig.text(0.5, 0.012, "同じ日の同じ時までのチャートです。青い線が型、黒い線がネック。", ha="center", fontsize=17)
    save(fig, path)


def q2(a, b, path):
    base, t = BASE[b.ptf], int(b.decision_i)
    ta = int(a.decision_i)
    pts = json.loads(b.points)
    first = max(0, min(i for i, _ in pts) - 14)
    d = base.iloc[first:t + 1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 8.6), dpi=150)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.86, bottom=0.135)
    fig.suptitle("どこで入りますか？", fontsize=42, y=0.965)
    clean(ax)
    candles(ax, d)
    shape_of(ax, b, base, first, lw=5)
    neck_line(ax, b, first, t)
    lo, hi = d.l.min(), d.h.max()
    step = hi - lo
    ax.set_ylim(lo - step * 0.28, hi + step * 0.28)
    ax.set_xlim(-2, len(d) + 8)
    short = b.side == "short"
    u = -1 if short else 1
    iu = max(i for i, _ in pts)                                # 右肩・2番目の底
    iu = min(iu + 2, int(b.break_i) - 1)
    ax.set_xlim(-2, len(d) + 16)
    marks = (("ア", ta, base.c.iloc[ta], -10, 0.20 * u), ("イ", t, base.c.iloc[t], 10, 0.02 * u),
             ("ウ", iu, base.c.iloc[iu], 6, -0.22 * u))
    for name, i, price, dx, dy in marks:
        x = i - first
        ax.plot([x], [price], "o", ms=20, mfc="none", mec=RED, mew=4, zorder=9)
        ax.annotate(name, (x, price), xytext=(x + dx, price + dy * step), fontsize=40, color="white",
                    ha="center", va="center", zorder=10, bbox=dict(boxstyle="circle", fc=RED, ec=RED),
                    arrowprops=dict(arrowstyle="->", color=RED, lw=3, shrinkB=12))
    ax.text(1, b.neck_y0 + b.neck_slope * (first - b.neck_x0) + step * 0.012, "ネック", fontsize=20, va="bottom")
    dates(ax, d, "%-m/%-d %H:%M", 15)
    fig.text(0.5, 0.015, "ア: ネックを抜けた直後　　イ: ネックまで戻って、また進んだ所\nウ: ネックを抜ける前(2番目の底・右肩)",
             ha="center", fontsize=20)
    save(fig, path)


def q3(left, right, path):
    fig, axes = two("右でも入りますか？")
    for ax, r, name in zip(axes, (left, right), ("左　型が「前の安値の線」の所", "右　帯の中だが、線がない")):
        base, t = BASE[r.ptf], int(r.decision_i)
        pts = json.loads(r.points)
        first = max(0, min(i for i, _ in pts) - 30)
        d = base.iloc[first:t + 1].reset_index(drop=True)
        candles(ax, d)
        shape_of(ax, r, base, first, lw=5)
        neck_line(ax, r, first, t)
        lo, hi = d.l.min(), d.h.max()
        if r is left:
            lo, hi = min(lo, r.line_lo), max(hi, r.line_hi)
        step = hi - lo
        ax.set_ylim(lo - step * 0.14, hi + step * 0.22)
        ax.set_xlim(-1, len(d) + len(d) * 0.16)
        blo, bhi = band(ax, r)
        y0, y1 = max(blo, lo - step * 0.14), min(bhi, hi + step * 0.22)
        box(ax, len(d) * 1.02, y0 + (y1 - y0) * 0.75, "帯", "#8a6500", fs=22)
        if r is left:
            line_band(ax, r)
            ax.text(0, r.line_hi + step * 0.03, "前の安値の線", color=PURPLE, fontsize=24, va="bottom", zorder=9,
                    bbox=dict(fc="white", ec=PURPLE, lw=2, pad=3))
        ax.set_title(name, fontsize=26, pad=14)
        dates(ax, d, "%-m/%-d %H:%M", 14)
    fig.text(0.5, 0.012, "黄色が帯(戻りを待つ場所)、青が型、黒がネック。紫が線。左右は別の日です。", ha="center", fontsize=17)
    save(fig, path)


# ---------------------------------------------------------------- 場面を選ぶ
def reasons(r):
    out = []
    if "確認足" in r.other:
        out.append("抜けた次の足に勢いがない")
    if "壁" in r.other:
        out.append("上の足の線(日足・週足・切りのいい数字)がすぐ先にある")
    if "急変" in r.other:
        out.append("急な値動きの直後")
    if "158" in r.other:
        out.append("158円より上の買い")
    if not r.rr_ok:
        out.append(f"利確までが短い(損切りの{max(r.ratio, 0):.1f}倍。2倍ほしい)")
    return out


def scenes(c):
    passing = pd.concat([pick(c[c.ptf == p], False) for p in TFS])
    ok = c[c.band_ok & c.ratio.ge(0)].copy()          # 型が押しの底を含む。損切りが入値の逆側の壊れた行は除く
    ok = ok.sort_values(["decision_i", "entry_kind"]).drop_duplicates(["ptf", "side", "decision_close_utc"])
    keys = set(zip(passing.ptf, passing.decision_i, passing.side))
    rest = ok[[k not in keys for k in zip(ok.ptf, ok.decision_i, ok.side)]]
    r15 = rest[rest.ptf == "P15"]
    p5 = rest[rest.ptf == "P5"].copy()
    need = 20 - len(passing) - len(r15)
    # 年・向き・入り方の組から順に1つずつ(同じ押し目は後回し)
    p5["year"] = p5.decision_close_utc.str[:4]
    p5["dup"] = p5.duplicated(["side", "fib_end_utc", "entry_kind"])
    p5["turn"] = p5.groupby(["dup", "year", "side", "entry_kind"]).cumcount()
    p5 = p5.sort_values(["dup", "turn", "decision_close_utc"]).head(need)
    out = pd.concat([passing, r15, p5.drop(columns=["year", "dup", "turn"])])
    out = out.assign(passed=[k in keys for k in zip(out.ptf, out.decision_i, out.side)])
    return out.sort_values(["passed", "decision_close_utc"], ascending=[False, True]).reset_index(drop=True)


def main():
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    c = pd.read_csv(OUT / "cand.csv").fillna({"other": ""})
    for old in OUT.glob("*.png"):
        old.unlink()

    def one(ptf, pid, kind):
        x = c[(c.ptf == ptf) & (c.pattern_id == pid) & (c.entry_kind == kind)]
        return next(x.itertuples())

    def at(ptf, pid, when):
        x = c[(c.ptf == ptf) & (c.pattern_id == pid) & (c.decision_close_utc == when)]
        return next(x.itertuples())

    a5 = c[(c.ptf == "P5") & (c.side == "long") & (c.decision_close_utc == "2023-05-15 20:55:00")].iloc[0]
    a15 = c[(c.ptf == "P15") & (c.side == "long") & (c.decision_close_utc == "2023-05-15 20:45:00")].iloc[0]
    q1(a5, a15, OUT / "q1.png")
    # 点検役の直し: 前の例(long-double-100990)はアとイが2本しか離れず、同じ所に見えた
    q2(one("P5", "long-double-248344", "A"), one("P5", "long-double-248344", "B"), OUT / "q2.png")
    # 点検役の直し: 前の右の例(short-hs-68173)は型が帯の下に見えて、題「帯の中」と合わなかった
    q3(one("P15", "short-hs-14909", "A"), one("P5", "short-hs-242159", "B"), OUT / "q3.png")

    df = scenes(c)
    img = lambda p: "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    rows, cards = [], {True: [], False: []}
    for n, r in enumerate(df.itertuples(), 1):
        files = [OUT / f"{n:02d}_{k}.png" for k in ("big", "mid", "entry")]
        big_picture(n, r, files[0])
        middle_picture(n, r, files[1])
        entry_picture(n, r, files[2])
        when = jst(r.decision_close_utc)
        side = "売り" if r.side == "short" else "買い"
        how = "抜けてすぐ(ア)" if r.entry_kind == "A" else "戻ってから(イ)"
        why = [] if r.passed else reasons(r)
        rows.append(dict(number=n, passed=r.passed, pattern_timeframe=TFNAME[r.ptf], time_utc=r.decision_close_utc,
                         time_japan=when.strftime("%Y-%m-%d %H:%M"), side=side, entry_type=r.entry_kind,
                         pattern=r.pattern, pattern_hours=r.pat_hours, height_pips=r.height_pips, entry=r.entry,
                         stop=r.stop, target=r.target, stop_pips=r.stop_pips, target_over_stop=r.ratio,
                         line=bool(r.line_ok), why_not="・".join(why),
                         big_picture=files[0].name, middle_picture=files[1].name, entry_picture=files[2].name))
        gap = max(np.diff([BASE[r.ptf].t.iloc[i] for i, _ in sorted(json.loads(r.points) + json.loads(r.neck_points))]))
        weekend = gap > np.timedelta64(30, "h")
        warn = '<p class="why">おかしい形：週末をまたいだ値段の飛びを、型と読んでいます。</p>' if weekend else ""
        rows[-1]["weekend_gap_in_pattern"] = bool(weekend)
        note = warn if r.passed else warn + f'<p class="why">この決まりでは入らない：{"、".join(why)}</p>'
        cards[bool(r.passed)].append(
            f'<section><h3><b>{n}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{side}</span></h3>'
            f'<p>型は{TFNAME[r.ptf]}の{r.pattern}。入り方は{how}。</p>{note}'
            + "".join(f'<img loading="lazy" alt="{n}番 {a}" src="{img(p)}">'
                      for a, p in zip(("大きく見た図", "中くらいの図", "入る所"), files))
            + "</section>")
    pd.DataFrame(rows).to_csv(OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    n_ok, n_ng = len(cards[True]), len(cards[False])
    counts = json.loads((OUT / "counts.json").read_text(encoding="utf-8"))
    tr = "".join(
        f"<tr><td>{'5分' if k.startswith('P5') else '15分'}</td><td>{'要る' if k.endswith('lineon') else '要らない'}</td>"
        f"<td>{v['A']}</td><td>{v['B']}</td></tr>" for k, v in counts.items())
    q = lambda i, ask: (f'<section><h2>質問{i}</h2><img alt="質問{i}" src="{img(OUT / f"q{i}.png")}">'
                        f'<p class="ask">{ask}</p></section>')
    html = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所の作り直し(7回目)</title><style>
body{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}
.tag{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}
section{background:#fff;margin:16px 0;padding:8px;border-radius:8px}
img{width:100%;height:auto;display:block;margin:8px 0;border:1px solid #ddd}
h1{font-size:23px}h2{font-size:21px;margin:4px}h3{font-size:19px;margin:4px}h3 span{background:#111;color:#fff;padding:0 10px}
.ask{font-size:23px;text-align:center;font-weight:bold;margin:6px}.why{color:#b00000;font-weight:bold}
table{border-collapse:collapse;width:100%;background:#fff}td,th{border:1px solid #999;padding:4px;text-align:center}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用</div>
<p><b>成績は計算していません。</b>勝ったか負けたかは、調べても見てもいません。絵は、入ると決めた時までで切っています。</p>
<h1>""" + f"入る所を作り直したら、場面は{n_ok}個でした" + """</h1>
<p>ドル円、2022年1月〜2025年6月(3年半)。少なすぎます。その1個も形がおかしいです。作り直しはまだ終わっていません。次の3つを教えてください。</p>
""" + q(1, "左 ・ 右") + q(2, "ア ・ イ ・ ウ") + q(3, "入る ・ 入らない") + f"""
<section><h2>場面の数(3年半)</h2>
<table><tr><th>型の足</th><th>線</th><th>抜けてすぐ(ア)</th><th>戻ってから(イ)</th></tr>{tr}</table>
<p>減った一番の理由は3つです。<br>
1. 型が、押しの一番底(戻りの一番上)にできていない。<br>
2. すぐ先に前の山(谷)があって、利確までが短い。<br>
3. 前からある決まり(抜けた次の足の勢い・上の足の線が近い)で落ちる。</p></section>
<section><h2>AIが決めた所(あなたの資料に無い)</h2>
<p>・帯は半分戻りから8割弱まで。押しの一番底がそこにあり、型がその底を含むこと。<br>
・線は、型の一番下(上)から入る値段までの間にあること。少しの余裕あり。<br>
・利確の「前の山(谷)」は4時間足で数える。<br>
・戻りの深さは、ネックから内側へ入った分で測る。戻りを待つのは型の足24本まで。<br>
・15分足の型では、損切りの幅も15分足で決める。</p></section>
<section><h2>別の点検役が見た結果</h2>
<p>・数は走らせ直して同じでした。先の値動きは使っていません(6か所で確かめました)。<br>
・前の24個より良くなった所：型が押しの底(戻りの上)にある。型が長くなった(まん中 約5時間。前は約2時間)。<br>
・まだおかしい所：通った1番は週末の値段の飛び。普通に見える形(2・8・10・19・20番)は、決まりで全部落ちている。<br>
・形がおかしい番号：1・5・7(週末の飛び)、9(小さすぎ)、12・15・18(急な値動きの1本を型にしている)、3・16(ネックから離れて追いかけている)。<br>
・質問2と質問3の絵は、分かりやすい場面に取り替えました。質問3は左が15分足、右が5分足です。</p></section>
<h2>全部の決まりを通った場面({n_ok}個)</h2>{''.join(cards[True])}
<h2>型は底にあるのに、ほかの決まりで落ちた場面({n_ng}個)</h2>
<p>ここは「入らない」場面です。何が落としているかを見るための絵です。時刻は日本時間。<br>
黄色＝帯(濃い所が半分〜6割の戻り、薄い所が8割弱まで)。青＝型。黒＝ネック。紫＝線。赤＝損切り。緑＝利確。</p>
{''.join(cards[False])}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows)[["number", "passed", "pattern_timeframe", "time_utc", "side", "entry_type", "line", "why_not"]].to_string(index=False))
    print(n_ok, n_ng, "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
