"""8 random repaired triple-ground entries (seed 95), every ground drawn and numbered. usage: python cards.py <lists.pkl> <scratch>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import run as R
import lines_test as LT
import ground as G

LS, FR, T1, mk = R.LS, R.FR, R.T1, R.mk
DOC = R.ROOT / "docs/research/round95"
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 17, "axes.unicode_minus": False})

ALL = pd.read_pickle(sys.argv[1])
ALL["opp"] = ALL.opp.astype(str)
R.ALL = ALL
d = pd.concat([R.pooled(("ABC",), z).assign(size=z) for z in R.SIZES], ignore_index=True)
d = d.sort_values(["time", "ladder", "s"]).reset_index(drop=True)
pick = d.iloc[np.sort(np.random.default_rng(95).choice(len(d), min(8, len(d)), replace=False))]
t = R.trades(pick)
GR = G.Ground(mk)
NAMES = dict(DB=("二番底", "二番天井"), IHS=("逆三尊", "三尊"), FLAG=("旗", "旗"), TRI=("三角", "三角"), WEDGE=("ウェッジ", "ウェッジ"),
             SYM=("対称三角", "対称三角"), FLAT=("平らな三角", "平らな三角"), FLATBREAK=("平らな三角", "平らな三角"))
TF = dict(H4="4時間足", H1="1時間足", M15="15分足", M5="5分足", M1="1分足")
circ = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"


def candles(ax, b, i0, i1):
    for k, i in enumerate(range(i0, i1)):
        up = b.c[i] >= b.o[i]
        col = "#2a9d5c" if up else "#d14b4b"
        ax.plot([k, k], [b.l[i], b.h[i]], color=col, lw=0.9)
        ax.add_patch(plt.Rectangle((k - 0.35, min(b.o[i], b.c[i])), 0.7, max(abs(b.c[i] - b.o[i]), 0.002), color=col))
    ax.set_xlim(-1, i1 - i0 + 1)
    step = max((i1 - i0) // 5, 1)
    ax.set_xticks(range(0, i1 - i0, step))
    ax.set_xticklabels([pd.Timestamp(b.t[i0 + k]).strftime("%m/%d %H:%M") for k in range(0, i1 - i0, step)], fontsize=13)
    ax.tick_params(axis="y", labelsize=13)


def side_labels(ax, x, items):
    """right-margin labels, pushed apart so they never overlap"""
    lo, hi = ax.get_ylim()
    unit = (hi - lo) * 0.048
    items = sorted(items, key=lambda v: v[0])
    ys, prev = [], -1e18
    for y, text, col in items:
        h = unit * (text.count("\n") + 1)
        c = max(y, prev + h / 2 + unit * 0.15)
        ys.append(c)
        prev = c + h / 2
    over = prev - hi
    if over > 0:
        ys = [c - over for c in ys]
    for (y, text, col), c in zip(items, ys):
        ax.annotate(text, xy=(x, y), xytext=(x + 2.0 * (ax.get_xlim()[1] / 80), c), textcoords="data", va="center", color=col,
                    fontsize=16, annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=0.8))


summary = []
for n, (x, res) in enumerate(zip(pick.itertuples(), t.itertuples()), 1):
    htf, ltf = x.ladder.split(">")
    s, e = int(x.s), int(x.e)
    side = LT.Side(htf, ltf, s)
    Hb, Lb, sh = mk.bars(htf), mk.bars(ltf), side.sh
    H, L = side.H, side.L                                    # buy form, for computing
    j = int(sh.j[e])
    a_, z_ = float(x.a), float(x.z)
    lv = (float(x.flip_lo) + float(x.flip_hi)) / 2          # buy form
    # the swings the flip line is made of (lines.py: BL.K left / right), counted with the same bounce rule
    n_h = j + 1
    a0 = max(0, n_h - G.BL.PERIOD - G.BL.K)
    frame = pd.DataFrame(dict(h=H.h[a0:n_h], l=H.l[a0:n_h]))
    hs, ls = G.BL.swings(frame)
    sw = sorted([(a0 + int(i), float(H.h[a0 + i])) for i in hs] + [(a0 + int(i), float(H.l[a0 + i])) for i in ls])
    hits = side.bounces(j, lambda i: lv + 0.0 * i, np.array([i for i, _ in sw]), np.array([v for _, v in sw]))
    fig, (A, B) = plt.subplots(2, 1, figsize=(17, 17))
    fig.subplots_adjust(top=0.875, bottom=0.04, left=0.06, right=0.80, hspace=0.22)

    # ---- upper frame: line with its past bounces, half zone, direction
    wj = int(x.wave_j)
    i0 = max(min([wj, *hits]) - 8, 0)
    i1 = j + 1
    candles(A, Hb, i0, i1)
    w = i1 - i0
    lo_r, hi_r = z_ - 0.5 * (z_ - a_), z_ - 0.618 * (z_ - a_)
    mar = LS.MARGIN * H.a[j]
    A.axhspan(s * (hi_r - mar), s * (lo_r + mar), color="#ffd54a", alpha=0.18)
    A.axhspan(s * hi_r, s * lo_r, color="#ffb300", alpha=0.30)
    right_a = [(s * (lo_r + hi_r) / 2, "④ 半分の所\n(50〜61.8%)\n薄い所=少し外", "#8a5a00")]
    A.axhline(s * lv, color="#1f4fd1", lw=3)
    right_a.append((s * lv, f"① 水平線\n{s * lv:.3f}\n過去の反発 {len(hits)}回", "#1f4fd1"))
    for k, i in enumerate(hits):
        high = abs(H.h[i] - lv) <= abs(H.l[i] - lv)
        price = s * (H.h[i] if high else H.l[i])
        A.plot(i - i0, price, "o", ms=13, color="#1f4fd1", zorder=5)
        top = price >= s * lv
        A.annotate(circ[k] if k < len(circ) else str(k + 1), (i - i0, price), textcoords="offset points",
                   xytext=(0, 14 if top else -28), ha="center", fontsize=19, color="#0a2a80", weight="bold")
    A.plot([wj - i0, w - 1], [s * a_, s * z_], ls=":", color="#555", lw=1.5)
    A.text(wj - i0, s * a_, " 波の始まり", fontsize=14)
    A.annotate("", xy=(0.14, 0.86 if s > 0 else 0.62), xytext=(0.04, 0.62 if s > 0 else 0.86), xycoords="axes fraction",
               arrowprops=dict(arrowstyle="-|>", lw=5, color="#222"))
    A.text(0.02, 0.92, f"⑤ 向き: {'上(買い)' if s > 0 else '下(売り)'}  日足・4時間足・{TF[htf]}が同じ",
           transform=A.transAxes, fontsize=18, weight="bold")
    # slanted support line that existed then (owner line rule, ground.py); only if it is below the entry
    now_n = GR.closed(htf, Lb.end[e])
    ol = GR.owner_lines(htf, now_n, 60)["LOW" if s > 0 else "HIGH"]["top"]
    ol = [v for v in ol if s * (s * L.c[e] - v["now"]) >= 0 and not v["broken"]]
    if ol:
        v = max(ol, key=lambda v: s * v["now"])
        xs = np.array([v["a"], now_n - 1])
        A.plot(xs - i0, v["now"] - v["slope"] * (now_n - 1 - xs), color="#8e24aa", lw=2.5)
        for i in v["touches"]:
            if i0 <= i < i1:
                A.plot(i - i0, s * H.l[i], "s", ms=8, color="#8e24aa")
        right_a.append((v["now"], "② 斜めの線", "#8e24aa"))
        slant = "あり"
    else:
        A.text(0.02, 0.03, "② 斜めの線: この場面には無い(根拠に数えていない)", transform=A.transAxes, color="#8e24aa", fontsize=16)
        slant = "なし"
    A.set_xlim(-1, w + 1)
    side_labels(A, w, right_a)
    A.set_title(f"上の足({TF[htf]}): 青い丸 = この線で過去に反発した山・谷(左右{G.BL.K}本、線の近さ ATR×0.5 は AI の仮定)", fontsize=19)

    # ---- entry frame
    pts = {k: int(v) for k, v in (p.split(":") for p in x.pts.split(";"))}
    res_xi = None
    k1 = min(e + max((e - min(pts.values())), 40), len(Lb.c))
    if pd.notna(res.exit_time):
        res_xi = int(np.searchsorted(Lb.t, np.datetime64(res.exit_time, "ns"), side="right")) - 1
        k1 = min(max(k1, res_xi + 8), e + 400, len(Lb.c))
    k0 = max(min(pts.values()) - 25, 0)
    candles(B, Lb, k0, k1)
    w = k1 - k0
    if x.pattern == "IHS":
        p1, p2 = pts["N"], pts["N2"]
    elif x.pattern == "DB":
        p1 = p2 = pts["N"]
    elif "h1" in pts:
        p1, p2 = pts["h1"], pts["h2"]
    else:
        p1, p2 = pts["A"], pts["N"]
    g = 0.0 if p1 == p2 else (L.h[p2] - L.h[p1]) / (p2 - p1)
    xs = np.array([min(pts.values()), e])
    B.plot(xs - k0, s * (L.h[p1] + g * (xs - p1)), color="#e65100", lw=3)
    shape = sorted(pts.values())
    B.plot([i - k0 for i in shape],
           [s * (L.h[i] if i in (p1, p2, pts.get("N")) and "Hd" not in [q for q, v in pts.items() if v == i] else L.l[i]) for i in shape],
           "o--", color="#e65100", ms=9, lw=1.3)
    name = NAMES[x.pattern][0 if s > 0 else 1]
    right_b = [(s * (L.h[p1] + g * (e - p1)), f"③ 形とネックライン\n({name})", "#e65100")]
    B.axhline(s * lv, color="#1f4fd1", lw=1.5, ls="--")
    right_b.append((s * lv, "① 水平線", "#1f4fd1"))
    entry, stop, tp = res.pin, x.level, x.tp
    for y, c, lab in ((entry, "#000000", "入る"), (stop, "#d50000", "損切り"), (tp, "#00796b", "利確")):
        B.hlines(y, e - k0, w, color=c, lw=2.5)
        right_b.append((y, f"{lab} {y:.3f}", c))
    B.plot(e - k0 + 0.5, entry, ">" , ms=16, color="#000")
    if res_xi is not None and res_xi < k1:
        B.plot(res_xi - k0, res.pout, "X", ms=18, color="#000")
    result = "未決" if not np.isfinite(res.pips) else f"{'勝ち' if res.pips > 0 else '負け'} {res.pips:+.1f} pips({res.pips * 100:+,.0f}円)"
    B.set_title(f"入る足({TF[ltf]}): 結果 {result}", fontsize=19)
    B.set_xlim(-1, w + 1)
    side_labels(B, w, right_b)
    fig.text(0.5, 0.975, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=28, color="white",
             bbox=dict(facecolor="#b00020", pad=10))
    fig.text(0.5, 0.935, f"{n}/{len(pick)}  ドル円 {'買い' if s > 0 else '売り'}  {x.time:%Y-%m-%d %H:%M}(UTC)  {TF[htf]}→{TF[ltf]}  {result}",
             ha="center", fontsize=22, weight="bold")
    fig.text(0.5, 0.910, "実験(王道の直した版)。所有者の承認はまだ。勝ち負けは 2022-02〜2024-01 の値段", ha="center", fontsize=16)
    fig.savefig(DOC / f"card_{n}.png", dpi=75)
    plt.close(fig)
    summary.append(dict(card=n, time=x.time, ladder=x.ladder, side="long" if s > 0 else "short", pattern=x.pattern,
                        bounces=len(hits), slant=slant, pips=res.pips, entry=entry, stop=stop, target=tp,
                        depth=round((z_ - x.bottom) / (z_ - a_), 3)))
u = pd.DataFrame(summary)
u.to_csv(R.OUT / "cards.csv", index=False)
print(len(d), "triple entries;", u.to_string(index=False))
