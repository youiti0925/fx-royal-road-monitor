"""docs/research/round70/ の絵: 本筋(日足も4時間足も逆でない)の大きい波(全部の一覧)からくじ81で10場面。差し替えなし。
1枚 = 日足・4時間足(round69 と同じ)・15分足(青=形の線、点線=入る・損切り・利確)。判断の足より後は描かない。

使い方: python pics70.py 5分→1分の出力(mainline.py が mainline_lists.pkl を置いた所)"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "page"))
import numpy as np
import pandas as pd
from PIL import Image

import make as M
import matplotlib.pyplot as plt

import data as D
import mainline as ML
import pics63 as P
import pics69 as Q

OUT = HERE.parents[2] / "docs" / "research" / "round70"
SEED = 81


def shape_lines(mk, r):
    """形の線。[(15分足の位置の並び, 値段の並び)] と、描き始める位置。"""
    ltf = r.ladder.split(">")[1]
    L = mk.bars(ltf)
    s = 1 if r.side == "long" else -1
    e = int(r.i)
    straight = lambda x1, y1, x2, y2: (lambda i: y1 + (y2 - y1) / (x2 - x1) * (i - x1))
    seg = lambda f, a, b: ([a, b], [f(a), f(b)])
    hi, lo = (L.h, L.l) if s > 0 else (L.l, L.h)        # 向きをそろえた「山」「谷」
    if r.source in ML.METHODS[2:]:
        q = [int(r["q_" + k]) for k in ("h1", "h2", "l1", "l2")]
        up = straight(q[0], hi[q[0]], q[1], hi[q[1]])
        dn = straight(q[2], lo[q[2]], q[3], lo[q[3]])
        brk = int(r.brk_i)
        return [seg(up, min(q[:2]), e), seg(dn, min(q[2:]), brk)], min(q)
    if r.source == ML.METHODS[1]:
        ftf = ltf if r.frame == "ltf" else r.ladder.split(">")[0]
        F = mk.bars(ftf)
        a_i = int(r.a_i)
        line = lambda i: r.y0 + r.slope * (i - a_i)
        if ftf == ltf:
            return [seg(line, a_i, e)], a_i
        last = int(np.searchsorted(F.end, L.end[e], side="right"))     # 閉じた足まで
        idx = np.arange(a_i, last + 1)
        x = [int(np.searchsorted(L.t, F.t[i])) if i < len(F.t) else e for i in idx]
        return [([min(v, e) for v in x], [line(i) for i in idx])], x[0]
    if r.method == "line_htf":
        start = int(np.searchsorted(L.t, np.datetime64(pd.Timestamp(r.line_first))))
        a = max(start, e - 400)
        return [([a, e], [r.line, r.line])], max(a, int(r.break_i) - 100)
    a_, n, brk = int(r.p_A), int(r.p_N), int(r.break_i)         # 首の線は首の点から抜けの足まで
    if r.pattern == "IHS":
        n2 = int(r.p_N2)
        return [seg(straight(n, hi[n], n2, hi[n2]), n, brk)], a_
    return [([n, brk], [hi[n], hi[n]])], a_


def entry_panel(mk, r, title=None, far_arrow=False):
    L = mk.bars("M15")
    e = int(r.i)
    lines, s0 = shape_lines(mk, r)
    a = max(0, min(int(s0) - max(8, int((e - s0) * 0.35)), e - 80))
    fig = plt.figure(figsize=(M.W, 3.9), dpi=M.DPI)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.87])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#cccccc")
    o, h, l, c = (y[a:e + 1] for y in (L.o, L.h, L.l, L.c))
    x = np.arange(a, e + 1)
    width = float(np.clip(190 / (len(x) * 1.4), 0.5, 4.0))
    ax.vlines(x, l, h, color="#b0b0b0", lw=max(width * 0.3, 0.4))
    ax.vlines(x, np.minimum(o, c), np.maximum(o, c), color="#666666", lw=width)
    shown = []
    for xs, ys in lines:
        ax.plot(xs, ys, color=P.LINE, lw=2.8, zorder=4, solid_capstyle="round")
        shown += [y for u, y in zip(xs, ys) if u >= a]
    seen = [l.min(), h.max(), r.entry, r.stop, *shown]
    lo, hi = min(seen), max(seen)
    far = far_arrow and max(r.target - hi, lo - r.target) > 0.6 * (hi - lo)    # 遠い利確は矢印の言葉だけ
    if not far:
        lo, hi = min(lo, r.target), max(hi, r.target)
    pad = 0.07 * (hi - lo)
    ax.set_ylim(lo - pad, hi + pad)
    span = e - a
    ax.set_xlim(a - span * 0.02, e + span * 0.24)
    items = [(r.entry, "入る", "black"), (r.stop, "損切り", P.DOT)] + ([] if far else [(r.target, "利確", M.GREEN)])
    if far:
        up = r.target > r.entry
        ax.text(e + span * 0.07, hi if up else lo, "利確 ↑" if up else "利確 ↓", fontsize=12, color=M.GREEN, va="center")
    ys = M.spread([v for v, _, _ in items], 0.065 * (hi - lo), lo, hi)
    for (v, word, col), y in zip(items, ys):
        ax.plot([e - span * 0.25, e + span * 0.05], [v, v], color=col, ls=(0, (4, 2)), lw=1.5, zorder=5)
        ax.text(e + span * 0.07, y, word, fontsize=12, color=col, va="center")
    ax.plot([e], [r.entry], "o", color="black", ms=7, zorder=8)
    if r.source == ML.METHODS[0] and r.method == "reversal":            # 首の線を決める点
        at = [int(r.p_N)] + ([int(r.p_N2)] if r.pattern == "IHS" else [])
        px = L.h if r.side == "long" else L.l
        ax.plot(at, [px[i] for i in at], "o", color=P.LINE, ms=6, zorder=7)
    fig.text(0.03, 0.975, title or "15分足：" + ("ここで買う" if r.side == "long" else "ここで売る"), fontsize=14,
             va="top", weight="bold")
    return M.png(fig)


def scene(mk, r, number, path):
    L = mk.bars("M15")
    when = L.end[int(r.i)]
    act = "買い" if r.side == "long" else "売り"
    fig = plt.figure(figsize=(M.W, 0.45), dpi=M.DPI)
    jst = pd.Timestamp(when) + pd.Timedelta("9h")
    fig.text(0.03, 0.5, f"{number}番　{act}　{jst:%Y年%m月%d日}", fontsize=15, va="center", weight="bold")
    pngs, dirs = [M.png(fig)], {}
    for tf in ("D", "H4"):
        p, dirs[tf] = Q.panel(mk, tf, when, act)
        pngs.append(p)
    pngs.append(entry_panel(mk, r))
    P.stack(path, *pngs)
    return dirs


def sheet(paths, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    pic = Image.new("RGB", (w * 3 + 60, h * 2 + 30), "#dddddd")
    for n, im in enumerate(ims):
        pic.paste(im, ((n % 3) * (w + 30), (n // 3) * (h + 30)))
    pic.save(out)


def pool(got):
    """大きい波の本筋の全部。同じ向き・時刻は1枚。どの方法にあるかを sources に残す。"""
    d = pd.concat([ML.main_line(x[x.ladder.isin(("H4>M15", "H1>M15"))]) for x in got.values()], ignore_index=True)
    src = d.groupby(["side", "time"]).source.agg(lambda s: " / ".join(dict.fromkeys(s))).rename("sources")
    return d.drop_duplicates(["side", "time"]).join(src, on=["side", "time"])


def main(m51):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    d = pool(pd.read_pickle(Path(m51) / "mainline_lists.pkl"))
    rows = P.draw([(lambda r: True, 10)], d, SEED, lambda r: (r.side, r.opp))
    print("pool", len(d))
    paths = []
    for n, r in enumerate(rows, 1):
        paths.append(OUT / f"card_{n:02d}.png")
        dirs = scene(mk, r, n, paths[-1])
        print(n, r.sources, "| drawn:", r.source, r.ladder, r.side, r.time, r.etype, r.pattern, r.get("kind"), r.get("frame"),
              "rr", round(float(r.rr_top), 1), "D", dirs["D"], "H4", dirs["H4"])
    sheet(paths[:5], OUT / "cards_1-5.png")
    sheet(paths[5:], OUT / "cards_6-10.png")


if __name__ == "__main__":
    main(sys.argv[1])
