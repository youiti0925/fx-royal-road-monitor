"""見本の絵6枚。種 20261227 で、主の足の組の「1:2 がどちらかの利確で取れる入り」から引く(良い例を選ばない)。
どの絵も判断の足の終わりまで。勝ち負けは計算しない。tables/entries_main.csv を使う(run.py が先)。"""
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

import zoom as Z

SEED, N = 20261227, 6
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()
plt.rcParams["axes.unicode_minus"] = False
TF = dict(M15="15分足", H1="1時間足", H4="4時間足", M5="5分足", M1="1分足")
BLUE, RED, GREEN, BLACK, ORANGE = "#1457c8", "#d40000", "#0a8a2a", "#111111", "#d9730d"


def candles(ax, o, h, l, c):
    x = np.arange(len(c))
    col = np.where(c >= o, "#2e9e6b", "#e0645a")
    ax.vlines(x, l, h, colors=col, lw=0.8)
    ax.bar(x, np.maximum(abs(c - o), 0.001), bottom=np.minimum(o, c), color=col, width=0.7)
    ax.tick_params(labelsize=9)


def label(ax, x, y, text, color, dy):
    ax.plot([x], [y], "o", color=color, ms=6, zorder=5)
    ax.annotate(text, (x, y), xytext=(0, dy), textcoords="offset points", ha="center", va="center", fontsize=10, color=color,
                bbox=dict(fc="white", ec=color, lw=0.8, pad=1.5), arrowprops=dict(arrowstyle="-", color=color), zorder=6)


def draw(mk, r, path):
    htf, ltf = r.ladder.split(">")
    s = 1 if r.side == "long" else -1
    Hb, Lb = mk.bars(htf), mk.bars(ltf)
    T = np.datetime64(pd.Timestamp(r.time))
    e, top, low = int(r.i), int(r.top_i), int(r.low_i)
    assert Lb.end[e] == T
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(15, 10.5), height_ratios=[1, 1.8])
    # ---- 上の足: 判断の時までに閉じた足と、できかけの足
    n = int(np.searchsorted(Hb.end, T, side="right"))
    hj = int(np.searchsorted(Hb.t, Lb.t[top], side="right")) - 1
    first = max(0, min(n - 90, hj - 45))
    o, h, l, c = (getattr(Hb, k)[first:n].copy() for k in "ohlc")
    part = np.nonzero((Lb.t >= Hb.end[n - 1]) & (Lb.end <= T))[0]
    if len(part):
        o, h = np.r_[o, Lb.o[part[0]]], np.r_[h, Lb.h[part].max()]
        l, c = np.r_[l, Lb.l[part].min()], np.r_[c, Lb.c[part[-1]]]
    candles(a1, o, h, l, c)
    hph, hpl = Z.pivots(Hb.h[:n], Hb.l[:n], Z.P["kd"])
    for idx, arr in ((hph, Hb.h), (hpl, Hb.l)):
        for i in idx[idx >= first]:
            a1.plot(i - first, arr[i], "o", color="#777777", ms=3)
    # 押し安値(戻り高値): 押しが始まる高値より前に決まった最後の谷(山)
    # 向きを決めている線(M166): 上向きになってからの一番高い足より前に決まった最後の谷(売りは山)。zoom.states と同じ
    st, flip = mk.state(htf, Z.P["kd"])
    jn = n - 1
    f0 = int(flip[jn])
    arr0 = Hb.h if s > 0 else -Hb.l
    ext = f0 + int(np.argmax(arr0[f0:jn + 1]))
    side_p = hpl if s > 0 else hph
    before = side_p[(side_p < ext) & (side_p + Z.P["kd"] <= jn)]
    if len(before):
        p = int(before[-1])
        v = (Hb.l if s > 0 else Hb.h)[p]
        a1.hlines(v, p - first, len(c) + 2, color=ORANGE, lw=1.6)
        a1.text(len(c) + 2.5, v, "押し安値(終値で割るまで上向き)" if s > 0 else "戻り高値(終値で超えるまで下向き)", color=ORANGE, fontsize=10, va="center")
    label(a1, hj - first, r.top_price, "直近の高値" if s > 0 else "直近の安値", BLACK, 16 * s)
    lj = int(np.searchsorted(Hb.t, Lb.t[low], side="right")) - 1 - first
    lv = (Lb.l if s > 0 else Lb.h)[low]
    a1.scatter([lj], [lv], s=900, facecolors="none", edgecolors=BLUE, lw=2, zorder=5)
    a1.annotate("押し(丸の中を下で拡大)" if s > 0 else "戻り(丸の中を下で拡大)", (lj, lv), xytext=(0, -26 * s), textcoords="offset points",
                ha="center", va="center", color=BLUE, fontsize=10)
    a1.margins(y=0.18)
    a1.set_xlim(-1, len(c) + 9)
    step = max(1, len(c) // 8)
    a1.set_xticks(range(0, n - first, step), [str(pd.Timestamp(Hb.t[first + i]))[2:13] + "時" for i in range(0, n - first, step)])
    a1.set_title(f"上の足({TF[htf]}): ダウの向き = {'上昇。買いだけ' if s > 0 else '下降。売りだけ'}(スライド17・6)", fontsize=12)
    # ---- 下の足: 判断の足まで
    pts = {k[2:]: int(getattr(r, k)) for k in ("p_A", "p_N", "p_R", "p_Hd", "p_N2", "p_B1") if k in r.index and pd.notna(getattr(r, k))}
    f2 = max(0, min(top - 5, pts["A"] - 20, e - 90))
    o, h, l, c = (getattr(Lb, k)[f2:e + 1] for k in "ohlc")
    candles(a2, o, h, l, c)
    x = lambda i: i - f2
    bot, up = (Lb.l, Lb.h) if s > 0 else (Lb.h, Lb.l)
    if r.pattern == "DB":
        names = [("A", bot, "底1" if s > 0 else "天井1", -1), ("N", up, "首", 1), ("R", bot, "底2" if s > 0 else "天井2", -1)]
        a2.plot([x(pts["A"]), x(pts["N"]), x(pts["R"])], [bot[pts["A"]], up[pts["N"]], bot[pts["R"]]], color="#c9a227", lw=1.5)
        line = lambda i: up[pts["N"]] + 0 * i
        start = pts["A"]
    else:
        names = [("A", bot, "左肩", -1), ("N", up, "首1", 1), ("Hd", bot, "頭", -1), ("N2", up, "首2", 1), ("R", bot, "右肩", -1)]
        a2.plot([x(pts[k]) for k, *_ in names], [arr[pts[k]] for k, arr, *_ in names], color="#c9a227", lw=1.5)
        g = (up[pts["N2"]] - up[pts["N"]]) / (pts["N2"] - pts["N"])
        line = lambda i: up[pts["N"]] + g * (i - pts["N"])
        start = pts["N"]
    for k, arr, text, d in names:
        label(a2, x(pts[k]), arr[pts[k]], text, BLACK, 17 * d * s)
    xs = np.array([start, e])
    a2.plot(x(xs), line(xs), color=BLUE, lw=1.8, ls="--")
    a2.text(x(start), line(start), "首の線 ", color=BLUE, ha="right", va="center", fontsize=10)
    a2.plot(x(top), r.top_price, "v" if s > 0 else "^", color=BLACK, ms=9)
    bi = int(r.break_i)
    a2.axvspan(x(bi) - 0.5, x(bi) + 0.5, color=BLUE, alpha=0.12)
    label(a2, x(bi), Lb.c[bi], "抜けた足", BLUE, 34 * s)
    a2.plot([x(e)], [r.entry], "o", color=GREEN, ms=7, zorder=7)
    a2.annotate(f"入る{'①' if r.etype == 1 else '②'} {r.entry:.3f}", (x(e), r.entry), xytext=(62, -4 * s), textcoords="offset points",
                ha="center", va="center", fontsize=10, color=GREEN, bbox=dict(fc="white", ec=GREEN, lw=0.8, pad=1.5),
                arrowprops=dict(arrowstyle="-", color=GREEN), zorder=6)
    right = x(e) + 2
    span = max(int(len(c) * 0.16), 12)
    levels = [(r.stop, RED, f"損切り {r.stop:.3f}", "-"),
              (r.target_height, GREEN, f"利確A 型の高さ {r.target_height:.3f}(1:{r.rr_height:.1f})", "-"),
              (r.target_near, "#7b1fa2", f"利確B 近い山谷 {r.target_near:.3f}(1:{r.rr_near:.1f})", "--")]
    for v, col, text, ls in levels:
        if pd.notna(v):
            a2.hlines(v, x(e) - 3, right + span, color=col, lw=1.6, ls=ls)
            a2.text(right + span, v, text, color=col, fontsize=10, ha="right", va="bottom")
    a2.set_xlim(-1, right + span + 1)
    a2.margins(y=0.12)
    step = max(1, len(c) // 8)
    a2.set_xticks(range(0, len(c), step), [str(pd.Timestamp(Lb.t[f2 + i]))[5:16] for i in range(0, len(c), step)])
    shape = dict(DB="二番底" if s > 0 else "二番天井", IHS="逆三尊" if s > 0 else "三尊")[r.pattern]
    a2.set_title(f"下の足({TF[ltf]}): {shape} → 首の線を{'上' if s > 0 else '下'}に抜け。"
                 f"{'抜けの次の足の終値で入る(入り方①)' if r.etype == 1 else '首まで戻って反発した足で入る(入り方②)'}。右端が判断の足", fontsize=12)
    fig.suptitle(f"{mk.pair}  {r.ladder.replace('>', ' → ')}  {'買い' if s > 0 else '売り'}  判断 {r.time}(世界標準時)", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=90)
    plt.close(fig)


def main():
    d = pd.read_csv(Z.ZOOM / "tables/entries_main.csv")
    pool = d[(d.rr_height >= 2) | (d.rr_near >= 2)].reset_index(drop=True)
    picks = sorted(random.Random(SEED).sample(range(len(pool)), N))
    mk = Z.Market()
    out = Z.ZOOM / "charts"
    out.mkdir(exist_ok=True)
    rows = []
    for k, i in enumerate(picks, 1):
        r = pool.iloc[i]
        draw(mk, r, out / f"z{k:02d}.png")
        rows.append(dict(chart=f"z{k:02d}.png", pool_row=i, pool_size=len(pool), **r[["ladder", "side", "etype", "pattern", "time", "entry", "stop", "target_height", "target_near", "rr_height", "rr_near"]]))
    pd.DataFrame(rows).to_csv(out / "picked.csv", index=False)
    print(pd.DataFrame(rows).to_string())


if __name__ == "__main__":
    main()
