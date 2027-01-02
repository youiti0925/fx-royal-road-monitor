"""15分→1分で、損の幅が差の10倍以上の入り(反転+線、今の首の決まり、同じ機会は最初の1回)から、くじ(乱数67)で10件描く。
判断の足より後は描かない(上の15分足も、その時に閉じた足まで)。勝ち負けは見ない。使い方: python m1scenes.py"""
from base import *
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import m1scan as M

font_manager.fontManager.addfont("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")
plt.rcParams.update({"font.family": "WenQuanYi Zen Hei", "font.size": 14, "axes.formatter.useoffset": False,
                     "axes.unicode_minus": False})
OUT = REPO / "docs/research/round67"
mk = M.market_m1()
L, H = mk.bars("M1"), mk.bars("M15")
d = total([pd.read_pickle(CACHE / "m1d_M15_now.pkl")], NOFLAG)
pool = d[d.stop_over_spread >= 10].sort_values("time", kind="stable").drop_duplicates(["side", "opp"]).reset_index(drop=True)
pick = pool.iloc[np.random.default_rng(67).choice(len(pool), 10, replace=False)].reset_index(drop=True)
print("母数", len(pool), "方法", pool.method.value_counts().to_dict(), "型", pool.pattern.value_counts().to_dict())
pick[["side", "method", "pattern", "etype", "time", "entry", "stop", "target", "rr_top", "stop_pips", "stop_over_spread"]] \
    .to_csv(HERE / "tables/scenes_m1.csv", index=False, encoding="utf-8-sig")
st = mk.state("M15", S.P["kd"])[0]
hph, hpl = D.pivots(H.h, H.l, S.P["kd"])


def oshi(j):
    """data.states() と同じ追い方で、足 j の時点の向きと押し安値(戻り高値)の足を返す。"""
    cur, ext, nh, nl, q = 0, 0, 0, 0, -1
    for i in range(j + 1):
        while nh < len(hph) and hph[nh] + S.P["kd"] <= i:
            nh += 1
        while nl < len(hpl) and hpl[nl] + S.P["kd"] <= i:
            nl += 1
        if cur == 0:
            if nh and H.c[i] > H.h[hph[nh - 1]]:
                cur, ext = 1, i
            elif nl and H.c[i] < H.l[hpl[nl - 1]]:
                cur, ext = -1, i
        elif cur == 1:
            if H.h[i] > H.h[ext]:
                ext = i
            x = np.searchsorted(hpl[:nl], ext) - 1
            if x >= 0 and H.c[i] < H.l[hpl[x]]:
                cur, ext = -1, ext + int(np.argmin(H.l[ext:i + 1]))
        else:
            if H.l[i] < H.l[ext]:
                ext = i
            x = np.searchsorted(hph[:nh], ext) - 1
            if x >= 0 and H.c[i] > H.h[hph[x]]:
                cur, ext = 1, ext + int(np.argmax(H.h[ext:i + 1]))
    piv, n = (hpl, nl) if cur == 1 else (hph, nh)
    x = np.searchsorted(piv[:n], ext) - 1
    assert cur == st[j]
    return int(piv[x]) if x >= 0 else -1


def bars(ax, B, x):
    ax.vlines(x - x[0], B.l[x], B.h[x], color="#333", lw=1.3)
    ax.hlines(B.c[x], x - x[0], x - x[0] + 0.45, color="#333", lw=1.1)


for n, r in enumerate(pick.itertuples(), 1):
    s = 1 if r.side == "long" else -1
    e, top = int(r.i), int(r.top_i)
    j = int(np.searchsorted(H.end, L.end[e], side="right") - 1)
    fig, (a0x, ax) = plt.subplots(2, 1, figsize=(7.2, 10), dpi=150, gridspec_kw=dict(height_ratios=[1, 2.1]))
    # 上: 15分足
    hx = np.arange(max(0, j - 79), j + 1)
    bars(a0x, H, hx)
    jt = int(np.searchsorted(H.t, L.t[top], side="right") - 1)
    q = oshi(j)
    if q >= 0:
        v = H.l[q] if s > 0 else H.h[q]
        a0x.hlines(v, max(q - hx[0], 0), len(hx) - 1, color="#c00000", ls="--", lw=1.2)
        a0x.text(max(q - hx[0], 0), v, "押し安値" if s > 0 else "戻り高値", color="#c00000", va="top" if s > 0 else "bottom", fontsize=13)
    if jt >= hx[0]:
        a0x.plot(min(jt, j) - hx[0], (L.h if s > 0 else L.l)[top], "s", color="#777", ms=7)
        a0x.axvspan(min(jt, j) - hx[0], len(hx) - 0.5, color="#f2d27a", alpha=0.3)
    a0x.set_title(f"15分足の向き: {'上(買いだけ)' if st[j] > 0 else '下(売りだけ)'}  黄色=下の絵のあたり", fontsize=14)
    a0x.set_xticks([])
    # 下: 1分足
    line_method = r.method == "line_htf"
    start_shape = int(r.break_i) if line_method else int(r.p_A)
    lo = max(0, top - 10) if e - top <= 180 else max(0, min(start_shape - 40, e - 90))
    x = np.arange(lo, e + 1)
    bars(ax, L, x)
    hi = (lambda i: L.h[i]) if s > 0 else (lambda i: L.l[i])
    low = (lambda i: L.l[i]) if s > 0 else (lambda i: L.h[i])
    end = e - lo
    if line_method:
        ax.hlines(r.line, 0, end, color="#1f6fd0", lw=2)
        ax.text(0, r.line, "抜けた線", color="#1f6fd0", va="bottom", fontsize=14)
        kind = "抜けた線に戻る"
    else:
        pts = {k: int(getattr(r, "p_" + k)) for k in ("A", "N", "B1", "Hd", "N2", "R")
               if getattr(r, "p_" + k, np.nan) == getattr(r, "p_" + k, np.nan)}
        tb = int(r.break_i)
        n1 = pts["N"]
        g = (hi(pts["N2"]) - hi(n1)) / (pts["N2"] - n1) if r.pattern == "IHS" else 0.0
        xs = np.array([pts["A"], tb])
        ax.plot(xs - lo, hi(n1) + g * (xs - n1), color="#1f6fd0", lw=2)
        ax.text(pts["A"] - lo, hi(n1) + g * (pts["A"] - n1), "首 ", color="#1f6fd0", ha="right", va="center")
        path = [(pts[k], hi(pts[k]) if k in ("N", "N2") else low(pts[k])) for k in ("A", "N", "Hd", "N2", "R") if k in pts]
        path.append((tb, L.c[tb]))
        ax.plot([i - lo for i, _ in path], [v for _, v in path], color="#e08000", lw=1.8, marker="o", ms=5)
        kind = ("逆三尊" if s > 0 else "三尊") if r.pattern == "IHS" else ("二番底" if s > 0 else "二番天井")
    if top >= lo:
        ax.plot(top - lo, hi(top), "s", color="#777", ms=8)
        ax.text(top - lo, hi(top), " 押しの始まり" if s > 0 else " 戻りの始まり", fontsize=12, color="#555")
    ax.plot(end, r.entry, marker="^" if s > 0 else "v", color="#008a3a", ms=13, ls="none")
    w = max(end, 30)
    for val, col, name in ((r.entry, "#008a3a", "入る"), (r.stop, "#c00000", "損切り"), (r.target, "#6a3fb5", "利確")):
        ax.hlines(val, end - 0.05 * w, end + 0.05 * w, color=col, lw=2.5)
        ax.text(end + 0.07 * w, val, f"{name}\n{val:.3f}", color=col, va="center", fontsize=13, linespacing=1.0)
    ax.set_xlim(-0.04 * w, end + 0.28 * w)
    ax.margins(y=0.08)
    ax.set_xticks([])
    jst = pd.Timestamp(r.time) + pd.Timedelta(hours=9)
    ax.set_title(f"1分足  {jst:%Y-%m-%d %H:%M}(日本時間)\n損の幅 {r.stop_pips:.1f}pips = 差の{r.stop_over_spread:.0f}倍 / 利益は損の{r.rr_top:.1f}倍", fontsize=14)
    fig.suptitle(f"{n:02d}  {'買い' if s > 0 else '売り'}・{kind}・{'抜けで入る' if r.etype == 'break' else '戻りで入る'}", fontsize=18)
    fig.tight_layout()
    fig.savefig(OUT / f"m1_{n:02d}.png")
    plt.close(fig)
