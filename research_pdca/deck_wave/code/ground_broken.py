"""所有者に聞くための絵3枚: 値段が終値で割った斜めの線を、残す(イ)・外す(ロ)・新しい一番端から引き直す(ハ)。
大4h の入りのうち、支える側の一番急な線(60本)が割れている場面を乱数73の順で見る。勝ち負けは計算しない。
ハの「引き直し」は AI の1つの読み: 割れた後の一番端の山谷より先まで出た山谷を外して、同じ関数に渡す。
使い方: python ground_broken.py 一覧のフォルダ [何番目の場面か。0から]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import data as D
import ground as G
import ground_tables as GT
import tables as T

SEED = 73
OUT = D.REPO / "docs/research/round62"


def redraw(ground, n, s, first_close_through):
    """割れた後の一番端から引き直した線(一番急な1本)。引けなければ None。"""
    a = max(0, n - G.USE)
    window = ground.candles("H4", a, n)
    atr_w, pip = G.live_atr(window, period=14), D.pip_size(ground.mk.pair)
    kind = "LOW" if s > 0 else "HIGH"
    piv = [dict(index=p.index, price=p.price, kind=p.kind, scale=p.scale)
           for p in G.detect_multi_scale_pivots(window, atr_m5=atr_w)]
    new = [p for p in piv if p["kind"] == kind and p["index"] >= first_close_through - a]
    if not new:
        return None
    end = min(s * p["price"] for p in new)
    piv = [p for p in piv if p["kind"] != kind or s * p["price"] >= end]
    t = G.detect_extreme_anchored_trendline(piv, kind=kind, tolerance_pip=max(0.5, atr_w / pip * G.TOL_MULT),
                                            pip_size=pip, top_k=1, **G.OWNER_LINE)
    if t is None:
        return None
    slope = t.slope_pip_per_bar * pip
    return dict(a=a + t.start_index, slope=slope, now=t.intercept_price + slope * (n - 1 - a))


def scenes(folder):
    """割れた場面を乱数73の順に。(行, n, 向き, 割れた線, ほかに割れていない線の数, 引き直した線)"""
    rows, _ = GT.base(T.Cache(folder), "大4h")
    rows = rows.sort_values(["time", "side"], kind="stable").reset_index(drop=True)
    mk = D.Market()
    ground, H, L = G.Ground(mk), mk.bars("H4"), mk.bars("M15")
    found, seen = [], set()
    for r in rows.itertuples():
        s = 1 if r.side == "long" else -1
        n = int(np.searchsorted(H.end, L.end[int(r.i)], side="right"))
        if (n, s) in seen:
            continue
        seen.add((n, s))
        lines = ground.owner_lines("H4", n, G.USE)["LOW" if s > 0 else "HIGH"]["top"]
        if not lines:
            continue
        v = lines[0]
        x = np.arange(v["a"] + 1, n)
        through = x[s * (H.c[x] - (v["now"] - v["slope"] * (n - 1 - x))) < 0]
        if len(through) and s * (H.c[n - 1] - v["now"]) < 0:        # 今も割れたまま
            others = sum(not u["broken"] for u in lines[1:])
            found.append((r, n, s, v, others, redraw(ground, n, s, int(through[0]))))
    order = np.random.default_rng(SEED).permutation(len(found))
    return mk, [found[i] for i in order]


def draw(H, n, line, path, name):
    a = max(0, n - G.USE)
    fig, ax = plt.subplots(figsize=(7.2, 6), dpi=100)
    x = np.arange(n - a)
    ax.vlines(x, H.l[a:n], H.h[a:n], color="#777777", lw=2)
    lo, hi = H.l[a:n].min(), H.h[a:n].max()
    pad = 0.08 * (hi - lo)
    if line:
        xs = np.array([max(line["a"], a), n - 1])
        ax.plot(xs - a, line["now"] - line["slope"] * (n - 1 - xs), color="#e07b00", lw=6, solid_capstyle="round")
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n - a - 0.3)
    ax.axis("off")
    ax.text(0.01, 0.99, name, transform=ax.transAxes, fontsize=44, va="top", fontname="IPAPGothic")
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.99)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def main(folder, which=None):
    mk, found = scenes(folder)
    ok = [k for k, f in enumerate(found) if f[4] == 0 and f[5]]
    print("割れた場面", len(found), "うち 3枚が違う絵になる(ほかの線も割れていて、引き直せる)", len(ok))
    k = ok[0] if which is None else int(which)
    r, n, s, v, others, new = found[k]
    print("順番", k, "飛ばした数", k, "理由", [("別の線が残る" if f[4] else "引き直せない") for f in found[:k]
                                        if f[4] or not f[5]], r.time, r.side)
    OUT.mkdir(parents=True, exist_ok=True)
    for file, line, name in (("a_keep", v, "イ"), ("b_drop", None, "ロ"), ("c_redraw", new, "ハ")):
        draw(mk.bars("H4"), n, line, OUT / f"{file}.png", name)


if __name__ == "__main__":
    main(*sys.argv[1:])
