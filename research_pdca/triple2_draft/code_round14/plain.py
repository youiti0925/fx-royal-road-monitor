"""round14 の絵とページ(描き方は code_round13/plain.py)。変えたのは:
中くらいの図に「向きが変わった」印(超えた高値・切り上げた安値・一番安い所。売りは逆)、帯の端だけの場面は題に印。どの絵も判断の足まで。
値は round14/scenes_<段>.csv(全部)と scenes_<段>_noH1.csv(向きの条件だけ外した物。比べる用)。成績は計算しない。
使い方: python run.py report してから python plain.py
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
from common import REPO

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False

PAGE = REPO / "docs/research/round14/index.html"
PNG = F.OUT / "pictures"
BLUE, RED, GREEN, BAND, BLACK = "#1457c8", "#d40000", "#0a8a2a", "#ffcc33", "#111111"
N_DRAW = 20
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
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.07)
    fig.suptitle(title, fontsize=21 if len(title) <= 22 else (18 if len(title) <= 27 else 16), y=0.965)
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


def middle_picture(head, ladder, r, path):
    _, entry, _, mid = F.LADDERS[ladder]
    d = upto(r, entry, mid)[0]
    turned = bool(r.mid_turned)
    idx = {}
    if turned:
        decision = pd.Timestamp(r.time)
        for key in ("mid_high_time", "mid_hl_time", "mid_ext_time"):
            t = pd.Timestamp(getattr(r, key))
            assert t < decision, (key, head)
            where = np.nonzero(d.t.values == np.datetime64(t))[0]
            assert len(where) == 1, (key, head)
            idx[key] = int(where[0])
    first = max(0, len(d) - 120)
    if idx:
        first = max(0, min(first, min(idx.values()) - 12))
    d = d.iloc[first:].reset_index(drop=True)
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    fig, ax = frame(f"{head}　② 中くらいの図({NAME[mid]})")
    candles(ax, d)
    blo, bhi = band(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.14
    ylim = (ylo - pad, yhi + pad)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, last + max(34, len(d) * 0.28))
    ppp = AXH / (ylim[1] - ylim[0])
    marks(ax, r, last, ylim, blo, bhi)
    if idx:
        hh, hl, ex = (idx[k] - first for k in ("mid_high_time", "mid_hl_time", "mid_ext_time"))
        base_hi, base_lo = (d.h, d.l) if long else (d.l, d.h)
        assert 0 <= hh < ex < hl <= last - 3, head
        assert abs(base_hi.iloc[hh] - r.mid_high) < 0.002 and abs(base_lo.iloc[hl] - r.mid_hl) < 0.002, head
        ax.hlines(r.mid_high, hh, last + 1, color=BLACK, lw=3, zorder=5)
        ax.plot([hh], [r.mid_high], "o", color=BLACK, ms=9, zorder=8)
        box(ax, hh, r.mid_high + sg * 18 / ppp, "この高値を超えた" if long else "この安値を割った", BLACK, fs=14, ha="center")
        ax.plot([ex], [base_lo.iloc[ex]], "o", ms=11, color=BLUE, mec="white", mew=2, zorder=9)
        ax.plot([hl], [r.mid_hl], "o", ms=13, color="#ff8c00", mec="black", mew=1.5, zorder=10)
        ax.annotate("安値を切り上げた" if long else "高値を切り下げた", (hl, r.mid_hl), xytext=(-30, -sg * 62), textcoords="offset points",
                    fontsize=14, color="#b35c00", ha="center", va="center", zorder=11, bbox=dict(fc="white", ec="#b35c00", lw=2, pad=3),
                    arrowprops=dict(arrowstyle="->", color="#b35c00", lw=2, shrinkA=0, shrinkB=8))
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


TITLE = {"L0": "4時間足の組", "L1": "1時間足の組", "L3": "15分足の組"}
ROWS_SHOW = [("base", "13回目のまま"), ("H1", "中くらいの足が向きを変えてから"), ("H2", "はっきりした肩・試しだけ"),
             ("H3", "損切りを右肩の外へ"), ("H4", "週末をまたがない"), ("noH1", "向きの条件だけ外して、ほか全部"), ("all", "全部")]


def count_tables(c):
    out = ["<table><tr><th>場面の数(3年半)</th>" + "".join(f"<th>{v}</th>" for v in TITLE.values()) + "</tr>"]
    for v, label in ROWS_SHOW:
        out.append(f"<tr><th>{label}</th>" + "".join(f"<td>{int(c[(c.ladder == k) & (c.variant == v)].scenes.iloc[0])}</td>" for k in TITLE) + "</tr>")
    return "".join(out) + "</table>"


def draw_set(ladder, version, label, rows):
    name = f"scenes_{ladder}.csv" if version == "all" else f"scenes_{ladder}_{version}.csv"
    s = pd.read_csv(F.OUT / name, encoding="utf-8-sig").sort_values(["i", "side", "kind"])
    s = s.drop_duplicates("scene").reset_index(drop=True)            # 場面ごとに1回目の入りだけ
    total = len(s)
    picked = list(range(total)) if ladder == "L0" or total <= N_DRAW else [int((j + .5) * total / N_DRAW) for j in range(N_DRAW)]
    img = lambda p: "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode()
    pre, tag = ("", "") if version == "all" else ("noH1_", "比べる ")
    cards = []
    for idx in picked:
        r = next(s.iloc[[idx]].itertuples())
        n = idx + 1
        word = side_words(r)[0]
        head = f"{tag}{n}番 {word}" + ("(帯の端)" if r.edge_only else "")
        files = [PNG / f"{pre}{ladder}_{n:03d}_{x}.webp" for x in ("big", "mid", "entry")]
        CHECKS.append(dict(version=version, ladder=ladder, number=n, scene=int(r.scene), entry_type=r.kind, decision_utc=r.time))
        big_picture(head, ladder, r, files[0])
        middle_picture(head, ladder, r, files[1])
        entry_picture(head, ladder, r, files[2])
        when = jst(r.time)
        rows.append(dict(**CHECKS[-1], time_japan=when.strftime("%Y-%m-%d %H:%M"), side=word, form=r.form, span=int(r.span),
                         edge_only=bool(r.edge_only), mid_turned=bool(r.mid_turned), entry=r.entry, stop=r.stop, target=r.g1,
                         stop_pips=r.stop_pips, target_over_stop=r.rr1, big_picture="pictures/" + files[0].name,
                         middle_picture="pictures/" + files[1].name, entry_picture="pictures/" + files[2].name))
        alts = ["大きく見た図", "中くらいの図", "入る所"]
        turn = "" if version == "all" else ("　中くらいの足は向きが変わった後。" if r.mid_turned else "　中くらいの足はまだ向きが変わっていない。")
        cards.append(
            f'<section><h3><b>{tag}{label} {n}番</b> {when:%Y年%-m月%-d日 %H:%M} <span>{word}</span></h3>'
            f'<p>入り方は「{KIND[r.kind]}」。損切りまで {r.stop_pips:.0f}pips、利確まではその {r.rr1:.1f}倍。'
            + ("<b>帯の端に触れただけ。</b>" if r.edge_only else "") + turn + "</p>"
            + "".join(f'<img loading="lazy" alt="{label} {n}番 {a}" src="{img(p)}">' for a, p in zip(alts, files))
            + "<p class=ask>この入りは　○　／　×</p></section>")
    how = (f"全部の{total}場面です。" if len(picked) == total else
           f"全部で{total}場面。時刻の順に並べて、同じ間隔で取った{len(picked)}場面です(良い物を選んでいません)。")
    return how, "".join(cards)


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    rows, main_sec, cmp_sec = [], [], []
    for ladder, label in TITLE.items():
        wave, entry, _, mid = F.LADDERS[ladder]
        how, cards = draw_set(ladder, "all", label, rows)
        main_sec.append(f'<h2 id="{ladder}">{label}({NAME[wave]}の波 → {NAME[mid]}の向き → {NAME[entry]}で入る)</h2><p>{how}</p>' + cards)
    for ladder in ("L0", "L1"):
        how, cards = draw_set(ladder, "noH1", TITLE[ladder], rows)
        cmp_sec.append(f'<h2 id="c{ladder}">比べる:{TITLE[ladder]}(向きの条件だけ外した物)</h2><p>{how}</p>' + cards)
    pd.DataFrame(rows).to_csv(F.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    c = pd.read_csv(F.OUT / "counts.csv", encoding="utf-8-sig")
    n_all = {k: int(c[(c.ladder == k) & (c.variant == "all")].scenes.iloc[0]) for k in TITLE}
    html = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>入る所 14回目</title><style>
body{{margin:0 auto;max-width:720px;padding:10px;font-family:sans-serif;font-size:17px;line-height:1.6;background:#f2f2f2;color:#111}}
.tag{{background:#111;color:#fff;padding:8px 10px;font-weight:bold;text-align:center}}
section{{background:#fff;margin:16px 0;padding:8px;border-radius:8px}}
img{{width:100%;height:auto;aspect-ratio:1/1;display:block;margin:8px 0;border:1px solid #ddd}}
h1{{font-size:23px}}h2{{font-size:20px}}h3{{font-size:18px;margin:12px 4px 4px}}h3 span{{background:#111;color:#fff;padding:0 10px}}
p{{margin:6px 4px}}.ask{{font-size:21px;font-weight:bold;text-align:center}}
table{{border-collapse:collapse;width:100%;background:#fff;font-size:14px;margin:6px 0}}td,th{{border:1px solid #999;padding:3px;text-align:center}}
th{{background:#eee;font-weight:normal}}
</style></head><body>
<div class="tag">観測専用 / READY通知不可 / 売買未使用 / 成績は計算していません</div>
<h1>入る所 14回目</h1>
<p><b>全部の直しを入れると、3年半で {n_all['L0']}・{n_all['L1']}・{n_all['L3']} 場面しか残りません(4時間・1時間・15分の組)。少なすぎます。作り方がまだ合っていません。</b></p>
<p>一番減らすのは「中くらいの足が向きを変えてから」です。向きが変わった時には、入る形がもう終わっていることが多いためです。</p>
{count_tables(c)}
<p>直したこと<br>① 中くらいの足が向きを変えてから入る。<br>② はっきり戻って付けた肩・底だけにする。<br>
③ 損切りは右肩の少し外(あなたの決めた通り)。<br>④ 週末をまたぐ形は使わない。<br>⑤ 帯の端に触れただけの物は「帯の端」と書く(外さない)。</p>
<p><b>お願い:番号ごとに ○ か × を教えてください。</b><br>
<a href="#L0">4時間足の組</a>　／　<a href="#L1">1時間足の組</a>　／　<a href="#L3">15分足の組</a>　／　<a href="#cL0">比べる物</a></p>
<p><b>まだできていないこと:</b> 上の足の「線」の所で入っているかは、調べていないし、描いていません。</p>
<h2>絵の見方(買いの場合。売りは上下が逆)</h2>
<p>1枚目: 大きい波(青い線)と、黄色の帯(戻りの4割〜8割弱)。<br>
2枚目: 中くらいの足。黒い線=超えた高値、橙の点=切り上げた安値、青い点=一番安い所。<br>
3枚目: 入る所。橙の点1と2=2回の試し、黒い点と黒い線=ネック、青い丸=一番安い所、赤=損切り、緑=利確。<br>
どの絵も、入ると決めた時までしか描いていません。場面ごとに1回目の入りだけです。時刻は日本時間です。</p>
{''.join(main_sec)}
<h2>ここから下は比べる物</h2>
<p>「中くらいの足の向き」だけを外し、ほかの直しは全部入れた物です。上より数は多いです。どちらの絵があなたの見方に近いかを見てください。</p>
{''.join(cmp_sec)}
</body></html>
"""
    PAGE.write_text(html, encoding="utf-8")
    print(pd.DataFrame(rows)[["version", "ladder", "number", "time_japan", "side", "entry_type", "form", "stop_pips", "edge_only"]].to_string(index=False))
    print("pictures", len(rows) * 3, "all candles match 1-minute data before decision: OK", "page MB", PAGE.stat().st_size / 1e6)


if __name__ == "__main__":
    main()
