"""round16 の絵と所有者のページ(描き方は code_round15/A/plain.py)。変えたのは: 題から向きの文を外した、ページは絵だけ、wait.html。
どの絵も判断の足まで(save の中で1分足と突き合わせる)。成績は計算しない。使い方: python run16.py report してから python plain16.py
"""
import base64
import io
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from PIL import Image

import finder as F
import run16 as R
from common import REPO

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

PAGE = REPO / "docs/research/big_wave/repro/index.html"   # big_wave: 出力先だけ変えた
WAIT = REPO / "docs/research/big_wave/repro/wait.html"
PNG = F.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
N_DRAW = 15
N_WAIT = 6
DPI = 100
AXH = 6 * 0.82 * 72          # 絵の中の高さ(ポイント)
BARS = F.all_bars(F.params())
NAME = {"M1": "1分足", "M5": "5分足", "M15": "15分足", "M30": "30分足", "H1": "1時間足", "H4": "4時間足", "D": "日足"}
KIND = {"A": "抜けてすぐ", "B": "戻ってから"}
FMT = {"H1": "%-m/%-d", "M15": "%-m/%-d %H時", "M5": "%-d日%H:%M", "M1": "%-d日%H:%M"}


def jst(t):
    return pd.Timestamp(t) + pd.Timedelta("9h")


DRAWN = {}
CHECKS = []
M1 = BARS["M1"]
M1T = M1.t.values


def check(fig, path):
    """絵に描かれたろうそく足を絵の部品から読み戻し、判断の時より前の1分足だけから作った値と全部合うかを見る。"""
    ax = fig.axes[0]
    d, when = DRAWN.pop(ax), pd.Timestamp(CHECKS[-1]["decision_utc"])
    seg = ax.collections[0].get_segments()                       # ひげ(最初に描いた物)
    body = [p for p in ax.containers[0]]
    assert len(seg) == len(body) == len(d)
    lo = np.array([s[0][1] for s in seg])
    hi = np.array([s[1][1] for s in seg])
    stop = int(np.searchsorted(M1T, np.datetime64(when)))       # 判断の時より前の1分足だけ
    a = np.searchsorted(M1T[:stop], d.t.values)
    assert (np.diff(a) > 0).all() and a[-1] < stop, path
    assert np.allclose(np.maximum.reduceat(M1.h.values[:stop], a), hi) and np.allclose(np.minimum.reduceat(M1.l.values[:stop], a), lo), path
    o = M1.o.values[a]
    c = M1.c.values[np.r_[a[1:], stop] - 1]
    top = np.array([p.get_y() + p.get_height() for p in body])
    bot = np.array([p.get_y() for p in body])
    assert np.allclose(bot, np.minimum(o, c)) and np.allclose(top, np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.001)), path
    assert abs(seg[-1][0][0] - (len(d) - 1)) < 1e-9
    last_minute = pd.Timestamp(M1T[stop - 1])
    assert last_minute < when
    CHECKS[-1].update({path.stem.rsplit("_", 1)[1] + "_candles": len(d),
                       path.stem.rsplit("_", 1)[1] + "_last_minute_utc": str(last_minute)})


def candles(ax, d):
    DRAWN[ax] = d
    x = np.arange(len(d))
    up = d.c.values >= d.o.values
    ax.vlines(x, d.l.values, d.h.values, color="#999999", lw=0.9, zorder=2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, 0.001), bottom=np.minimum(d.o, d.c).values,
           width=0.72, color=np.where(up, "#ffffff", "#b4b4b4"), edgecolor="#999999", lw=0.5, zorder=2)


def frame(title):
    fig, ax = plt.subplots(figsize=(6, 6), dpi=DPI)
    head = title.split("\n")[0]
    fig.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.07)
    fig.suptitle(title, fontsize=20 if len(head) <= 22 else (17 if len(head) <= 27 else 15), y=0.975, linespacing=1.3)
    for s in ax.spines.values():
        s.set_color("#cccccc")
    ax.set_yticks([])
    return fig, ax


def dates(ax, d, fmt):
    pos = [int((len(d) - 1) * f) for f in (0.08, 0.5, 0.92)]
    ax.set_xticks(pos, [jst(d.t.iloc[i]).strftime(fmt) for i in pos], fontsize=13, color="#777777")
    ax.tick_params(length=0)


def box(ax, x, y, text, color, fs=18, ha="left", va="center", fill=False, z=10):
    ax.text(x, y, text, color="white" if fill else color, fontsize=fs, ha=ha, va=va, zorder=z,
            bbox=dict(fc=color if fill else "white", ec=color, lw=2, pad=3))


def save(fig, path):
    check(fig, path)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(128, dither=Image.Dither.NONE).convert("RGB").save(path, "WEBP", lossless=True, method=6)


def level(r, f):
    return r.wave_end - f * (r.wave_end - r.wave_start)


def band(ax, r):
    for a, b, al in ((.382, .50, .16), (.50, .618, .40), (.618, .786, .16)):
        y0, y1 = sorted([level(r, a), level(r, b)])
        ax.axhspan(y0, y1, color=BAND, alpha=al, lw=0, zorder=1)
    return sorted([level(r, .382), level(r, .786)])


def upto(r, entry_tf, tf):
    """判断の時までに確定した足 + できかけの足(入る足の判断の足まで)。"""
    base, t = BARS[entry_tf], int(r.i)
    close = base.end.values[t]
    d = BARS[tf].iloc[:int(np.searchsorted(BARS[tf].end.values, close, side="right"))]
    s = int(np.searchsorted(base.t.values, d.end.values[-1]))
    part = base.iloc[s:t + 1]
    d = d[["t", "o", "h", "l", "c"]].iloc[-2400:]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(t=part.t.iloc[0], o=part.o.iloc[0], h=part.h.max(),
                                             l=part.l.min(), c=part.c.iloc[-1])])])
    return d.reset_index(drop=True), int(np.searchsorted(BARS[tf].end.values, close, side="right"))


def marks(ax, r, x, ylim, blo, bhi):
    """「いまここ」(短い矢印)と「帯」の字。重ならない側を選ぶ。"""
    sg = 1 if r.side == "long" else -1
    ppp = AXH / (ylim[1] - ylim[0])
    at = lambda y: (y - ylim[0]) * ppp
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    by = float(np.clip(np.clip(level(r, .559), y0, y1), ylim[0] + 16 / ppp, ylim[1] - 16 / ppp)) if y1 > y0 else None
    dys = [-sg * 45, sg * 45, -sg * 85, sg * 85]
    ok = [v for v in dys if 16 < at(r.entry) + v < AXH - 16 and (by is None or abs(at(r.entry) + v - at(by)) > 34)]
    dy = ok[0] if ok else dys[0]
    if by is not None:
        box(ax, x + (ax.get_xlim()[1] - x) * 0.45, by, "帯", "#8a6500", 17, ha="center")
    ax.plot([x], [r.entry], "o", color=BLACK, ms=9, zorder=9)
    ax.annotate("いまここ", (x, r.entry), xytext=(38, dy), textcoords="offset points", fontsize=17, ha="center",
                va="center", zorder=11, bbox=dict(fc="white", ec=BLACK, lw=2, pad=3),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.2, shrinkA=0, shrinkB=4))


def side_words(r):
    long = r.side == "long"
    return ("買い" if long else "売り"), ("上げ" if long else "下げ"), ("押しの底" if long else "戻りの上")


def big_picture(head, ladder, r, path):
    wave, entry, _, _ = F.LADDERS[ladder]
    d, closed = upto(r, entry, wave)
    cut_off = closed - min(closed, 2400)          # d の先頭が全体の何本目か
    i0, i1 = int(r.wave_start_h4) - cut_off, int(r.wave_end_h4) - cut_off
    first = max(0, min(len(d) - 120, i0 - 10))
    d = d.iloc[first:].reset_index(drop=True)
    x0, x1, last = i0 - first, i1 - first, len(d) - 1
    long = r.side == "long"
    assert 0 <= x0 < x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002, ("start", head)
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002, ("end", head)
    _, way, _ = side_words(r)
    fig, ax = frame(f"{head}　① 大きく見た図({NAME[wave]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.12
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + len(d) * 0.30)
    marks(ax, r, last, ylim, blo, bhi)
    k = x0 + (x1 - x0) * 0.4
    y = r.wave_start + (r.wave_end - r.wave_start) * 0.4
    box(ax, min(max(k, len(d) * 0.17), len(d) * 0.85), y, f"大きい{way}", BLUE, fs=16, ha="center")
    dates(ax, d, FMT[wave] if wave in FMT else "%-m/%-d")
    save(fig, path)


def turn_words(ladder, r):
    return f"{NAME[F.LADDERS[ladder][3]]}は向きを{'変えた後' if r.mid_turned else '変える前'}"


def middle_picture(head, ladder, r, path):
    _, entry, _, mid = F.LADDERS[ladder]
    d = upto(r, entry, mid)[0]
    d = d.iloc[max(0, len(d) - 120):].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = frame(f"{head}　② 中くらいの図({NAME[mid]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.14
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + max(34, len(d) * 0.28))
    marks(ax, r, last, ylim, blo, bhi)
    dates(ax, d, FMT[mid])
    save(fig, path)


def spread(values, gap, lo, hi):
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


def entry_picture(head, ladder, r, path):
    """1つ目の入り(判断の足)まで描く。入る印はそれ1つ。"""
    entry = F.LADDERS[ladder][1]
    base = BARS[entry]
    t = int(r.i)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    lo_i, nk, q = int(r.low_i), int(r.neck_i), int(r.low2_i)
    p1 = int(r.test1_i)
    first = max(0, min(t - 90, lo_i - 30, nk - 12, p1 - 15))
    d = base.iloc[first:t + 1].reset_index(drop=True)          # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    word, _, bottom = side_words(r)
    ext = base.l if long else base.h
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < 0.002 and abs((base.h if long else base.l).iloc[nk] - r.neck) < 0.002, head
    fig, ax = frame(f"{head}　③ 入る所({NAME[entry]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.g1 <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    ylim = (ylo - span * (0.24 if long else 0.30), yhi + span * (0.30 if long else 0.24))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = AXH / step
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    assert y1 > y0, ("帯が絵の外", head)
    box(ax, len(d) * 0.01, y1 - 13 / ppp if y1 - y0 > 30 / ppp else (y0 + y1) / 2, "帯", "#8a6500", 17)
    xa = max(min(p1, lo_i) - first - 3, 0)
    ax.hlines(r.neck, xa, last + 2, color=BLACK, lw=3.5, zorder=5)
    ax.plot([nk - first], [r.neck], "o", color=BLACK, ms=10, mec="white", mew=1.5, zorder=8)
    ax.text(last + len(d) * 0.03, r.neck, "ネック", fontsize=18, zorder=8, ha="left", va="center",
            bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    x = lo_i - first
    ax.plot([x], [low], "o", ms=13, color=BLUE, mec="white", mew=2, zorder=9)
    ax.text(min(max(x, len(d) * 0.14), last * 0.88), low - 16 / ppp * sg, bottom, color=BLUE,
            fontsize=17, ha="center", va="top" if long else "bottom", zorder=9,
            bbox=dict(fc="white", ec=BLUE, lw=1.5, pad=2))
    assert first <= p1 < nk < q <= t - 3 and q - p1 >= 6 and 12 <= int(r.span) <= 136, head
    for mark, i in (("1", p1), ("2", q)):                      # 2回の試し
        ax.plot([i - first], [ext.iloc[i]], "o", ms=12, color="#ff8c00", mec="black", mew=1.5, zorder=10)
        side = -1 if mark == "1" else 1                        # 数字は点の横(下の字と重ならない)
        ax.annotate(mark, (i - first, ext.iloc[i]), xytext=(side * 15, 0), textcoords="offset points",
                    color="black", fontsize=17, ha="center", va="center", zorder=10)
    x_from = last - len(d) * 0.07
    ax.hlines(r.stop, x_from, right, color=RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=GREEN, lw=3.5, zorder=6)
    tshow = r.g1 if near else (ylim[1] if r.g1 > r.entry else ylim[0])
    edge = step * 0.045
    ys = spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    box(ax, xr, ys[0], f"損切り {r.stop:.3f}", RED, ha="right", fs=18)
    arrow = "" if near else (" ↑上" if r.g1 > r.entry else " ↓下")
    box(ax, xr, ys[1], f"利確 {r.g1:.3f}{arrow}", GREEN, ha="right", fill=not near, fs=18)
    # 入る所の矢印(短く)。利確の字に当たる時は左へ逃がす
    dx, dy = 52, sg * 50
    if abs((ys[1] - r.entry) * ppp - dy) < 60:
        dx = -150
    ax.plot([last], [r.entry], "o", color=BLACK, ms=9, zorder=10)
    ax.annotate(f"{KIND[r.kind]}で{word}\n{r.entry:.3f}", (last, r.entry), xytext=(dx, dy), textcoords="offset points",
                fontsize=17, color="white", ha="center", va="center", zorder=11, bbox=dict(fc=BLACK, ec=BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    dates(ax, d, FMT[entry])
    save(fig, path)


TITLE = {"L0": "大きい波(4時間足)で入る所", "L1": "細かい版(1時間足の波)", "L3": "もっと細かい版(15分足の波)"}
TAG = "観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません"
KINDS = ("big", "mid", "entry")
ALTS = ("大きく見た図", "中くらいの図", "入る所")
CSS = """body{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}
.tag{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}
section{background:#fff;margin:16px 0;padding:8px;border-radius:8px}
img{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ddd}
h2{font-size:20px}h3{font-size:18px;margin:12px 4px 4px}h3 span{background:#111;color:#fff;padding:0 10px}p{margin:6px 4px}
.two{display:flex;flex-wrap:wrap;gap:8px}.two>div{flex:1 1 320px}.two b{font-size:22px}"""


def html_page(title, body, css=""):
    return (f'<!DOCTYPE html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{title}</title><style>\n{CSS}{css}\n</style></head><body>\n<div class="tag">{TAG}</div>\n{body}\n</body></html>\n')


def img(p, alt):
    return f'<img loading="lazy" alt="{alt}" src="data:image/webp;base64,{base64.b64encode(p.read_bytes()).decode()}">'


def scenes(ladder, n=R.BASE_N, w2=1):
    """場面ごとの1回目の入り(時刻の順)。"""
    return R.firsts(R.load(ladder, n, w2, 0))


def draw(ladder, r, stem, head, page, label, rows):
    files = [PNG / f"{stem}_{x}.webp" for x in KINDS]
    CHECKS.append(dict(page=page, ladder=ladder, number=label, entry_type=r.kind, decision_utc=r.time))
    big_picture(head, ladder, r, files[0])
    middle_picture(head, ladder, r, files[1])
    entry_picture(head, ladder, r, files[2])
    rows.append(dict(**CHECKS[-1], time_japan=jst(r.time).strftime("%Y-%m-%d %H:%M"), side=side_words(r)[0], form=r.form,
                     bars_from_extreme=int(r.i - r.low_i), edge_only=bool(r.edge_only), entry=r.entry, stop=r.stop, target=r.g1,
                     stop_pips=r.stop_pips, target_over_stop=r.rr1,
                     **{x + "_picture": "pictures/" + f.name for x, f in zip(KINDS, files)}))
    return files


def day(r):
    return f"{jst(r.time):%Y年%-m月%-d日}"


def main_page(rows):
    number, secs = 0, []
    for ladder, label in TITLE.items():
        s = scenes(ladder)
        total = len(s)
        picked = list(range(total)) if ladder == "L0" or total <= N_DRAW else [int((j + .5) * total / N_DRAW) for j in range(N_DRAW)]
        cards = []
        for idx in picked:
            r = next(s.iloc[[idx]].itertuples())
            number += 1
            word = side_words(r)[0]
            files = draw(ladder, r, f"{ladder}_{idx + 1:03d}", f"{number}番 {word}", "index", number, rows)
            rows[-1].update(scene_in_ladder=idx + 1, scenes_in_ladder=total)
            cards.append(f'<section><h3><b>{number}番</b> {day(r)} <span>{word}</span></h3>'
                         + "".join(img(p, f"{number}番 {a}") for a, p in zip(ALTS, files)) + "</section>")
        secs.append(f'<h2>{label}</h2>' + "".join(cards))
    top = ("<p>1枚目は大きな流れ(青い線)と、戻りの帯(黄色)です。<br>\n"
           "2枚目は同じ所を一段細かい足で見た図です。<br>\n"
           "3枚目は入る所(黒い点)、損切り(赤)、利確(緑)、2回試した所(橙の1と2)です。<br>\n"
           "番号ごとに、自分なら入るは○、入らないは×を教えてください。</p>")
    PAGE.write_text(html_page("入る所 16回目", top + "".join(secs) + '<p><a href="wait.html">「早い」と「待った」を比べる</a></p>'), encoding="utf-8")
    return number


def wait_page(rows):
    early, late = scenes("L0", 0, 1), scenes("L0", R.BASE_N, 1)
    later = {(r.side, r.end_i): r for r in late.itertuples()}
    both = [(e, later[(e.side, e.end_i)]) for e in early.itertuples() if e.i - e.low_i < R.BASE_N and (e.side, e.end_i) in later]
    same = [(e, l) for e, l in both if e.low_i == l.low_i]           # 同じ底(天井)からの早いと遅いだけを比べる
    assert all(l.i > e.i for e, l in same)
    picked = list(range(len(same))) if len(same) <= N_WAIT else [int((j + .5) * len(same) / N_WAIT) for j in range(N_WAIT)]
    cards = []
    for n, idx in enumerate(picked, 1):
        cols = []
        for r, word, key in ((same[idx][0], "早い", "early"), (same[idx][1], "待った", "late")):
            files = draw("L0", r, f"wait_{n}_{key}", f"比べ{n} {word}　{side_words(r)[0]}", "wait", f"{n}-{word}", rows)
            cols.append(f"<div><b>「{word}」</b>" + "".join(img(p, f"比べ{n} {word} {a}") for a, p in zip(ALTS, files)) + "</div>")
        r = same[idx][0]
        cards.append(f'<section><h3><b>比べ{n}</b> {day(r)} <span>{side_words(r)[0]}</span></h3><div class="two">{"".join(cols)}</div></section>')
    top = "<p>同じ戻りで、早く入る形と、待ってから入る形です。<br>\nどちらが自分の入り方に近いか、番号ごとに教えてください。</p>"
    WAIT.write_text(html_page("早いと待った", top + "".join(cards) + '<p><a href="index.html">戻る</a></p>', "body{max-width:1100px}"), encoding="utf-8")
    info = dict(early_scenes=int(len(early)), early_under_n=int((early.i - early.low_i < R.BASE_N).sum()), both=len(both),
                both_same_extreme=len(same), shown=len(picked))
    print("wait", info)
    return info


def main():
    PNG.mkdir(parents=True, exist_ok=True)   # big_wave: 出力は下書きのフォルダ
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    rows = []
    number = main_page(rows)
    wait_page(rows)
    for r in rows:
        for k in KINDS:
            assert pd.Timestamp(r[k + "_last_minute_utc"]) < pd.Timestamp(r["decision_utc"])
    pd.DataFrame(rows).to_csv(F.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows)[["page", "ladder", "number", "time_japan", "side", "entry_type", "bars_from_extreme", "stop_pips", "edge_only"]].to_string(index=False))
    print("scenes", number, "pictures", len(rows) * 3, "all candles match 1-minute data before decision: OK",
          "page MB", PAGE.stat().st_size / 1e6, "wait MB", WAIT.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
