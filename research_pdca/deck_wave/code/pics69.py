"""docs/research/round69/ の絵: 1枚に 日足・上の足(4時間か1時間)・15分足 を縦に並べ、足ごとに
向きの矢印1つ、短い言葉1つ、向きを決めている線1本(押し安値/戻り高値。data.states と同じ線)。
組1 = round68 の同じ6場面(くじ79)。組2 = 元の一覧の大きい波からくじ80(日足が逆3枚・同じ向き3枚)。差し替えなし。
判断の足より後は描かない。向きは閉じた足だけ(灰色の右端の1本は、まだ閉じていない分)。勝ち負けは計算しない。

使い方: python pics69.py long2の出力 元の一覧"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "page"))
import numpy as np
import pandas as pd

import make as M
import matplotlib.pyplot as plt

import against as A
import data as D
import long as G
import long2 as N
import pics63 as P
import scan as S
import slant as SL
import tables as T

OUT = HERE.parents[2] / "docs" / "research" / "round69"
KD = S.P["kd"]
NAME = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足")
LINE_NAME = {1: "押し安値", -1: "戻り高値"}


def panel(mk, tf, when, head, mark=None):
    """when(判断の足が閉じた時刻)までの1枚。mark = 入る値段。"""
    b = mk.bars(tf)
    n = int(np.searchsorted(b.end, when, side="right"))
    v, at, value = A.deciding(b, A.trace(b), n)[:3]
    show = dict(D=70, H4=90, H1=110, M15=160)[tf]
    x0 = max(0, n - show)
    if at is not None and at < x0 + 3:
        x0 = max(0, at - 6)
    extra, m = None, mk.m1
    if n < len(b.t) and b.t[n] < when:                     # まだ閉じていない足。判断の時までの1分足だけ
        i, j = np.searchsorted(mk.m1t, [b.t[n], when])
        if j > i:
            extra = (m.o.values[i], mk.m1h[i:j].max(), mk.m1l[i:j].min(), m.c.values[j - 1])
    o, h, l, c = (y[x0:n] for y in (b.o, b.h, b.l, b.c))
    if extra:
        o, h, l, c = (np.r_[y, w] for y, w in zip((o, h, l, c), extra))
    x = np.arange(x0, x0 + len(o))
    fig = plt.figure(figsize=(M.W, 2.9), dpi=M.DPI)
    ax = fig.add_axes([0.02, 0.03, 0.96, 0.74])
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#cccccc")
    width = float(np.clip(190 / (len(x) * 1.4), 0.6, 3.5))
    ax.vlines(x, l, h, color="#b0b0b0", lw=max(width * 0.3, 0.5))
    ax.vlines(x, np.minimum(o, c), np.maximum(o, c), color="#666666", lw=width)
    seen = [l.min(), h.max()] + ([value] if value is not None else [])
    lo, hi = min(seen), max(seen)
    ax.set_ylim(lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo))
    end = x[-1]
    ax.set_xlim(x0 - len(x) * 0.02, end + len(x) * 0.16)
    word = {1: "上向き", -1: "下向き", 0: "向きが決まらない"}[v]
    col = {1: M.GREEN, -1: P.DOT, 0: "#444444"}[v]
    fig.text(0.03, 0.965, f"{NAME[tf]}：{word}", fontsize=14, va="top", weight="bold", color=col)
    if value is not None:
        ax.plot([at, end], [value, value], color=P.LINE, lw=2.6, zorder=4)
        ax.plot([at], [value], "o", color=P.LINE, ms=6, zorder=5)
        side = "超える" if v < 0 else "割る"
        fig.text(0.03, 0.865, f"青い線（{LINE_NAME[v]}）を足の終わりで{side}まで{word}", fontsize=10, va="top", color=P.LINE)
    if v:
        ax.annotate("", xy=(0.945, 0.74 if v > 0 else 0.26), xytext=(0.945, 0.26 if v > 0 else 0.74),
                    xycoords="axes fraction", arrowprops=dict(arrowstyle="-|>", color=col, lw=3.5, mutation_scale=22))
    if mark is not None:
        ax.plot([end], [mark], "o", color="black", ms=8, zorder=8)
        ax.annotate("ここで" + head, xy=(end, mark), xytext=(-8, -16 if head == "売り" else 12),
                    textcoords="offset points", fontsize=11, ha="right", weight="bold",
                    bbox=dict(fc="white", ec="none", pad=1))
    return M.png(fig), v


def scene(mk, r, number, path):
    htf, ltf = r.ladder.split(">")
    L = mk.bars(ltf)
    when = L.end[int(r.i)]
    act = "買い" if r.side == "long" else "売り"
    fig = plt.figure(figsize=(M.W, 0.45), dpi=M.DPI)
    jst = pd.Timestamp(when) + pd.Timedelta("9h")
    fig.text(0.03, 0.5, f"{number}番　{act}　{jst:%Y年%m月%d日}", fontsize=15, va="center", weight="bold")
    pngs, dirs = [M.png(fig)], {}
    for tf in ("D", htf, "M15"):
        p, v = panel(mk, tf, when, act, float(r.entry) if tf == "M15" else None)
        pngs.append(p)
        dirs[tf] = v
    P.stack(path, *pngs)
    for tf in ("W", "H4", "H1"):
        b = mk.bars(tf)
        n = int(np.searchsorted(b.end, when, side="right"))
        dirs[tf] = int(mk.state(tf, KD)[0][n - 1])
    print(path.name, r.ladder, r.side, r.time, dirs)


def sheet(paths, out):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    pic = Image.new("RGB", (w * 3 + 60, h * 2 + 30), "#dddddd")
    for n, im in enumerate(ims):
        pic.paste(im, ((n % 3) * (w + 30), (n // 3) * (h + 30)))
    pic.save(out)


def main(long_dir, cache_dir):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    d = G.passed(G.load(long_dir, N.variant("both", "m039", "07")))
    d = d[(d.group == "A") & (d.ladder.map(SL.SIZE) == "big")].drop_duplicates(["side", "time"])
    first = P.draw([(lambda r: True, 6)], d, 79, lambda r: (r.side, r.opp))        # round68 と同じ
    base = SL.base_lists(cache_dir)["big"].drop_duplicates(["side", "time"])
    anti = np.where(base.side == "long", "下", "上")
    base = base.assign(daily_anti=base.dir_D == anti, daily_same=(base.dir_D != anti) & (base.dir_D != "不明"))
    second = P.draw([(lambda r: r.daily_anti, 3), (lambda r: r.daily_same, 3)], base, 80, lambda r: (r.side, r.opp))
    for tag, rows in (("a", first), ("b", second)):
        paths = []
        for n, r in enumerate(rows, 1):
            paths.append(OUT / f"{tag}_{n:02d}.png")
            scene(mk, r, n if tag == "a" else n + 6, paths[-1])
        sheet(paths, OUT / f"all_{tag}.png")


if __name__ == "__main__":
    main(*sys.argv[1:3])
