"""docs/research/round63/ の絵(slant_ret 6枚・tri_slant 4枚・both_sides 4枚)。
slant と tri は読み first(抜けの前に終値が線を越えていない物)から引く。一覧が変わったので、同じ種でも新しいくじ。
判断の足より後は描かない。勝ち負けは計算しない。くじで引いて、見た目で差し替えない。
使い方: python pics63.py slantの出力フォルダ triの出力フォルダ bothの出力フォルダ"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(str(HERE.parent / "page"))
import numpy as np
import pandas as pd
from PIL import Image

import make as M          # panel・png・spread・big_panel(page/make.py)
import matplotlib.pyplot as plt

import both as B
import data as D
import ground as G
import slant as SL
import tri_slant as TS

OUT = D.REPO / "docs/research/round63"
TF = dict(M1="1分足", M5="5分足", M15="15分足", H1="1時間足", H4="4時間足")


def stack(path, *pngs):
    ims = [Image.open(io.BytesIO(p)).convert("RGB") for p in pngs]
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)), "white")
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height
    out.save(path)


def candles(ax, x, h, l, n_shown):
    ax.vlines(x, l, h, color=M.GREY, lw=float(np.clip(330 / (n_shown * 1.62), 0.6, 3.0)))


def labels(ax, items, x_from, x_text, lo, hi):
    unit = hi - lo
    ys = M.spread([v[0] for v in items], 0.075 * unit, lo + 0.04 * unit, hi - 0.04 * unit)
    for (v, text, col), y in zip(items, ys):
        ax.annotate(text, xy=(x_from, v), xytext=(x_text, y), fontsize=11, color=col, va="center",
                    arrowprops=dict(arrowstyle="-", color=col, lw=0.8, shrinkA=0, shrinkB=0))


def frame_view(mk, ltf, frame_tf, e):
    """線の足の閉じた足と、まだ閉じていない分(判断の足まで)の1本。戻り値: (足, 高値, 安値, 入る足の位置→x)。"""
    L, A = mk.bars(ltf), mk.bars(frame_tf)
    if frame_tf == ltf:
        return A, A.h[:e + 1], A.l[:e + 1], lambda u: float(u)
    j = int(np.searchsorted(A.end, L.end[e], side="right")) - 1
    k = np.arange(np.searchsorted(L.t, A.end[j]), e + 1)
    h, l = A.h[:j + 1], A.l[:j + 1]
    if len(k):
        h, l = np.r_[h, L.h[k].max()], np.r_[l, L.l[k].min()]

    def x(u):
        i = int(np.searchsorted(A.t, L.t[u], side="right")) - 1
        return i + min(max(float((L.t[u] - A.t[i]) / (A.end[i] - A.t[i])), 0.0), 1.0)
    return A, h, l, x


def title(fig, text):
    fig.text(0.02, 0.975, text, fontsize=13, va="top", weight="bold")


LINE, DOT = "#1457c8", "#c62828"


def plain(mk_bars, x0, x1, extra=None):
    """値段の足(実体とひげ)。extra は まだ閉じていない最後の足 (o, h, l, c)。"""
    fig = plt.figure(figsize=(M.W, 5.0), dpi=M.DPI)
    ax = fig.add_axes([0.02, 0.015, 0.96, 0.84])      # 上の余白に番号の言葉
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#cccccc")
    B_ = mk_bars
    o, h, l, c = (v[x0:x1] for v in (B_.o, B_.h, B_.l, B_.c))
    if extra:
        o, h, l, c = (np.r_[v, w] for v, w in zip((o, h, l, c), extra))
    x = np.arange(x0, x0 + len(o))
    width = float(np.clip(190 / (len(x) * 1.4), 0.5, 5.0))
    ax.vlines(x, l, h, color="#b0b0b0", lw=max(width * 0.3, 0.5))
    ax.vlines(x, np.minimum(o, c), np.maximum(o, c), color="#777777", lw=width)
    return fig, ax, l, h


def finish(fig, ax, lows, highs, a, ex, r, s, events, line_values):
    """赤い丸(番号つき)と、損切り・利確の点線(1語ずつ)。events = [(x, y, 言葉)]。"""
    seen = [*lows, *highs, r.stop, r.entry, *line_values]
    lo, hi = min(seen), max(seen)
    near = (r.target - hi if s > 0 else lo - r.target) <= 0.6 * (hi - lo)
    if near:
        lo, hi = min(lo, r.target), max(hi, r.target)
    rng = hi - lo
    lo, hi = lo - 0.13 * rng, hi + 0.13 * rng
    ax.set_ylim(lo, hi)
    span = max(ex - a, 1)
    ax.set_xlim(a - span * 0.03, ex + span * 0.3)
    unit = hi - lo
    ax.axhline(r.stop, xmax=0.82, color="black", ls=(0, (4, 2)), lw=1.6)
    ax.text(ex + span * 0.29, r.stop, "損切り", fontsize=13, va="center", ha="right", bbox=dict(fc="white", ec="none", pad=1))
    if near:
        ax.axhline(r.target, xmax=0.82, color=M.GREEN, ls=(0, (4, 2)), lw=1.6)
        ax.text(ex + span * 0.29, r.target, "利確", fontsize=13, color=M.GREEN, va="center", ha="right",
                bbox=dict(fc="white", ec="none", pad=1))
    else:
        y = hi - 0.04 * unit if s > 0 else lo + 0.04 * unit
        ax.text(ex + span * 0.29, y, "利確 ↑" if s > 0 else "利確 ↓", fontsize=13, color=M.GREEN, va="center", ha="right")
    placed = []
    for n, (px, py, word) in enumerate(events):
        while any(abs(px - qx) < span * 0.05 and abs(py - qy) < unit * 0.04 for qx, qy in placed):
            px += span * 0.05                           # 重なる丸は右へずらす
        placed.append((px, py))
        num = word.split()[0]
        ax.plot([px], [py], "o", color=DOT, ms=15, zorder=8)
        ax.text(px, py, num, color="white", fontsize=10, ha="center", va="center", zorder=9, weight="bold")
    # 番号の言葉は絵の上の余白に順に並べる(線や足に重ねない)
    for n, (_, _, word) in enumerate(events):
        fig.text(0.05, 0.965 - 0.038 * n, word, fontsize=13, color=DOT, va="center")
    return M.png(fig)


def slant_panel(mk, r):
    htf, ltf = r.ladder.split(">")
    ftf = ltf if r.frame == "ltf" else htf
    s = 1 if r.side == "long" else -1
    e, brk, touch, a_i = int(r.i), int(r.brk_i), int(r.touch_i), int(r.a_i)
    A, h, l, xof = frame_view(mk, ltf, ftf, e)
    ex = xof(e)
    a = max(0, a_i - max(5, int((ex - a_i) * 0.08)))
    extra = None
    if ftf != ltf:
        L = mk.bars(ltf)
        k = np.arange(np.searchsorted(L.t, A.end[len(h) - 2]), e + 1)
        if len(h) > int(np.searchsorted(A.end, L.end[e], side="right")):
            extra = (L.o[k[0]], L.h[k].max(), L.l[k].min(), L.c[k[-1]])
    last = int(np.searchsorted(A.end, mk.bars(ltf).end[e], side="right")) if ftf != ltf else e + 1
    fig, ax, lows, highs = plain(A, a, last, extra)
    line = lambda i: r.y0 + r.slope * (i - a_i)
    ax.plot([a_i, ex], [line(a_i), line(ex)], color=LINE, lw=3.2, solid_capstyle="round", zorder=4)
    tx = xof(touch)
    events = [(brk, A.c[brk], "1 抜ける" if s > 0 else "1 割れる"), (tx, line(tx), "2 戻って触れる"), (ex, r.entry, "3 入る")]
    return finish(fig, ax, lows, highs, a, ex, r, s, events, [line(a_i), line(ex)])


def shape_lines(L, h1, h2, l1, l2):
    up = lambda i: L.h[h1] + (L.h[h2] - L.h[h1]) / (h2 - h1) * (i - h1)
    dn = lambda i: L.l[l1] + (L.l[l2] - L.l[l1]) / (l2 - l1) * (i - l1)
    return up, dn


def tri_panel(mk, r):
    ltf = r.ladder.split(">")[1]
    L = mk.bars(ltf)
    s = 1 if r.side == "long" else -1
    e, brk = int(r.i), int(r.brk_i)
    q = [int(r["q_" + k]) for k in ("h1", "h2", "l1", "l2")]
    if s < 0:                                           # 買いの向きの山は、元の向きでは谷
        q = [q[2], q[3], q[0], q[1]]
    up, dn = shape_lines(L, *q)
    s0 = min(q)
    a = max(0, s0 - max(8, int((e - s0) * 0.4)))
    fig, ax, lows, highs = plain(L, a, e + 1)
    for f, start, broken_side in ((up, min(q[0], q[1]), s > 0), (dn, min(q[2], q[3]), s < 0)):
        end = e if broken_side else brk                 # 抜けた線は入る足まで。もう片方は抜けの足まで(交差させない)
        ax.plot([start, end], [f(start), f(end)], color=LINE, lw=3.0, zorder=4)
    events = [(brk, L.c[brk], "1 抜ける" if s > 0 else "1 割れる")]
    if r.etype == "return":                             # 戻って触れた足 = 反発の足そのもの(入る足)
        broken = up if s > 0 else dn
        events += [(e, broken(e), "2 戻って触れる"), (e, r.entry, "3 入る")]
    else:
        events += [(e, r.entry, "2 入る")]
    return finish(fig, ax, lows, highs, a, e, r, s, events, [up(e), dn(e)])


def both_panel(mk, r):
    ltf = r.ladder.split(">")[1]
    L = mk.bars(ltf)
    b, s0 = int(r.b), int(r.s0)
    q = [int(r[k]) for k in ("q_h1", "q_h2", "q_l1", "q_l2")]
    up, dn = shape_lines(L, *q)
    a = max(0, s0 - max(10, int((b - s0) * 0.5)))
    x = np.arange(a, b + 1)
    fig, ax = M.panel(M.H_LOW + 1.2)
    candles(ax, x, L.h[a:b + 1], L.l[a:b + 1], len(x))
    for f, start in ((up, min(q[0], q[1])), (dn, min(q[2], q[3]))):
        ax.plot([start, b], [f(start), f(b)], color=M.PURPLE, lw=3.2)
    ax.plot(q[:2], [L.h[q[0]], L.h[q[1]]], "o", color=M.PURPLE, ms=6)
    ax.plot(q[2:], [L.l[q[2]], L.l[q[3]]], "o", color=M.PURPLE, ms=6)
    ax.plot([b], [L.c[b]], "o", color="black", ms=8, zorder=7)
    span = b - a
    ax.set_xlim(a - span * 0.02, a + span * 1.7)
    items = []
    x0, x1 = b + span * 0.02, b + span * 0.17
    for side, kind in (("buy", "買い"), ("sell", "売り")):
        trig, stop, target = r[f"atr03_{side}_trigger"], r[f"atr03_{side}_stop_opp"], r[f"atr03_{side}_target_opp_height"]
        ax.hlines(trig, x0, x1, color="black", lw=2.2)
        ax.hlines(target, x0, x1, color=M.GREEN, lw=2.2, ls=(0, (4, 2)))
        ax.hlines(stop, x0, x1, color=M.RED, lw=2.2, ls=(0, (4, 2)))
        for other in ("spread", "widest"):
            ax.hlines(r[f"{other}_{side}_trigger"], x0, x0 + span * 0.07, color="#777777", lw=1.0, ls=":")
        items += [(trig, f"{kind}の予約", "black"), (target, f"{kind}の利確", M.GREEN), (stop, f"{kind}の損切り", M.RED)]
    seen = [*L.l[a:b + 1], *L.h[a:b + 1], *[v[0] for v in items]]
    lo, hi = min(seen), max(seen)
    lo, hi = lo - 0.08 * (hi - lo), hi + 0.08 * (hi - lo)
    ax.set_ylim(lo, hi)
    labels(ax, items, b + span * 0.17, b + span * 0.22, lo, hi)
    title(fig, f"{TF[ltf]} {B.KINDS[r.kind]}(黒丸=いま)")
    fig.text(0.02, 0.925, "灰色の点線=予約の置き方の残り2つの読み", fontsize=9, va="top", color="#555555")
    return M.png(fig)


def draw(n_by_filter, pool, seed, used_key):
    """くじ: pool を1回だけ並べ替え、条件ごとに上から取る。同じ場面は1枚だけ。"""
    pool = pool.sort_values(["time", "ladder", "side"] if "side" in pool else ["time", "ladder"], kind="stable") \
               .reset_index(drop=True)
    order = np.random.default_rng(seed).permutation(len(pool))
    used, out = set(), []
    for cond, n in n_by_filter:
        got = 0
        for k in order:
            r = pool.iloc[int(k)]
            if not cond(r) or used_key(r) in used:
                continue
            used.add(used_key(r))
            out.append(r)
            got += 1
            if got == n:
                break
    return out


def main(slant_dir, tri_dir, both_dir):
    mk = D.Market()
    OUT.mkdir(parents=True, exist_ok=True)
    key = []
    d = SL.passed(SL.load(slant_dir))
    d = d[(d.period == G.USE) & (d.reading == "first")]
    print("slant first pool", d.groupby(["group", "ladder"]).size().to_dict())
    big_a = lambda r: r.group == "A" and SL.SIZE[r.ladder] == "big"
    small_a = lambda r: r.group == "A" and SL.SIZE[r.ladder] == "small"
    cb = lambda r: r.group in ("B", "C")
    for n, r in enumerate(draw([(big_a, 3), (small_a, 2), (cb, 1)], d, 74, lambda r: (r.side, r.opp)), 1):
        name = f"slant{n:02d}_{r.group}.png"
        stack(OUT / name, slant_panel(mk, r))
        key.append((name, r.ladder, r.group, r.side, r.time, r.break_time, int(r.closed_through)))
    d = TS.passed(TS.load(tri_dir))
    d = d[(d.group == "A") & (d.first_plain == 1)]
    conds = [((lambda r: r.kind == "SYM"), 2), ((lambda r: r.kind == "WEDGE"), 1), ((lambda r: r.kind == "FLAT"), 1)]
    for n, r in enumerate(draw(conds, d, 75, lambda r: (r.side, r.opp)), 1):
        name = f"tri{n:02d}_{r.kind}.png"
        stack(OUT / name, tri_panel(mk, r))
        key.append((name, r.ladder, r.group, r.side, r.time, r.break_time, r.etype))
    # 大きい波(15分で入る)の三角4枚。くじ 77
    t = TS.passed(TS.load(tri_dir))
    t = t[(t.group == "A") & (t.first_plain == 1) & (t.ladder.map(SL.SIZE) == "big")]
    print("tri big pool", t.drop_duplicates(["side", "time"]).kind.value_counts().to_dict())
    for n, r in enumerate(draw(conds, t, 77, lambda r: (r.side, r.opp)), 5):
        name = f"tri{n:02d}_big_{r.kind}.png"
        stack(OUT / name, tri_panel(mk, r))
        key.append((name, r.ladder, r.group, r.side, r.time, r.break_time, r.etype))
    d = B.load(both_dir)
    d = d[d.kind.isin(B.TRIANGLES)]
    conds = [((lambda r: SL.SIZE[r.ladder] == "big"), 2), ((lambda r: SL.SIZE[r.ladder] == "small"), 2)]
    for n, r in enumerate(draw(conds, d, 76, lambda r: (r.ladder, r.time)), 1):
        if n == 4 and not r.first_plain:        # 4枚目は前に終値が線を越えていた場面だった。first の小さい波から引き直す
            used = {(x[1], x[4]) for x in key if x[0].startswith("both")}
            pool = d[(d.first_plain == 1) & (d.ladder.map(SL.SIZE) == "small")]
            r = draw([(lambda r: (r.ladder, r.time) not in used, 1)], pool, 76, lambda r: (r.ladder, r.time))[0]
        name = f"both{n:02d}_{r.kind}.png"
        stack(OUT / name, both_panel(mk, r))
        key.append((name, r.ladder, "", "", r.time, r.htf_dir, r.kind))
    for k in key:
        print(*k)


if __name__ == "__main__":
    main(*sys.argv[1:4])
