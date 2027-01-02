# -*- coding: utf-8 -*-
"""所有者への質問 Q1〜Q7 の説明図を作る。成績は計算しない。判断の時点より先の足は描かない。
使い方: python3 make_charts.py [--cache DIR] [q1 q2 ...]
値段は FXCM の Bid。時刻は UTC。2022-01-01 以上 2025-07-01 未満だけ読む。
下の「仮の決め方」は図を描くためだけのもので、ルールではない。"""
import argparse, os, tempfile
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA = os.path.join(ROOT, "data", "ohlc", "fxcm_m1")
OUT = os.path.join(ROOT, "docs", "research", "owner_questions_img")
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
PIP = {"USDJPY": 0.01, "EURUSD": 0.0001}
JP = {"USDJPY": "ドル円", "EURUSD": "ユーロドル"}
TF = {"m15": "15分足", "h4": "4時間足", "d1": "日足"}
K = 5  # 仮: 山と谷は左右5本(docs/doctrine_v7.md 436行の swing 5-5。Q13 で聞く所)
SWING = "山と谷は左右5本"


# ---------------- データ ----------------
def load(pair, cache):
    path = os.path.join(cache, f"q_{pair}.pkl")
    if os.path.exists(path):
        return pd.read_pickle(path)
    cols = ["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"]
    m = pd.concat([pd.read_csv(os.path.join(DATA, f"{pair}_m1_{y}.csv.gz"), usecols=cols)
                   for y in (2022, 2023, 2024, 2025)])
    m.index = pd.to_datetime(m.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
    m.columns = ["o", "h", "l", "c"]
    m = m[(m.index >= "2022-01-01") & (m.index < "2025-07-01")].sort_index()
    agg = {"o": "first", "h": "max", "l": "min", "c": "last"}
    out = {"m15": m.resample("15min").agg(agg).dropna()}
    # 4時間足と日足は NY 17時区切り(仮)
    ny = m.copy()
    ny.index = ny.index.tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("7h")
    for name, rule in (("h4", "4h"), ("d1", "1D")):
        d = ny.resample(rule).agg(agg).dropna()
        if name == "d1":
            d = d[d.index.dayofweek < 5]
        idx = (d.index - pd.Timedelta("7h")).tz_localize("America/New_York", ambiguous=True,
                                                          nonexistent="shift_forward")
        d.index = idx.tz_convert("UTC").tz_localize(None)
        out[name] = d
    for d in out.values():
        d["atr"] = pd.concat([d.h - d.l, (d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs()],
                             axis=1).max(axis=1).rolling(14).mean()
    os.makedirs(cache, exist_ok=True)
    pd.to_pickle(out, path)
    return out


def pivots(d):
    """左右K本の山(+1)と谷(-1)。(位置, 種類, 値, 確定した位置)"""
    h, l = d.h.values, d.l.values
    res = []
    for i in range(K, len(d) - K):
        if h[i] >= h[i - K:i].max() and h[i] > h[i + 1:i + K + 1].max():
            res.append((i, 1, h[i], i + K))
        if l[i] <= l[i - K:i].min() and l[i] < l[i + 1:i + K + 1].min():
            res.append((i, -1, l[i], i + K))
    return res


def zigzag(piv, t):
    """t の時点で確定している山谷を、山と谷が交互になるように並べる"""
    z = []
    for p in piv:
        if p[3] > t:
            continue
        if z and z[-1][1] == p[1]:
            if (p[2] - z[-1][2]) * p[1] > 0:
                z[-1] = p
        else:
            z.append(p)
    return z


def straddle_leg(piv, t, price):
    """今の値段を挟んでいる、直近の確定した1本の波"""
    z = zigzag(piv, t)
    for a, b in zip(z[-2::-1], z[::-1]):
        if min(a[2], b[2]) <= price <= max(a[2], b[2]):
            return a, b
    return None


def first_wave(d, piv, t):
    """仮: 直前の戻り高値(安値)を終値で超えたら向きが変わったとみる。
    その前の一番の安値(高値)から、最初の山(谷)までが第1波"""
    z = zigzag(piv, t)
    c = d.c.values
    state, change = 0, None
    lastH = lastL = None
    it, plist = 0, sorted([p for p in piv if p[3] <= t], key=lambda p: p[3])
    for i in range(t + 1):
        while it < len(plist) and plist[it][3] <= i:
            if plist[it][1] == 1:
                lastH = plist[it]
            else:
                lastL = plist[it]
            it += 1
        if lastH and state != 1 and c[i] > lastH[2]:
            state, change = 1, (i, lastH)
        elif lastL and state != -1 and c[i] < lastL[2]:
            state, change = -1, (i, lastL)
    if change is None:
        return None
    i, broken = change
    seg = d.iloc[broken[0]:i + 1]
    s = broken[0] + int(np.argmin(seg.l.values) if state == 1 else np.argmax(seg.h.values))
    start = (s, -state, d.l.iloc[s] if state == 1 else d.h.iloc[s], s + K)
    ends = [p for p in z if p[1] == state and p[0] >= i - K and p[0] > s]
    if not ends:
        return None
    return start, ends[0], i


def fib(a, b, r):
    return b[2] - (b[2] - a[2]) * r


# ---------------- 描画 ----------------
NO_HEAD = "。、)」%ッャュョァィゥェォー・?"
NO_TAIL = "(「"


def _word(c):
    return (c.isascii() and (c.isalnum() or c in ".%")) or "ァ" <= c <= "ヶ" or c == "ー"


def wrap(s, n):
    out = []
    for line in s.split("\n"):
        w, cur = 0.0, ""
        for ch in line:
            cw = 0.55 if ord(ch) < 128 else 1.0
            if w + cw > n and ch not in NO_HEAD:
                # 行の終わりに置けない字は次の行へ送る。英数字と小数点の続きは切らない
                k = len(cur)
                if _word(ch):
                    while k > 0 and len(cur) - k < 10 and _word(cur[k - 1]):
                        k -= 1
                    if k == 0 or len(cur) - k >= 10:
                        k = len(cur)
                while k > 1 and cur[k - 1] in NO_TAIL:
                    k -= 1
                out.append(cur[:k])
                cur = cur[k:]
                w = sum(0.55 if ord(c) < 128 else 1.0 for c in cur)
            cur += ch
            w += cw
        out.append(cur)
    return out


def figure(title, choice, result, caption, panels=1, chart_px=760):
    """上: 質問と選択肢 / 中: チャート / 下: 説明。幅 1100px"""
    head = wrap(title, 33)
    ch = wrap(choice, 24.5)
    rs = wrap(result, 29) if result else []
    cp = []
    for c in caption:
        cp += wrap(c, 35.5)
    hh = 20 + 40 * len(head) + 52 * len(ch) + 46 * len(rs) + 20
    fh = 40 * len(cp) + 40
    H = hh + chart_px + fh
    fig = plt.figure(figsize=(11, H / 100), dpi=100, facecolor="white")
    y = 14

    def text(s, size, step, color="#111", bg=None):
        nonlocal y
        if bg:
            fig.add_artist(Rectangle((0, 1 - (y + step) / H), 1, step / H, color=bg,
                                     transform=fig.transFigure, zorder=0))
        fig.text(20 / 1100, 1 - (y + step / 2) / H, s, fontsize=size, va="center", color=color, zorder=2)
        y += step

    for s in head:
        text(s, 23, 40, "#555")
    for s in ch:
        text(s, 30, 52, "white", "#1f4e8c")
    for s in rs:
        text(s, 26, 46, "#8a1c00", "#fff0d6")
    y = hh + chart_px + 14
    for s in cp:
        text(s, 21, 40, "#333")
    axes = []
    each = chart_px / panels
    for i in range(panels):
        top = hh + each * i
        axes.append(fig.add_axes([18 / 1100, 1 - (top + each - 46) / H, 958 / 1100, (each - 76) / H]))
    return fig, axes


def candles(ax, d, i0, i1, total, ylim, pair, label, upto=None):
    """i0..upto だけを描く。横軸は total 本分(判断の時点より右は空白)"""
    upto = i1 if upto is None else upto
    s = d.iloc[i0:upto + 1]
    x = np.arange(len(s))
    up = s.c.values >= s.o.values
    col = np.where(up, "#d23b3b", "#2b62b5")
    ax.vlines(x, s.l, s.h, color=col, lw=1.1, zorder=2)
    w = max(1.6, min(9, 0.68 * 958 / total * 0.72))
    lo = np.minimum(s.o, s.c)
    hi = np.maximum(np.maximum(s.o, s.c), lo + (ylim[1] - ylim[0]) * 0.0012)
    ax.vlines(x, lo, hi, color=col, lw=w, zorder=3)
    ax.set_xlim(-1.5, total + 0.5)
    ax.set_ylim(*ylim)
    ax.yaxis.tick_right()
    ax.tick_params(labelsize=17, length=3)
    dig = 2 if PIP[pair] == 0.01 else 4
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter(f"%.{dig}f"))
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(7))
    ticks = [0, int((i1 - i0) * 0.45), i1 - i0]
    ax.set_xticks(ticks)
    ax.set_xticklabels([d.index[i0 + k].strftime("%m/%d %H:%M" if label != "日足" else "%Y/%m/%d")
                        for k in ticks])
    ax.get_xticklabels()[0].set_ha("left")
    ax.grid(alpha=0.25)
    ax.set_title(f"{JP[pair]} {label}  {d.index[i1].year}年", fontsize=21, loc="left")


def now_line(ax, x, ylim, text="ここが今"):
    ax.axvline(x + 0.7, color="#777", ls=":", lw=2)
    ax.text(x + 1.5, ylim[0] + (ylim[1] - ylim[0]) * 0.015, text, fontsize=18, color="#555", va="bottom")


def hline(ax, y, x0, x1, color, text, ls="-", lw=3, tx=None, va="bottom", size=20, alpha=1.0):
    ax.hlines(y, x0, x1, color=color, ls=ls, lw=lw, zorder=4, alpha=alpha)
    ax.text(x1 if tx is None else tx, y, text, fontsize=size, color=color, va=va, ha="right", zorder=6,
            alpha=alpha, bbox=dict(fc="white", ec="none", alpha=0.82, pad=1.5))


def note(ax, text, xy, xytext, color, size=20, ha="center"):
    ax.annotate(text, xy=xy, xytext=xytext, fontsize=size, color=color, ha=ha, va="center", zorder=8,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=3, mutation_scale=24),
                bbox=dict(fc="white", ec=color, pad=4))


def ylim_of(d, i0, i1, extra=(), pad=(0.06, 0.06)):
    lo = min([d.l.iloc[i0:i1 + 1].min()] + list(extra))
    hi = max([d.h.iloc[i0:i1 + 1].max()] + list(extra))
    r = hi - lo
    return lo - r * pad[0], hi + r * pad[1]


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=100)
    plt.close(fig)
    print("saved", name)


def price(pair, v):
    return f"{v:.3f}" if PIP[pair] == 0.01 else f"{v:.5f}"


# ---------------- Q1 ----------------
def find_q1(data, pair, start):
    """start 以降で最初に: 3つの波が全部別で、同じ向きで、今の値段が4時間足の波の50〜61.8%にある4時間足"""
    h4, d1 = data["h4"], data["d1"]
    p4, pd1 = pivots(h4), pivots(d1)
    for t in range(h4.index.searchsorted(pd.Timestamp(start)), len(h4)):
        price_ = h4.c.iloc[t]
        a = straddle_leg(p4, t, price_)
        if not a:
            continue
        r = (a[1][2] - price_) / (a[1][2] - a[0][2])
        if not 0.5 <= r <= 0.618:
            continue
        now = h4.index[t] + pd.Timedelta("4h")
        td = d1.index.searchsorted(now - pd.Timedelta("24h"), side="right") - 1
        b = straddle_leg(pd1, td, price_)
        if not b or b[1][1] != a[1][1]:
            continue
        c = first_wave(h4, p4, t)
        if not c or c[1][1] != a[1][1]:
            continue
        bi = [h4.index.searchsorted(d1.index[q[0]]) for q in b]
        bj = []
        for q, i in zip(b, bi):  # 日足の山谷を、同じ値段の4時間足の位置に置く
            seg = h4.iloc[i:i + 6]
            bj.append(i + int(np.argmax(seg.h.values) if q[1] == 1 else np.argmin(seg.l.values)))
        # 場面の選び方(仮): AとBの波は、できた後に一度も波の外へ出ていない場面だけ
        hh, ll = h4.h.values, h4.l.values
        def inside(x1, lo, hi):
            return hh[x1 + 1:t + 1].max(initial=lo) <= hi and ll[x1 + 1:t + 1].min(initial=hi) >= lo
        if not inside(a[1][0], *sorted((a[0][2], a[1][2]))) or not inside(bj[1], *sorted((b[0][2], b[1][2]))):
            continue
        xs = [a[0][0], c[0][0], bj[0]]
        ab = abs(a[1][2] - a[0][2])
        diff = lambda u, v: abs(u[0] - v[0]) + abs(u[1] - v[1]) > ab * 0.3
        av = (a[0][2], a[1][2]); bv = (b[0][2], b[1][2]); cv = (c[0][2], c[1][2])
        if abs(cv[0] - cv[1]) < 0.5 * ab:  # 第1波が小さすぎて図で読めない場面は使わない
            continue
        if not (diff(av, bv) and diff(av, cv) and diff(bv, cv)) or t - min(xs) > 230:
            continue
        return t, {"A": (a[0][0], a[0][2], a[1][0], a[1][2]),
                   "B": (bj[0], b[0][2], bj[1], b[1][2]),
                   "C": (c[0][0], c[0][2], c[1][0], c[1][2])}, c[2]
    raise SystemExit("Q1 scene not found")


def q1(cache):
    words = {"A": "4時間足の、今の値段を挟んでいる直近の1本の波",
             "B": "日足の、今の値段を挟んでいる直近の1本の波",
             "C": "向きが変わった直後の、最初の波(第1波)だけ"}
    for n, (pair, start) in enumerate((("USDJPY", "2023-03-01"), ("EURUSD", "2024-03-01")), 1):
        data = load(pair, cache)
        t, legs, turn = find_q1(data, pair, start)
        h4 = data["h4"]
        i0 = max(0, min(v[0] for v in legs.values()) - 30)
        total = int((t - i0 + 1) * 1.36)
        ylim = ylim_of(h4, i0, t, [v[k] for v in legs.values() for k in (1, 3)])
        for k, (xa, ya, xb, yb) in legs.items():
            l50, l618 = yb - (yb - ya) * 0.5, yb - (yb - ya) * 0.618
            price_ = h4.c.iloc[t]
            lo, hi = sorted((l50, l618))
            pos = "帯の中" if lo <= price_ <= hi else ("帯より上" if price_ > hi else "帯より下")
            fig, (ax,) = figure(f"Q1 フィボナッチは、どの波に引きますか。(場面{n})", f"{k} {words[k]}",
                                f"この引き方だと、今の値段は{pos}",
                                ["緑の帯: この波の 50〜61.8%。太い線: フィボを引いた波。",
                                 f"図のための仮の決め方: {SWING}。日足と4時間足はNY17時区切り。向きの変わり目は、直前の戻り高値(安値)を終値で超えた所。",
                                 "3つの引き方が違い、AとBの波の外へまだ出ておらず、第1波が図で読める大きさの最初の場面を、AIの仮の条件で機械的に選んだ。時刻はUTC。"])
            candles(ax, h4, i0, t, total, ylim, pair, "4時間足")
            x0, x1 = xa - i0, xb - i0
            ax.axhspan(lo, hi, xmin=(x0 + 1.5) / (total + 2), color="#3aa655", alpha=0.25)
            ax.plot([x0, x1], [ya, yb], color="#e07b00", lw=5, marker="o", ms=11, zorder=5)
            for r, v in ((0, yb), (0.5, l50), (0.618, l618), (1.0, ya)):
                lab = {0: "0%", 0.5: "50%", 0.618: "61.8%", 1.0: "100%"}[r]
                first_is_top = yb > ya
                va = "center"
                if r in (0.5, 0.618):
                    va = "bottom" if v == hi else "top"
                hline(ax, v, x0, total, "#1c6b32", lab, lw=1.8, va=va)
            if k == "C":
                ax.plot(turn - i0, h4.c.iloc[turn], "^" if yb > ya else "v", color="#7b2fbf", ms=15, zorder=7)
                ax.text(min(turn - i0 + 2, total * 0.5), ylim[0] + (ylim[1] - ylim[0]) * 0.085,
                        "紫の印: 向きが変わったとみた足(仮)", fontsize=18, color="#7b2fbf", va="bottom", zorder=7,
                        bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
            now_line(ax, t - i0, ylim)
            ax.plot(t - i0, price_, "ks", ms=10, zorder=7)
            save(fig, f"q1_s{n}_{k}")


# ---------------- 15分足の場面(Q2, Q5, Q6, Q7) ----------------
def patterns(data, pair):
    """仮: 4時間足の上げの波の中の、15分足のダブルボトム(2つの谷の差が型の高さの25%以内)と、
    ネックを終値で上に抜けた足。転換ライン=波の天井より前の4時間足の山で、一度上に抜けたもの"""
    m, h4 = data["m15"], data["h4"]
    pm, p4 = pivots(m), pivots(h4)
    zz = []
    for p in pm:
        if zz and zz[-1][1] == p[1]:
            if (p[2] - zz[-1][2]) * p[1] > 0:
                zz[-1] = p
        else:
            zz.append(p)
    h4end = h4.index + pd.Timedelta("4h")
    start = m.index.searchsorted(pd.Timestamp("2023-01-01"))
    for L1, H, L2 in zip(zz, zz[1:], zz[2:]):
        if L1[1] != -1 or L1[0] < start:
            continue
        low = min(L1[2], L2[2])
        height = H[2] - low
        if height < 12 * PIP[pair] or abs(L1[2] - L2[2]) > 0.25 * height or not 16 <= L2[0] - L1[0] <= 120:
            continue
        br = None
        for i in range(L2[0] + 1, min(L2[0] + 40, len(m))):
            if m.c.iloc[i] > H[2]:
                br = i
                break
            if m.l.iloc[i] < low:
                break
        if br is None or br < L2[3]:
            continue
        t4 = h4end.searchsorted(m.index[br], side="right") - 1
        leg = straddle_leg(p4, t4, low)
        if not leg or leg[1][1] != 1:
            continue
        a, b = leg
        if h4end[b[0]] > m.index[L1[0]] or H[2] >= b[2]:
            continue
        f50, f618 = fib(a, b, 0.5), fib(a, b, 0.618)
        if not f618 - 0.3 * (f50 - f618) <= low <= f50:
            continue
        flips = [p for p in p4 if p[1] == 1 and a[0] - 180 <= p[0] < b[0] and p[2] < b[2]
                 and p[3] <= t4 and h4.c.iloc[p[0] + 1:b[0] + 1].max() > p[2]]
        if not flips:
            continue
        flip = min(flips, key=lambda p: abs(p[2] - (f50 + f618) / 2))
        atr = m.atr.iloc[br]
        yield dict(L1=L1, H=H, L2=L2, br=br, low=low, neck=H[2], a=a, b=b, f50=f50, f618=f618,
                   f786=fib(a, b, 0.786), flip=flip[2], atr=atr, top=b[2], mm=H[2] + (H[2] - low))


def outside(v, lo, hi):
    return 0.0 if lo <= v <= hi else (v - hi if v > hi else v - lo)


def draw_pattern(ax, s, i0, total, pair, ylim, upto, neck_va="bottom"):
    ax.hlines(s["neck"], s["L1"][0] - i0 - 6, total, color="#7b2fbf", lw=2.6, zorder=4)
    xs = [s["L1"][0] - i0, s["H"][0] - i0, s["L2"][0] - i0]
    ax.plot(xs, [s["L1"][2], s["neck"], s["L2"][2]], "o", color="#7b2fbf", ms=12, mfc="none", mew=3, zorder=6)
    ax.text(total, s["neck"], "ネックライン", color="#7b2fbf", fontsize=20, ha="right", va=neck_va, zorder=6,
            bbox=dict(fc="white", ec="none", alpha=0.82, pad=1.5))


def band(ax, s, ylim, total, label=True, right=False):
    ax.axhspan(s["f618"], s["f50"], color="#3aa655", alpha=0.22)
    if label and ylim[0] < s["f618"]:
        if right:
            ax.text(total, s["f50"], "緑=フィボ50〜61.8%", fontsize=18, color="#1c6b32", va="top", ha="right",
                    zorder=6, bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))
        else:
            ax.text(0, s["f618"], "緑=フィボ50〜61.8%(4時間足の波)", fontsize=19, color="#1c6b32", va="bottom",
                    zorder=6, bbox=dict(fc="white", ec="none", alpha=0.8, pad=1))


def grid_pips(ylim, pip):
    """右の値段の目盛り1つ分が何pipsか(軸の読み方の説明。決まりではない)"""
    tk = matplotlib.ticker.MaxNLocator(7).tick_values(*ylim)
    return f"右の値段の目盛り1つ分 = {(tk[1] - tk[0]) / pip:.0f}pips。"


BASE = "仮の形: 4時間足の上げの波の途中で、15分足のダブルボトム。ネックを終値で抜けた場面(買い)。"
ASSUME = f"図のための仮の決め方: {SWING}。波は4時間足で今の値段を挟む直近の上げ波。"
ASSUME_FLIP = "転換ラインも仮: 前の4時間足の山で、一度上に抜けたもの。いくつもある時は帯に一番近い1本。"


def q2(cache):
    words = {"A": "転換ラインとネックラインが、両方ともフィボ50〜61.8%の帯の中にある時だけ",
             "B": "帯の少し外でもよい(どこまでかはチャートの例で決める)",
             "C": "幅を自分で言う(メモ欄に pips を書く)"}
    for n, pair in enumerate(("USDJPY", "EURUSD"), 1):
        data = load(pair, cache)
        m, pip = data["m15"], PIP[pair]
        s = None
        for c in patterns(data, pair):
            h = c["f50"] - c["f618"]
            out = [abs(outside(c[k], c["f618"], c["f50"])) for k in ("neck", "flip")]
            # 選び方(仮): 片方は帯の中、片方は帯の外(外れは帯の高さの半分まで)で最初の場面
            if min(out) == 0 and 3 * pip <= max(out) <= 0.5 * h and c["br"] - c["L1"][0] <= 90:
                s = c
                break
        br = s["br"]
        i0 = s["L1"][0] - 40
        total = int((br - i0 + 1) * 1.5)
        ylim = ylim_of(m, i0, br, [s["f618"], s["f50"], s["flip"], s["neck"]], (0.1, 0.08))
        gap = lambda v: f"{v / pip:.1f}pips"
        on = {k: outside(s[k], s["f618"], s["f50"]) for k in ("neck", "flip")}
        desc = lambda k: "帯の中" if on[k] == 0 else f"帯の{'上' if on[k] > 0 else '下'}へ {gap(abs(on[k]))}"
        for k, w in words.items():
            res = {"A": "この場面は「重なっていない」(見送り)",
                   "B": "この外れ方を「重なった」に入れるかを、例で決める",
                   "C": "外れた幅を、自分の pips と比べて決める"}[k]
            cap = [f"ネックライン: {desc('neck')}。転換ライン: {desc('flip')}。2本の線の間: {gap(abs(s['neck'] - s['flip']))}。",
                   grid_pips(ylim, pip) + "pipsは測っただけの数字で、決まりではない。",
                   BASE, ASSUME, ASSUME_FLIP, "片方の線だけが帯の外(帯の高さの半分まで)になる最初の場面を、AIの仮の条件で選んだ。"]
            fig, (ax,) = figure(f"Q2 3つの根拠は、どれくらい近ければ「重なった」としますか。(場面{n})",
                                f"{k} {w}", res, cap, chart_px=800)
            candles(ax, m, i0, br, total, ylim, pair, "15分足")
            band(ax, s, ylim, total)
            draw_pattern(ax, s, i0, total, pair, ylim, br)
            fy, ny = s["flip"], s["neck"]
            hline(ax, fy, 0, total, "#b35c00", "レジサポ転換ライン", lw=2.6, va="top" if fy < ny else "bottom")
            now_line(ax, br - i0, ylim)
            xg = br - i0 + (total - (br - i0)) * 0.22
            for j, key in enumerate(("neck", "flip")):
                if on[key]:
                    edge = s["f50"] if on[key] > 0 else s["f618"]
                    ax.annotate("", xy=(xg, s[key]), xytext=(xg, edge), zorder=7,
                                arrowprops=dict(arrowstyle="<->", color="#c00", lw=3, mutation_scale=20))
                    ax.text(xg + total * 0.015, (edge + s[key]) / 2, f"{abs(on[key]) / pip:.1f}pips", color="#c00",
                            fontsize=23, va="center", zorder=7, bbox=dict(fc="white", ec="#c00", pad=3))
                    mark = {"A": "", "B": "OK?", "C": "何pips\nまで?"}[k]
                    ax.text(xg + total * (0.18 if k == "B" else 0.165), (edge + s[key]) / 2, mark, color="#c00",
                            fontsize=28 if k == "B" else 20,
                            va="center", zorder=7, linespacing=1.0)
            if k == "A":
                ax.axhline(s["f50"], color="#1c6b32", lw=3)
                ax.axhline(s["f618"], color="#1c6b32", lw=3)
            save(fig, f"q2_s{n}_{k}")


# ---------------- Q5 ----------------
def retest(m, s):
    """仮: ネック抜けの後、安値がネックに届いて、終値がネックより上の陽線で引けた最初の足"""
    for i in range(s["br"] + 2, min(s["br"] + 40, len(m))):
        r = m.iloc[i]
        if r.l <= s["neck"] and r.c > s["neck"] and r.c > r.o:
            return i
        if r.c < s["neck"] - s["atr"]:
            return None
    return None


def q5(cache):
    words = {"A": "ネックを実体で抜けた足の、次の足で入る",
             "B": "ネックまで戻って反発してから入る(戻らなければ見送る)",
             "C": "両方を、別々のグループとして記録する"}
    for n, (pair, skip) in enumerate((("USDJPY", 0), ("EURUSD", 0)), 1):
        data = load(pair, cache)
        m = data["m15"]
        for s in patterns(data, pair):
            rt = retest(m, s)
            if rt and 5 <= rt - s["br"] <= 30 and s["br"] - s["L1"][0] <= 90 and \
                    m.h.iloc[s["br"] + 1:rt].max() - s["neck"] > 0.8 * s["atr"]:
                if skip == 0:
                    break
                skip -= 1
        br = s["br"]
        i0 = s["L1"][0] - 30
        total = int((rt - i0 + 1) * 1.28)
        ylim = ylim_of(m, i0, rt, [s["neck"]], (0.2, 0.22))
        h = ylim[1] - ylim[0]
        for k, w in words.items():
            upto = rt if k == "B" else br  # AとCは抜けた足まで。Bだけ、戻って反発した足まで
            res = {"A": "抜けた足が終わった時点で決める",
                   "B": "戻って反発した足が終わった時点で決める",
                   "C": "Aで入る。後で戻って反発したら、Bとしても別の箱に記録"}[k]
            fig, (ax,) = figure(f"Q5 入るのは、ネックを抜けた時ですか。戻ってからですか。(場面{n})",
                                f"{k} {w}", res,
                                [BASE, ASSUME,
                                 "仮の「戻って反発」: 安値がネックに届き、終値がネックより上の陽線。",
                                 "矢印の先が入る足の場所。その足はまだ描いていない。",
                                 "Bの図だけは、Aの入る所より後の足が見えている(戻りを見せるため。勝ち負けは示していない)。戻りが起きた場面をAIが選んだ(戻らない場面では、Bは見送り)。"])
            candles(ax, m, i0, rt, total, ylim, pair, "15分足", upto=upto)
            draw_pattern(ax, s, i0, total, pair, ylim, upto)
            xa, xb, ne = br - i0 + 1, rt - i0 + 1, s["neck"]
            if k in "AC":
                note(ax, "A ここで買う\n(抜けた足の次)", (xa, m.c.iloc[br]),
                     (xa - total * 0.22, ylim[1] - h * 0.09), "#c00")
            if k == "B":
                note(ax, "B ここで買う\n(戻って反発の次)", (xb + 0.6, m.c.iloc[rt]),
                     (xb + (total - xb) * 0.52, ylim[0] + h * 0.2), "#0050b0")
            if k == "C":
                ax.text(xa + (total - xa) * 0.5, ylim[0] + h * 0.36, "B\n後でネックまで\n戻って反発したら\nその次の足でも買う\n(別の箱)",
                        fontsize=19, color="#0050b0", ha="center", va="center", zorder=8, linespacing=1.15,
                        bbox=dict(fc="white", ec="#0050b0", pad=4))
            if k == "B":
                now_line(ax, rt - i0 + 0.6, ylim, "")
            else:
                now_line(ax, br - i0 + 0.6, ylim, "ここから先は\nまだ見えない")
            save(fig, f"q5_s{n}_{k}")


# ---------------- Q6 ----------------
def q6(cache):
    words = {"A": "反転パターンの安値(高値)の外。幅はトレンドラインと同じ ATR×0.5 を借りる",
             "B": "反転パターンの安値(高値)の外。幅は自分で言う(メモ欄に pips)",
             "C": "フィボ78.6%を実体で抜けた所(資料の例 fs6 と同じ)"}
    for n, pair in enumerate(("USDJPY", "EURUSD"), 1):
        data = load(pair, cache)
        m, pip = data["m15"], PIP[pair]
        for s in patterns(data, pair):
            d = (s["low"] - s["f786"]) / pip
            if 8 <= d <= 40 and s["br"] - s["L1"][0] <= 90:  # 選び方(仮): AとCの線が離れて見える場面
                break
        br = s["br"]
        i0 = s["L1"][0] - 40
        total = int((br - i0 + 1) * 1.45)
        entry = m.c.iloc[br]
        stopA = s["low"] - 0.5 * s["atr"]
        ylim = ylim_of(m, i0, br, [stopA, s["f786"], s["f50"]], (0.1, 0.12))
        for k, w in words.items():
            res = {"A": f"損切りは型の安値の {0.5 * s['atr'] / pip:.1f}pips 下(仮の入る所から {(entry - stopA) / pip:.1f}pips)",
                   "B": f"型の安値は、仮の入る所から {(entry - s['low']) / pip:.1f}pips。これに自分の幅を足す",
                   "C": f"損切りは型の安値の {(s['low'] - s['f786']) / pip:.1f}pips 下(仮の入る所から {(entry - s['f786']) / pip:.1f}pips)"}[k]
            fig, (ax,) = figure(f"Q6 損切りの「少し外側」は、どこですか。(場面{n})", f"{k} {w}", res,
                                [BASE, ASSUME,
                                 "仮: ATRは15分足14本。入る値は抜けた足の終値として長さを書いた(Q5で聞く所)。",
                                 grid_pips(ylim, pip) + "Cは、この線を実体で抜けたら切る。",
                                 "AとCの線が離れて見える最初の場面を、AIの仮の条件で選んだ。"])
            candles(ax, m, i0, br, total, ylim, pair, "15分足")
            draw_pattern(ax, s, i0, total, pair, ylim, br, "top")
            x0 = s["L1"][0] - i0 - 6
            hline(ax, s["low"], x0, total, "#444", "型の安値", ls="--", lw=2)
            ax.plot(br - i0 + 1, entry, ">", color="#000", ms=15, zorder=7)
            ax.text(br - i0 + 3, entry + (ylim[1] - ylim[0]) * 0.02, "入る所(仮)", fontsize=20, va="bottom", zorder=7,
                    bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))
            band(ax, s, ylim, total, right=True)
            if k == "A":
                hline(ax, stopA, x0, total, "#c00", "損切り A", lw=4, va="top")
            elif k == "C":
                hline(ax, s["f786"], x0, total, "#c00", "損切り C(78.6%)", lw=4, va="top")
            else:
                xq = br - i0 + (total - (br - i0)) * 0.3
                ax.annotate("", xy=(xq, s["low"] - (ylim[1] - ylim[0]) * 0.13), xytext=(xq, s["low"]), zorder=7,
                            arrowprops=dict(arrowstyle="-|>", color="#c00", lw=4, mutation_scale=24))
            if k == "B":
                ax.text(x0, s["low"] - (ylim[1] - ylim[0]) * 0.04, "損切り B\n= ここから何pips下?", color="#c00",
                        fontsize=22, va="top", zorder=7, bbox=dict(fc="white", ec="#c00", pad=3))
            now_line(ax, br - i0, ylim, "")
            save(fig, f"q6_s{n}_{k}")


# ---------------- Q7 ----------------
def q7(cache):
    words = {"A": "近い方", "B": "いつも直近の主要な線(反対側の高値・安値)", "C": "いつも型の高さ分(メジャード・ムーブ)"}
    # 場面1は型の高さ分が近い場面、場面2は直近の高値が近い場面
    for n, pair in enumerate(("USDJPY", "EURUSD"), 1):
        data = load(pair, cache)
        m, pip = data["m15"], PIP[pair]
        for s in patterns(data, pair):
            h = s["neck"] - s["low"]
            diff = s["top"] - s["mm"]
            ok = diff > 0.6 * h if n == 1 else (-0.6 * h < diff < -0.25 * h and
                                                 s["top"] - m.c.iloc[s["br"]] > 0.35 * h)
            if ok and abs(diff) <= 3 * h and s["br"] - s["L1"][0] <= 90 and m.c.iloc[s["br"]] < min(s["top"], s["mm"]):
                break
        br = s["br"]
        i0 = s["L1"][0] - 40
        total = int((br - i0 + 1) * 1.45)
        entry = m.c.iloc[br]
        ylim = ylim_of(m, i0, br, [s["top"], s["mm"]], (0.05, 0.12))
        near = "mm" if s["mm"] < s["top"] else "top"
        for k, w in words.items():
            sel = {"A": near, "B": "top", "C": "mm"}[k]
            name = {"top": "直近の高値の線", "mm": "型の高さ分"}
            v = s[sel]
            res = f"利確は{name[sel]}。仮の入る所から {(v - entry) / pip:.1f}pips先"
            fig, (ax,) = figure(f"Q7 利確の目標が2つあって違う時、どちらにしますか。(場面{n})", f"{k} {w}", res,
                                [BASE, ASSUME,
                                 "仮: 直近の主要な線=4時間足の波の高値。型の高さ分=ネックから、安値〜ネックと同じ長さ上。",
                                 "黒い三角: 仮の入る所(抜けた足の終値。Q5で聞く所)。損切りはQ6が決まるまで描かない。だからリスクリワードも出していない。",
                                 "2つの目標が離れている最初の場面を、AIの仮の条件で選んだ(場面1は型の高さ分が近い、場面2は直近の高値が近い)。"])
            candles(ax, m, i0, br, total, ylim, pair, "15分足")
            draw_pattern(ax, s, i0, total, pair, ylim, br)
            x0 = s["L1"][0] - i0 - 6
            for key, label in (("top", "直近の高値の線"), ("mm", "型の高さ分")):
                chosen = key == sel
                hline(ax, s[key], 0 if key == "top" else x0, total, "#c00" if chosen else "#888",
                      ("利確: " if chosen else "") + label, ls="-" if chosen else "--", lw=4.5 if chosen else 2,
                      size=23 if chosen else 19)
            xm = s["H"][0] - i0
            for y0, y1, x in ((s["low"], s["neck"], xm), (s["neck"], s["mm"], br - i0 + 6)):
                ax.annotate("", xy=(x, y1), xytext=(x, y0), zorder=5,
                            arrowprops=dict(arrowstyle="<->", color="#7b2fbf", lw=2.5, mutation_scale=18))
            ax.plot(br - i0 + 1, entry, ">", color="#000", ms=15, zorder=7)
            now_line(ax, br - i0, ylim, "")
            save(fig, f"q7_s{n}_{k}")


# ---------------- Q3 ----------------
def swing_dir(piv, t):
    z = zigzag(piv, t)
    H = [p for p in z if p[1] == 1][-2:]
    L = [p for p in z if p[1] == -1][-2:]
    if len(H) < 2 or len(L) < 2:
        return None, H, L
    up_h, up_l = H[1][2] > H[0][2], L[1][2] > L[0][2]
    return (1 if up_h and up_l else -1 if not up_h and not up_l else 0), H, L


def find_q3(data, start):
    """仮: 日足は直近2つの山と2つの谷の向きがそろわず、終値がその中=レンジ。
    4時間足は山も谷も切り上げ(切り下げ)=一方向"""
    h4, d1 = data["h4"], data["d1"]
    p4, pdd = pivots(h4), pivots(d1)
    run = 0
    for t in range(h4.index.searchsorted(pd.Timestamp(start)), len(h4)):
        now = h4.index[t] + pd.Timedelta("4h")
        td = d1.index.searchsorted(now - pd.Timedelta("24h"), side="right") - 1
        dd, Hd, Ld = swing_dir(pdd, td)
        d4, H4, L4 = swing_dir(p4, t)
        c = h4.c.iloc[t]
        ok = dd == 0 and d4 in (1, -1) and min(x[2] for x in Ld) < c < max(x[2] for x in Hd) \
            and (c - L4[1][2]) * d4 > 0 and (c - H4[0][2]) * d4 > -0.0 and td - min(x[0] for x in Hd + Ld) <= 90
        run = run + 1 if ok else 0
        if run >= 3:
            return t, td, d4, Hd, Ld, H4, L4
    raise SystemExit("Q3 scene not found")


def q3(cache):
    words = {"A": "見送る", "B": "4時間足の向きに進める", "C": "進めるが、別のグループとして分けて記録する"}
    for n, (pair, start) in enumerate((("USDJPY", "2023-02-01"), ("EURUSD", "2023-02-01")), 1):
        data = load(pair, cache)
        h4, d1 = data["h4"], data["d1"]
        t, td, d4, Hd, Ld, H4, L4 = find_q3(data, start)
        side = "買い" if d4 == 1 else "売り"
        way = "上向き" if d4 == 1 else "下向き"
        i0 = max(0, min(x[0] for x in Hd + Ld) - 20)
        j0 = max(0, min(x[0] for x in H4 + L4) - 25)
        for k, w in words.items():
            res = {"A": "この場面は、何もしない(見送り)",
                   "B": f"この場面は、{side}の形を探しに進む",
                   "C": f"{side}の形を探すが、「日足レンジ」の箱に分けて記録"}[k]
            fig, (ax1, ax2) = figure(f"Q3 日足がレンジで、4時間足が一方向の時、どうしますか。(場面{n})", f"{k} {w}", res,
                                     [f"上: 日足はレンジ。下: 4時間足は{way}。丸は山と谷。",
                                      f"図のための仮の決め方: {SWING}。レンジ=直近の山2つ・谷2つの向きがそろわない。一方向=山も谷も同じ向き。NY17時区切り。",
                                      "当てはまった最初の場面をAIの仮の条件で機械的に選んだ。日足は前の日に終わった足まで。"],
                                     panels=2, chart_px=1040)
            yl = ylim_of(d1, i0, td, [h4.c.iloc[t]], (0.12, 0.14))
            total = int((td - i0 + 1) * 1.3)
            candles(ax1, d1, i0, td, total, yl, pair, "日足")
            top, bot = max(x[2] for x in Hd), min(x[2] for x in Ld)
            ax1.axhspan(bot, top, color="#999", alpha=0.18)
            for p in Hd + Ld:
                ax1.plot(p[0] - i0, p[2], "o", ms=14, mfc="none", mew=3, color="#444")
            hline(ax1, top, min(x[0] for x in Hd) - i0, total, "#444", "レンジの上", lw=2)
            hline(ax1, bot, min(x[0] for x in Ld) - i0, total, "#444", "レンジの下", lw=2, va="top")
            now_line(ax1, td - i0, yl, "")
            yl2 = ylim_of(h4, j0, t, pad=(0.1, 0.42))
            total2 = int((t - j0 + 1) * 1.3)
            candles(ax2, h4, j0, t, total2, yl2, pair, "4時間足")
            for seq in (H4, L4):
                ax2.plot([p[0] - j0 for p in seq], [p[2] for p in seq], "o-", ms=13, mfc="none", mew=3,
                         color="#e07b00", lw=3, zorder=6)
            now_line(ax2, t - j0, yl2)
            mark = {"A": ("見送り", "#666"), "B": (f"{side}へ進む", "#c00"), "C": (f"{side}へ進む\n(別の箱)", "#0050b0")}[k]
            ax2.text(0.02, 0.96, mark[0], transform=ax2.transAxes, fontsize=28, linespacing=1.0, color=mark[1], va="top",
                     zorder=9, bbox=dict(fc="white", ec=mark[1], lw=3, pad=6))
            save(fig, f"q3_s{n}_{k}")


# ---------------- Q4 ----------------
# 場面: 仮の条件で出した候補から、AIが目で選んだ。時刻はUTC。(ペア, 形の最初の足, 形の名前)
Q4 = [("USDJPY", "2023-06-07 16:45", "フラッグ"), ("EURUSD", "2024-02-09 14:00", "トライアングル")]
N4 = 24  # 仮: 形として線を引く足の数


def q4(cache):
    words = {"A": "ダブル・トリプル・三尊・逆三尊の4つだけ",
             "B": "4つに加えて、フラッグ・トライアングル・ウェッジも数える"}
    for n, (pair, first, name) in enumerate(Q4, 1):
        m = load(pair, cache)["m15"]
        p = m.index.searchsorted(pd.Timestamp(first))
        t, i0 = p + N4 - 1, p - 36
        total = int((t - i0 + 1) * 1.25)
        ylim = ylim_of(m, i0, t, pad=(0.14, 0.2))
        x = np.arange(N4)
        seg = m.iloc[p:t + 1]
        su, sl = np.polyfit(x, seg.h.values, 1)[0], np.polyfit(x, seg.l.values, 1)[0]
        iu, il = (seg.h.values - su * x).max(), (seg.l.values - sl * x).min()
        for k, w in words.items():
            res = {"A": f"この{name}は、反転パターンに数えない",
                   "B": f"この{name}も、反転パターンに数える"}[k]
            fig, (ax,) = figure(f"Q4 「反転パターン」には、どの形を数えますか。(場面{n})", f"{k} {w}", res,
                                [f"勢いよく上げた後の、小さいもみ合い({name}と呼ばれる形の例)。",
                                 "資料では、反転形に数える所と、継続の形とする所がある。",
                                 f"図のための仮の決め方: 直近{N4}本の高値の上と安値の下に、それぞれの並びに合わせた線を当てた。場面はAIが目で選んだ。",
                                 "ダブル・トリプル・三尊・逆三尊は、AでもBでも数える。ウェッジの図は作っていない。"])
            candles(ax, m, i0, t, total, ylim, pair, "15分足")
            col = "#e07b00" if k == "B" else "#999"
            for slope, icpt in ((su, iu), (sl, il)):
                ax.plot(x + p - i0, icpt + slope * x, color=col, lw=4.5 if k == "B" else 2.5,
                        ls="-" if k == "B" else "--", zorder=6)
            ax.text(p - i0 + N4 / 2, ylim[1] - (ylim[1] - ylim[0]) * 0.07,
                    f"{name}: {'数える' if k == 'B' else '数えない'}", fontsize=25, color=col, ha="center",
                    zorder=8, bbox=dict(fc="white", ec=col, lw=3, pad=5))
            now_line(ax, t - i0, ylim)
            save(fig, f"q4_s{n}_{k}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(tempfile.gettempdir(), "owner_q_cache"))
    ap.add_argument("what", nargs="*")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for name in args.what or ["q1", "q2", "q3", "q4", "q5", "q6", "q7"]:
        globals()[name](args.cache)
