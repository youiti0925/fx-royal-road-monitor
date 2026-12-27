"""大4h の元の一覧から乱数72で6件(戻さない。差し替えない)を、線・壁・入る所・損切り・利確と一緒に描く。
判断の足より後は描かない。勝ち負けは計算しない。 python ground_charts.py 一覧のフォルダ"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "page"))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import data as D
import ground as G
import ground_tables as GT
import make as P            # 型の線と首の線の点は page/make.py と同じ
import tables as T

SEED = 72
OUT = D.STUDY / "charts/ground"
BL = G.BL
plt.rcParams["font.family"] = "IPAPGothic"
BLUE, PURPLE, RED, GREEN, GREY, ORANGE, BROWN = "#1457c8", "#8e24aa", "#c62828", "#17803a", "#9a9a9a", "#e07b00", "#6d4c41"


def candles(ax, b, a, z):
    x = np.arange(z - a + 1)
    ax.vlines(x, b.l[a:z + 1], b.h[a:z + 1], color=GREY, lw=float(np.clip(420 / len(x), 0.7, 2.6)))
    ax.plot(x, b.c[a:z + 1], ".", color="#666666", ms=1.8)
    ax.set_xticks([])


def level(ax, y, text, color, ls="-", lw=1.4, at=1.005):
    ax.axhline(y, color=color, ls=ls, lw=lw)
    ax.text(at, y, text, color=color, fontsize=10, va="center", transform=ax.get_yaxis_transform())


def swings(ax, b, a, z, count=3):
    """確定した山と谷の直近 count+1 個に HH/LH・HL/LL を書く(z までの足で確定した物だけ)。"""
    ph, pl = D.pivots(b.h, b.l, G.KD)
    for ids, price, up, dn, va, color in ((ph, b.h, "HH", "LH", "bottom", BLUE), (pl, b.l, "HL", "LL", "top", BROWN)):
        ids = ids[ids + G.KD <= z]
        for p, q in zip(ids[-count - 1:-1], ids[-count:]):
            if q >= a:
                ax.text(q - a, price[q], up if price[q] > price[p] else dn, fontsize=10, color=color, ha="center", va=va)


def slant(ax, ground, s, tf, n, a, z, b, entry):
    """所有者の決まりの斜めの線(支える側だけ)。始点と2点目、タッチに印。値段がもう越えた線は点線。"""
    x = ground.slant(s, tf, n)
    line = x["support"]["final"] if x else None
    if not line:
        return "斜めの線なし"
    first = x["first"]
    i0, i1 = first + line["a"], z
    xs = np.array([max(i0, a), i1])
    holds = BL.at(line, x["n"] - 1) <= s * entry
    ax.plot(xs - a, s * BL.at(line, xs - first), color=ORANGE, lw=2.0 if holds else 1.0, ls="-" if holds else ":")
    for c in x["support"]["all"]:          # K18 で残さなかった線は薄く
        if c["b"] != line["b"]:
            xr = np.array([max(first + c["a"], a), z])
            ylim = ax.get_ylim()
            ax.plot(xr - a, s * BL.at(c, xr - first), color=ORANGE, lw=0.7, alpha=0.3)
            ax.set_ylim(ylim)
    price = b.l if s > 0 else b.h
    for k, m, size in ((line["a"], "s", 8), (line["b"], "s", 8), *((t, "o", 7) for t in line["touches"])):
        if first + k >= a:
            ax.plot(first + k - a, price[first + k], m, mfc="none", color=ORANGE, ms=size)
    return ("橙=支える斜めの線" if holds else "橙の点線=値段が越えた斜めの線(根拠に数えない)") + ("(実体を横切る)" if line["body"] else "")


def draw(mk, ground, r, n, path):
    s = 1 if r.side == "long" else -1
    H, L = mk.bars("H4"), mk.bars("M15")
    e = int(r.i)
    end = L.end[e]
    j = int(np.searchsorted(H.end, end, side="right")) - 1
    f = ground.features(r, bool(r.shape))
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 12), gridspec_kw=dict(height_ratios=(1, 1.15)))

    # 上の足
    start = int(np.nonzero((H.l if s > 0 else H.h)[:j + 1] == f["fib_start"])[0][-1]) \
        if ((H.l if s > 0 else H.h)[:j + 1] == f["fib_start"]).any() else max(0, j - 250)
    a = max(0, min(start - 10, j - 120))
    candles(ax1, H, a, j)
    swings(ax1, H, a, j)
    note = slant(ax1, ground, s, "H4", j + 1, a, j, H, r.entry)
    top = float(f["fib_end"])
    band = sorted(top - (top - f["fib_start"]) * k for k in (G.FIB_LO, G.FIB_HI))
    ax1.axhspan(*band, color="#ffd54f", alpha=0.25, lw=0)
    ax1.text(0.01, band[1], "波の 50〜61.8%", fontsize=10, va="bottom", transform=ax1.get_yaxis_transform(), color="#8d6e00")
    if start >= a:
        ax1.plot([start - a, int(np.searchsorted(H.t, L.t[int(r.top_i)], side="right") - 1) - a],
                 [f["fib_start"], top], color=BLUE, lw=3, alpha=0.45)
    if f.get("flip_lo") == f.get("flip_lo") and f.get("flip_lo") is not None:
        ax1.axhspan(f["flip_lo"], max(f["flip_hi"], f["flip_lo"] + 0.01), color=GREEN, alpha=0.3, lw=0)
        ax1.text(0.30, f["flip_hi"], "役目が変わった線", fontsize=10, color=GREEN, va="bottom", transform=ax1.get_yaxis_transform())
    nxt = s * (np.floor(s * r.entry) + 1)          # 先の1円のキリ番
    lo, hi = ax1.get_ylim()
    for v, text in ((f["wall_line"], "日足・週足の線"), (nxt, "1円のキリ番")):
        if v == v and lo - 2 < v < hi + 2:
            level(ax1, v, text, BROWN, ":", 1.6)
    level(ax1, r.entry, "入る", "black", "-", 0.9)
    ax1.set_title(f"{n}. 4時間足(大きい流れ)  {'買い' if s > 0 else '売り'}  形={f['struct_H4']}({f['swing_H4']})  {note}", fontsize=12)

    # 入る足
    pts, neck = (None, None)
    if r.method != "line_htf":
        pts, neck = P.shape_points(L, r, s)
        first = pts[0][0]
    else:
        first = int(r.top_i)
    a2 = max(0, first - max(30, int((e - first) * 0.35)))
    a2 = max(a2, e - 500)
    candles(ax2, L, a2, e)
    swings(ax2, L, a2, e, 2)
    note2 = slant(ax2, ground, s, "M15", e + 1, a2, e, L, r.entry)
    if pts:
        ax2.plot([p[0] - a2 for p in pts if p[0] >= a2], [p[1] for p in pts if p[0] >= a2], color=PURPLE, lw=2.4)
        ax2.plot([max(neck[0][0], a2) - a2, neck[1][0] - a2], [neck[0][1], neck[1][1]], color="#222222", lw=0.9)
    else:
        level(ax2, r.line, "抜けた水平線", "#222222", "-", 0.9)
    lo, hi = ax2.get_ylim()
    lo, hi = min(lo, r.stop), max(hi, r.stop)
    span = hi - lo
    level(ax2, r.entry, "入る", "black", "-", 1.0)
    level(ax2, r.stop, "損切り", RED, (0, (4, 2)), 1.8)
    if (r.target - hi if s > 0 else lo - r.target) <= 0.8 * span:
        level(ax2, r.target, "利確", GREEN, (0, (4, 2)), 1.8)
        lo, hi = min(lo, r.target), max(hi, r.target)
    else:
        ax2.text(0.02, 0.97 if s > 0 else 0.03, f"利確はもっと{'上' if s > 0 else '下'}({r.target:.2f})", color=GREEN,
                 fontsize=11, transform=ax2.transAxes, va="top" if s > 0 else "bottom")
    for v, text in ((f["wall_line"], "日足・週足の線"), (nxt, "1円のキリ番")):
        if v == v and lo - 0.3 * span < v < hi + 0.3 * span:
            level(ax2, v, text, BROWN, ":", 1.6)
            lo, hi = min(lo, v), max(hi, v)
    ax2.set_ylim(lo - 0.06 * (hi - lo), hi + 0.06 * (hi - lo))
    ax2.plot([e - a2], [r.entry], "o", color="black", ms=8, zorder=5)
    ax2.set_title(f"15分足(入る所)  判断 {r.time}(世界標準時)  {note2}", fontsize=12)
    fig.tight_layout(rect=(0, 0, 0.9, 1))
    fig.savefig(path, dpi=90, metadata={"Software": None})
    plt.close(fig)
    return f


def main(folder):
    rows, shapes = GT.base(T.Cache(folder), "大4h")
    rows = rows.assign(shape=[(r.side, r.time) in shapes for r in rows.itertuples()])
    rows = rows.sort_values(["time", "side"], kind="stable").reset_index(drop=True)
    pick = np.random.default_rng(SEED).choice(len(rows), 6, replace=False)
    mk = D.Market()
    ground = G.Ground(mk)
    OUT.mkdir(parents=True, exist_ok=True)
    key = []
    for n, k in enumerate(pick, 1):
        r = rows.iloc[int(k)]
        f = draw(mk, ground, r, n, OUT / f"g{n}.png")
        keep = ("struct_H4", "struct_ltf", "slant_htf", "slant_ltf", "slant_htf_body", "slant_ltf_body", "axis_a", "axis_b",
                "axis_c", "axes", "e_agree", "e_disagree", "e_unknown", "six_block", "five", "wall_r1_dist_atrE",
                "wall_r1_dist_atrD", "fib_big_now", "entry_strategy_now")
        key.append(dict(chart=f"g{n}.png", time=r.time, side=r.side, method=r.method, pattern=r.pattern, etype=r.etype,
                        entry=r.entry, stop=r.stop, target=r.target, **{c: f[c] for c in keep},
                        **{c: f["item_" + c] for c in G.EIGHT}))
    pd.DataFrame(key).to_csv(OUT / "picked.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(key).T.to_string())


if __name__ == "__main__":
    main(sys.argv[1])
