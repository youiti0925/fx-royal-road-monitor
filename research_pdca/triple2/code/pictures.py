"""大きい波の場面を、1場面につき3枚の簡単な絵にする(round2 と同じ形)。

判断の足を右の端にして、後は描かない。勝ち負け・その後の値動きは計算しない。場面は日付の順で選ぶ。
使い方: python pictures.py   (先に find_scenes.py を走らせる)
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

from common import OUT, Params, load_bars

font_manager.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams["font.family"] = "IPAGothic"
plt.rcParams["axes.unicode_minus"] = False

ORANGE, BLUE, PURPLE, RED, GREEN, BLACK = "#d2501a", "#1b5ec0", "#7a2fb5", "#c00000", "#0a7a20", "#222222"
MAX_THREE, MIN_SCENES = 12, 6


def canvas(title, color, d, lo, hi, top=0.85):
    fig = plt.figure(figsize=(11, 7.2), dpi=100)
    fig.text(0.09, 0.955, title, fontsize=34, color="white", va="center", bbox=dict(fc=color, ec=color, pad=0.25))
    ax = fig.add_axes([0.095, 0.03, 0.885, top])
    pad = (hi - lo) * 0.14
    ax.set_xlim(-3, len(d) + 0.5)          # 右の端 = 判断の足
    ax.set_ylim(lo - pad, hi + pad)
    x = np.arange(len(d))
    ax.vlines(x, d.l.values, d.h.values, color="#555", lw=1.2)
    ax.bar(x, np.maximum(np.abs(d.c - d.o).values, (hi - lo) * 0.002),
           bottom=np.minimum(d.o, d.c).values, width=0.75, color="#555", lw=0)
    ax.set_xticks([])
    ax.tick_params(labelsize=18)
    return fig, ax


def word(ax, x, y, text, color, dx, dy, ha="center", size=29):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=size,
                ha=ha, va="center", zorder=10, annotation_clip=False,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=1))


def label(ax, d, text, color, line, x0=None, x1=None, prefer=1, size=30, taken=None, avoid=()):
    """線の言葉を、足にかぶらない所に置く。line(x) = 線の値段。prefer = 1 なら線の上、-1 なら下を先に試す。

    場所は「足・ほかの言葉・ほかの線に重なる数が一番少ない所」。絵の中の足(判断の足まで)しか見ない。
    """
    fig = ax.figure
    box = ax.get_position()
    (xa, xb), (ya, yb) = ax.get_xlim(), ax.get_ylim()
    px = size * fig.dpi / 72
    w = len(text) * px * 1.04 / (box.width * fig.get_figwidth() * fig.dpi) * (xb - xa)
    h = px * 1.25 / (box.height * fig.get_figheight() * fig.dpi) * (yb - ya)
    x0 = xa + (xb - xa) * 0.015 if x0 is None else max(x0, xa + (xb - xa) * 0.015)
    x1 = xb - (xb - xa) * 0.02 if x1 is None else x1
    xs = np.arange(len(d))
    lo_, hi_ = d.l.values, d.h.values
    best = None
    for k, left in enumerate(np.linspace(x0, max(x0, x1 - w), 12)):
        for side in (prefer, -prefer):
            yc = line(left + w / 2) + side * h * 0.72
            b0, b1 = yc - h / 2, yc + h / 2
            near = (xs >= left - 1) & (xs <= left + w + 1)
            score = int((near & (hi_ >= b0) & (lo_ <= b1)).sum()) * 10
            score += 0 if side == prefer else 15
            score += k                                   # 同じなら左
            score += 2000 if b0 < ya or b1 > yb else 0
            score += sum(600 for v in avoid if b0 <= v <= b1)
            for (tx0, tx1, ty0, ty1) in (taken or []):
                if left < tx1 and left + w > tx0 and b0 < ty1 and b1 > ty0:
                    score += 1500
            if best is None or score < best[0]:
                best = (score, left, yc, b0, b1)
    _, left, yc, b0, b1 = best
    ax.text(left, yc, text, color=color, fontsize=size, ha="left", va="center", zorder=10)
    if taken is not None:
        taken.append((left, left + w, b0, b1))


def split(fig, ax, y, below, top):
    """遠い線は、目盛りを切って「〜〜」の先の細い枠に描く(足がつぶれないように)。細い枠を返す。"""
    main_h = top - 0.22
    ax.set_position([0.095, 0.22, 0.885, main_h] if below else [0.095, 0.03, 0.885, main_h])
    tx = fig.add_axes([0.095, 0.03, 0.885, 0.13] if below else [0.095, 0.03 + main_h + 0.06, 0.885, 0.13])
    tx.set_xlim(ax.get_xlim())
    tx.set_ylim(y - 0.3, y + 0.7)
    tx.set_xticks([])
    tx.set_yticks([y], [f"{y:.1f}"])
    tx.tick_params(labelsize=18)
    fig.text(0.54, 0.19 if below else 0.03 + main_h + 0.03, "〜　〜　〜", fontsize=30, color="#777777",
             ha="center", va="center")
    return tx


def strip_line(tx, d, y, text, color, size=30):
    tx.axhline(y, color=color, lw=7, alpha=0.85, zorder=5)
    tx.text(tx.get_xlim()[0] + len(d) * 0.03, y + 0.36, text, color=color, fontsize=size, ha="left", va="center")


def pick(df):
    """根拠3つは全部(日付の順に12まで)。6に足りなければ根拠2つを日付の順に足す。同じ型は1回。"""
    big = df[df.stream == "big"].sort_values("decision_i")
    three = big[big.reason_count == 3].drop_duplicates("pattern_id").head(MAX_THREE)
    two = big[(big.reason_count == 2) & ~big.pattern_id.isin(three.pattern_id)].drop_duplicates("pattern_id")
    two = two.head(max(0, MIN_SCENES - len(three)))
    return pd.concat([three, two]).sort_values("decision_i")


def wave_pic(n, r, bars):
    """4時間足: 大きい波の太い線と、待つ帯。右端の4時間足は、判断の足までの5分足で作った途中の足。"""
    H4, M5 = bars["H4"], bars["M5"]
    t, j, s = int(r.decision_i), int(r.h4_j), int(r.fib_start_h4)
    part = M5.iloc[int(np.searchsorted(M5.t.values, H4.end.values[j])):t + 1]
    first = max(0, min(s - 30, j - 200))
    d = H4.iloc[first:j + 1][["o", "h", "l", "c"]]
    if len(part):
        d = pd.concat([d, pd.DataFrame([dict(o=part.o.iloc[0], h=part.h.max(), l=part.l.min(), c=part.c.iloc[-1])])])
    lo, hi = min(d.l.min(), r.fib_start, r.fib_end), max(d.h.max(), r.fib_start, r.fib_end)
    fig, ax = canvas(f"{n}　大きい波", ORANGE, d, lo, hi)
    band = sorted((r.fib_50, r.fib_618))
    ax.axhspan(*band, color="#f5b800", alpha=0.28, lw=0)
    sx = s - first
    ex = int(r.fib_end_h4) - first          # 途中の4時間足が端なら j+1
    ax.plot([sx, ex], [r.fib_start, r.fib_end], color=ORANGE, lw=10, alpha=0.75, zorder=5, solid_capstyle="round")
    ax.plot([sx, ex], [r.fib_start, r.fib_end], "o", color=ORANGE, ms=22, zorder=6)
    sign = 1 if r.fib_end > r.fib_start else -1
    for x, y, text, dy in ((sx, r.fib_start, "ここから", -32 * sign), (ex, r.fib_end, "ここまで", 32 * sign)):
        frac = x / len(d)
        word(ax, x, y, text, ORANGE, 0, dy, "left" if frac < 0.12 else "right" if frac > 0.85 else "center")
    # 帯の言葉は、足が一番少ない所に置く(右の端=判断の足の近くは避ける)
    mid = sum(band) / 2
    label(ax, d, "待つ所", "#8a6200", lambda x: mid - (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.062,
          x1=len(d) * 0.88, size=29)
    fig.savefig(OUT / f"scene{n:02d}_1.png")
    plt.close(fig)


def m5_window(r, bars):
    t = int(r.decision_i)
    pts = [i for i, _ in json.loads(r.points)]
    necks = [i for i, _ in json.loads(r.neck_points)]
    first = max(0, min(t - 110, pts[0] - 30))
    return bars["M5"].iloc[first:t + 1], first, t, pts, necks


def shape_pic(n, r, bars):
    """5分足: 型の点、太いネック、数えた時だけ転換ライン。"""
    d, first, t, pts, necks = m5_window(r, bars)
    short = r.side == "short"
    M5 = bars["M5"]
    ys = [(M5.h if short else M5.l).iloc[i] for i in pts]
    neck = lambda i: r.neck_y0 + r.neck_slope * (i - r.neck_x0)
    nx = np.array([pts[0] - 8 if len(necks) == 1 else necks[0], t])
    flip = "転換" in r.combo and np.isfinite(r.flip_lo)
    fy = (r.flip_lo + r.flip_hi) / 2 if flip else None
    lo, hi = min(d.l.min(), *neck(nx)), max(d.h.max(), *neck(nx))
    span = hi - lo
    far = flip and (fy < lo - 0.6 * span or fy > hi + 0.6 * span)
    if flip and not far:
        lo, hi = min(lo, fy), max(hi, fy)
    fig, ax = canvas(f"{n}　形とネック", BLUE, d, lo, hi)
    tx = split(fig, ax, fy, fy < lo, 0.85) if far else None
    xs = [i - first for i in pts]
    ax.plot(xs, ys, color=BLUE, lw=8, alpha=0.55, zorder=5, solid_capstyle="round")
    ax.plot(xs, ys, "o", color=BLUE, ms=20, zorder=6)
    ax.plot(nx - first, neck(nx), color=ORANGE, lw=8, alpha=0.85, zorder=4, solid_capstyle="round")
    taken = []
    out = -1 if short else 1          # 言葉は型の点と反対側
    label(ax, d, "ネック", ORANGE, lambda x: neck(x + first), x0=nx[0] - first - 25, x1=len(d) - 1, prefer=out,
          taken=taken, avoid=[fy] if flip and not far else ())
    if far:
        strip_line(tx, d, fy, "転換ライン", PURPLE)
    elif flip:
        ax.axhline(fy, color=PURPLE, lw=8, alpha=0.8, zorder=3)
        label(ax, d, "転換ライン", PURPLE, lambda x: fy, prefer=1, taken=taken)
    fig.savefig(OUT / f"scene{n:02d}_2.png")
    plt.close(fig)


def order_pic(n, r, bars):
    """同じ5分足に、入る・損切り・利確の3本だけ。"""
    d, first, t, _, _ = m5_window(r, bars)
    side = "売り" if r.side == "short" else "買い"
    title = f"{n}　{side}" if r.enter else f"{n}　{side}は見送り"
    lo, hi = min(d.l.min(), r.entry, r.stop), max(d.h.max(), r.entry, r.stop)
    span = hi - lo
    far = r.target < lo - 0.4 * span or r.target > hi + 0.4 * span
    if not far:
        lo, hi = min(lo, r.target), max(hi, r.target)
    fig, ax = canvas(title, BLACK if r.enter else "#777777", d, lo, hi, top=0.77)
    fig.text(0.095, 0.855, f"リスクリワード 1 : {r.rr:.1f}", fontsize=44, va="center", color=BLACK)
    up = 1 if r.stop > r.entry else -1          # 損切りの側
    tx = split(fig, ax, r.target, r.target < lo, 0.80) if far else None
    taken = []
    near = [(r.stop, "損切り", RED, up), (r.entry, "入る", BLUE, -up)]
    if far:
        strip_line(tx, d, r.target, "利確", GREEN, 32)
    else:
        near.append((r.target, "利確", GREEN, up))
    for y, text, color, pref in near:
        ax.axhline(y, color=color, lw=7, alpha=0.85, zorder=5)
    for y, text, color, pref in near:
        label(ax, d, text, color, lambda x, y=y: y, x1=len(d) * 0.9, prefer=pref, size=32, taken=taken,
              avoid=[v for v, *_ in near if v != y])
    ax.plot(len(d) - 1, r.entry, "o", color=BLUE, ms=18, zorder=7, clip_on=False)
    fig.savefig(OUT / f"scene{n:02d}_3.png")
    plt.close(fig)


def main():
    P = Params()
    bars = load_bars(P)
    df = pd.read_csv(OUT / "scenes.csv")
    for old in OUT.glob("scene??_?.png"):
        old.unlink()
    rows = []
    for n, r in enumerate(pick(df).itertuples(), 1):
        wave_pic(n, r, bars)
        shape_pic(n, r, bars)
        order_pic(n, r, bars)
        rows.append(dict(number=n, scene_id=r.scene_id, decision_close_utc=r.decision_close_utc, side=r.side,
                         entry_kind=r.entry_kind, pattern=r.pattern, reason_count=r.reason_count, combo=r.combo,
                         rr=r.rr, enter=r.enter, skip=r.skip))
    index = pd.DataFrame(rows)
    index.to_csv(OUT / "pictures.csv", index=False, encoding="utf-8")
    print(index.to_string(index=False))


if __name__ == "__main__":
    main()
