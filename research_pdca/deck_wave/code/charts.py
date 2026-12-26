"""乱数 20261228 で6件を選んで描く(3つの方法 × 大きい波・小さい波 1件ずつ。差し替えない)。
判断の足より後の足は描かない。 python charts.py 作業フォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import data as D
import scan as S
import tables as T

SEED = 20261228
matplotlib.rcParams["font.family"] = "WenQuanYi Zen Hei"
NAMES = dict(reversal="反転の型", cont="継続の型", line_htf="抜けた線に戻る")
PATTERN = dict(DB="二番底(二番天井)", IHS="逆三尊(三尊)", TRI="三角", FLAG="旗", LINE="水平線")
ETYPE = dict({"break": "抜けで入る", "return": "戻りで入る"}, touch1="1回目の戻り", touch2="2回目の戻り")


def pick(cache):
    rng = np.random.default_rng(SEED)
    out = []
    for method in ("reversal", "cont", "line_htf"):
        for lads in (("H4>M15", "H1>M15"), ("H1>M5", "M15>M5")):
            d = T.pick(cache, "USDJPY", lads, method).sort_values(["time", "ladder", "side"]).reset_index(drop=True)
            out.append(d.iloc[int(rng.integers(len(d)))])
    return out


def candles(ax, b, a, z):
    for k, i in enumerate(range(a, z + 1)):
        col = "#2a9d62" if b.c[i] >= b.o[i] else "#d1495b"
        ax.plot([k, k], [b.l[i], b.h[i]], color=col, lw=0.7)
        ax.add_patch(plt.Rectangle((k - 0.32, min(b.o[i], b.c[i])), 0.64, max(abs(b.c[i] - b.o[i]), 1e-5), color=col))
    ticks = np.linspace(0, z - a, 6).astype(int)
    ax.set_xticks(ticks)
    ax.set_xticklabels([pd.Timestamp(b.t[a + k]).strftime("%y-%m-%d\n%H:%M") for k in ticks], fontsize=8)


def level(ax, y, text, color, style="-", x1=None):
    if y == y:
        ax.axhline(y, color=color, ls=style, lw=1.1)
        ax.text(1.005, y, text, color=color, fontsize=8, va="center", transform=ax.get_yaxis_transform())


def draw(mk, r, n, out):
    htf, ltf = r.ladder.split(">")
    H, L = mk.bars(htf), mk.bars(ltf)
    s = 1 if r.side == "long" else -1
    e, end = int(r.i), L.end[int(r.i)]
    j = int(np.searchsorted(H.end, end, side="right")) - 1
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 10))
    topt = L.t[int(r.top_i)]
    own = int(np.searchsorted(H.t, topt, side="right")) - 1
    lo = max(0, own - 90)
    if r.method == "line_htf":
        lo = max(0, int(np.searchsorted(H.t, np.datetime64(pd.Timestamp(r.line_first)))) - 15)
    candles(ax1, H, lo, j)
    hi, low = D.pivots(H.h, H.l, 5)
    for ids, price, m in ((hi, H.h, "v"), (low, H.l, "^")):
        v = ids[(ids >= lo) & (ids + 5 <= j)]
        ax1.plot(v - lo, price[v], m, color="#555", ms=5, ls="none")
    level(ax1, r.target, "利確(押しが始まった所)", "#1d6fb8")
    level(ax1, r.entry, "入る", "black")
    level(ax1, r.stop, "損切り", "#c0392b")
    if r.method == "line_htf":
        brk = int(np.searchsorted(H.t, np.datetime64(pd.Timestamp(r.line_break))))
        level(ax1, r.line, "抜けた水平線", "#b8860b", "--")
        ax1.annotate("抜けた足", (brk - lo, H.c[brk]), xytext=(brk - lo - 12, H.c[brk] + s * 6 * H.a[j] / 4), fontsize=9,
                     arrowprops=dict(arrowstyle="->"))
        a0 = int(np.searchsorted(H.t, np.datetime64(pd.Timestamp(r.line_first))))
        price = H.h if s > 0 else H.l
        v = (hi if s > 0 else low)
        v = v[(v >= a0) & (v < brk)]
        v = v[(s * (r.line - price[v]) >= 0) & (s * (r.line - price[v]) <= 0.5 * H.a[brk])]
        ax1.plot(v - lo, price[v], "o", mfc="none", color="#b8860b", ms=11, ls="none")
    ax1.axvline(own - lo, color="#999", lw=0.8, ls=":")
    way = "上(買いだけ)" if s > 0 else "下(売りだけ)"
    ax1.set_title(f"{n}. 上の足 {htf}: 向き={way}  ▼▲=左右5本の山谷(点線=押しが始まった足)", fontsize=11)
    pts = {k[2:]: int(r[k]) for k in r.index if k.startswith("p_") and r[k] == r[k]} if r.method != "line_htf" else {}
    a = min([int(r.top_i), int(r.break_i), *pts.values()]) - 25
    a = max(0, max(a, e - 420))
    candles(ax2, L, a, e)
    level(ax2, r.target, "利確", "#1d6fb8")
    level(ax2, r.entry, "入る", "black")
    level(ax2, r.stop, "損切り", "#c0392b")
    if r.target_near == r.target_near and abs(r.target_near - r.target) > 1e-9:
        level(ax2, r.target_near, "近い主要な線", "#6a5acd", ":")
    if r.method == "line_htf":
        level(ax2, r.line, "線", "#b8860b", "--")
    else:
        y = L.h if s > 0 else L.l
        t = int(r.break_i)
        if r.pattern == "DB":
            x0, y0, g = pts["N"], y[pts["N"]], 0.0
        else:
            p1, p2 = (pts["N"], pts["N2"]) if r.pattern == "IHS" else (pts["A"], pts["N"])
            x0, y0, g = p1, y[p1], (y[p2] - y[p1]) / (p2 - p1)
        xs = np.array([max(a, min(pts.values())), e])
        ax2.plot(xs - a, y0 + g * (xs - x0), color="#b8860b", ls="--", lw=1.2)
        lab = dict(A="左", N="首", Hd="頭", N2="首2", R="右", B1="下1")
        for k, i in pts.items():
            top_side = k.startswith("N") or (r.pattern in ("TRI", "FLAG") and k == "A")
            price = (L.h if s > 0 else L.l)[i] if top_side else (L.l if s > 0 else L.h)[i]
            if i >= a:
                ax2.annotate(lab[k], (i - a, price), ha="center", va="bottom" if (s > 0) == top_side else "top", fontsize=10)
        ax2.annotate("抜け", (t - a, L.c[t]), xytext=(t - a - 14, L.c[t] + s * 2.5 * L.a[t]), fontsize=9,
                     arrowprops=dict(arrowstyle="->"))
    if int(r.top_i) >= a:
        ax2.annotate("押しの始まり", (int(r.top_i) - a, r.target), fontsize=8, ha="center", va="bottom")
    ax2.plot([e - a], [r.entry], "o", color="black", ms=7)
    ax2.set_title(f"入る足 {ltf}: {NAMES[r.method]} / {PATTERN[r.pattern]} / {ETYPE[r.etype]} / {'買い' if s > 0 else '売り'} "
                  f"/ 判断 {r.time}(世界標準時) / 損1に利益{r.rr_top:.1f} / 損の幅{r.stop_pips:.1f}pips(差の{r.stop_over_spread:.0f}倍)",
                  fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.9, 1))
    fig.savefig(out, dpi=95)
    plt.close(fig)


def main(folder):
    # CORE K61: 描いた絵は作った AI が1枚ずつ開いて、見えた事を ../README.md に書く
    cache, mk = T.Cache(folder), D.Market()
    rows = []
    for n, r in enumerate(pick(cache), 1):
        draw(mk, r, n, D.STUDY / f"charts/c{n}.png")
        rows.append(dict(chart=f"c{n}.png", ladder=r.ladder, method=r.method, pattern=r.pattern, etype=r.etype, side=r.side,
                         time=r.time, entry=r.entry, stop=r.stop, target=r.target, rr=r.rr_top, stop_pips=r.stop_pips))
    pd.DataFrame(rows).to_csv(D.STUDY / "charts/picked.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
