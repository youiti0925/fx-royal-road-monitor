"""帯を先に待つ探し方の絵10枚(種84)。日足・波の足・15分足。どれも入る足の終わりまで。勝ち負けは無い。
使い方: python pics77.py zonefirst.pkl"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pandas as pd

import data as D
import pics70 as Q
import zonefirst as Z

SEED = 84
NAMES = dict(DB="二番底の型", IHS="逆三尊の型", FLAG="旗の型", TRI="三角の型", SYM="三角の型", FLAT="三角の型", WEDGE="くさびの型")
SELL = dict(DB="二番天井の型", IHS="三尊の型")


def pool(E):
    """大きい波・始まり=押し安値・帯50〜61.8%・型が帯の中・決まりを通る。訪問ごとに最初の1件。"""
    e = E[(E.wave == "push") & (E.zone == "50-61.8") & (E.margin == 0) & (E.dead_on == "wave") & (E.inzone == 1)
          & (E.blocked == "") & E.ladder.isin(("H4>M15", "H1>M15"))]
    e = e.sort_values(["time", "ladder"], kind="stable").drop_duplicates(["ladder", "side", "visit"])
    return e.drop_duplicates(["side", "time"]).reset_index(drop=True)


def candles(B, a, b, title, extra=0.25):
    fig = Q.plt.figure(figsize=(Q.M.W, 3.9), dpi=Q.M.DPI)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.87])
    ax.set_xticks([])
    ax.set_yticks([])
    x = np.arange(a, b + 1)
    w = float(np.clip(190 / (len(x) * 1.4), 0.5, 4.0))
    ax.vlines(x, B.l[x], B.h[x], color="#b0b0b0", lw=max(w * 0.3, 0.4))
    ax.vlines(x, np.minimum(B.o[x], B.c[x]), np.maximum(B.o[x], B.c[x]), color="#666666", lw=w)
    ax.set_xlim(a - 0.02 * (b - a), b + extra * (b - a))
    fig.text(0.03, 0.975, title, fontsize=14, va="top", weight="bold")
    return fig, ax


def band(ax, r, x):
    lo, hi = sorted((r.zone_lo, r.zone_hi))
    ax.axhspan(lo, hi, color="#ffd54f", alpha=0.55, zorder=0)
    ax.text(x, (lo + hi) / 2, "待つ帯", fontsize=11, va="center")


def wave_panel(mk, r):
    htf, ltf = r.ladder.split(">")
    H, L = mk.bars(htf), mk.bars(ltf)
    T = L.end[int(r.i)]
    j = int(np.searchsorted(H.end, T, side="right")) - 1
    s = 1 if r.side == "long" else -1
    i0 = int(r.wave_start_j)
    top = int(np.searchsorted(H.t, L.t[int(r.top_i)], side="right")) - 1
    a = max(0, min(i0 - 15, j - 60))
    fig, ax = candles(H, a, j, f"{dict(H4='4時間足', H1='1時間足')[htf]}：波(緑の点線)と待つ帯")
    lo_, hi_ = ax.get_ylim()
    ax.set_ylim(lo_ - 0.06 * (hi_ - lo_), hi_ + 0.06 * (hi_ - lo_))
    band(ax, r, j + 0.03 * (j - a))
    ax.plot([i0, top], [r.wave_start, r.target], color="#2e7d32", ls=(0, (3, 2)), lw=1.6, marker="o", ms=7)
    up = "下" if s > 0 else "上"
    ax.annotate("始まり", (i0, r.wave_start), xytext=(0, -16 * s), textcoords="offset points", ha="center",
                va="center", fontsize=12, color="#2e7d32")
    ax.annotate("端", (top, r.target), xytext=(0, 14 * s), textcoords="offset points", ha="center", va="center",
                fontsize=12, color="#2e7d32")
    ax.plot([j + 0.5], [r.entry], "o", color="black", ms=8, zorder=9)
    return Q.M.png(fig)


def shape(L, r):
    """型の線(点と点を結ぶ線と首の線)。戻り値: [(x, y, 太さ)], 点の位置。"""
    s = 1 if r.side == "long" else -1
    hi, lo = (L.h, L.l) if s > 0 else (L.l, L.h)
    p = {k: int(v) for k, v in (x.split(":") for x in r.pts.split(";"))}
    e = int(r.i)
    ray = lambda x1, y1, x2, y2: ([x1, e], [y1, y1 + (y2 - y1) / max(x2 - x1, 1) * (e - x1)], 2.4)
    if "h1" in p:
        lines = [ray(p["h1"], hi[p["h1"]], p["h2"], hi[p["h2"]]), ray(p["l1"], lo[p["l1"]], p["l2"], lo[p["l2"]])]
        marks = [(p[k], hi[p[k]]) for k in ("h1", "h2")] + [(p[k], lo[p[k]]) for k in ("l1", "l2")]
    elif r.pattern == "DB":
        lines = [([p["N"], e], [hi[p["N"]]] * 2, 2.4)]
        marks = [(p["A"], lo[p["A"]]), (p["N"], hi[p["N"]]), (p["R"], lo[p["R"]])]
    elif r.pattern == "IHS":
        lines = [ray(p["N"], hi[p["N"]], p["N2"], hi[p["N2"]])]
        marks = [(p["A"], lo[p["A"]]), (p["N"], hi[p["N"]]), (p["Hd"], lo[p["Hd"]]), (p["N2"], hi[p["N2"]]),
                 (p["R"], lo[p["R"]])]
    else:                                                   # scan.py の旗・三角: A,N=山 B1,R=谷
        lines = [ray(p["A"], hi[p["A"]], p["N"], hi[p["N"]]), ray(p["B1"], lo[p["B1"]], p["R"], lo[p["R"]])]
        marks = [(p["A"], hi[p["A"]]), (p["N"], hi[p["N"]]), (p["B1"], lo[p["B1"]]), (p["R"], lo[p["R"]])]
    return lines, marks


def entry_panel(mk, r):
    ltf = r.ladder.split(">")[1]
    L = mk.bars(ltf)
    e = int(r.i)
    lines, marks = shape(L, r)
    a = max(0, min(min(x for x, _ in marks) - 20, e - 80))
    fig, ax = candles(L, a, e, f"15分足：{(SELL if r.side == 'short' and r.pattern in SELL else NAMES)[r.pattern]}を抜けて入る")
    vals = [L.l[a:e + 1].min(), L.h[a:e + 1].max(), r.stop, r.target]
    pad = 0.08 * (max(vals) - min(vals))
    ax.set_ylim(min(vals) - pad, max(vals) + pad)
    band(ax, r, a)
    if r.flip == 1:
        lo, hi = sorted((r.flip_lo, r.flip_hi))
        ax.axhspan(lo, max(hi, lo + pad * 0.08), color="#1457c8", alpha=0.3, zorder=1)
        ax.text(a, max(hi, lo), "転換の線", fontsize=11, color="#1457c8", va="bottom")
    for xs, ys, lw in lines:
        ax.plot(xs, ys, color="#1457c8", lw=lw, zorder=4)
    ax.plot(*zip(*marks), "o", color="#1457c8", ms=6, zorder=5)
    for v, word, col in ((r.target, "利確", "#2e7d32"), (r.entry, "入る", "black"), (r.stop, "損切り", "#c62828")):
        ax.plot([e - 0.25 * (e - a), e + 0.05 * (e - a)], [v, v], color=col, ls=(0, (4, 2)), lw=1.5)
        ax.text(e + 0.07 * (e - a), v, word, color=col, fontsize=12, va="center")
    ax.plot([e], [r.entry], "o", color="black", ms=7, zorder=8)
    return Q.M.png(fig)


def card(mk, r, n, path):
    when = mk.bars("M15").end[int(r.i)]
    act = "買い" if r.side == "long" else "売り"
    fig = Q.plt.figure(figsize=(Q.M.W, 0.45), dpi=Q.M.DPI)
    jst = pd.Timestamp(when) + pd.Timedelta("9h")
    fig.text(0.03, 0.5, f"{n}番　{act}　{jst:%Y年%m月%d日}", fontsize=15, va="center", weight="bold")
    d_png, d_dir = Q.Q.panel(mk, "D", when, act)
    Q.P.stack(path, Q.M.png(fig), d_png, wave_panel(mk, r), entry_panel(mk, r))


def main(pkl):
    mk = D.Market()
    Z.OUT.mkdir(parents=True, exist_ok=True)
    d = pool(pd.read_pickle(pkl)[1])
    pick = d.iloc[np.sort(np.random.default_rng(SEED).choice(len(d), 10, replace=False))]
    print("pool", len(d))
    paths, rows = [], []
    for n, r in enumerate(pick.itertuples(), 1):
        paths.append(Z.OUT / f"card_{n:02d}.png")
        card(mk, r, n, paths[-1])
        rows.append(dict(card=n, ladder=r.ladder, side=r.side, time=r.time, pattern=r.pattern, rr=r.rr, flip=r.flip,
                         entry=r.entry, stop=r.stop, target=r.target, wave_start=r.wave_start))
    t = pd.DataFrame(rows)
    t.to_csv(D.STUDY / "tables" / "zonefirst_cards.csv", index=False, encoding="utf-8-sig")
    print(t.to_string(index=False))
    Q.sheet(paths[:5], Z.OUT / "cards_1-5.png")
    Q.sheet(paths[5:], Z.OUT / "cards_6-10.png")


if __name__ == "__main__":
    main(sys.argv[1])
