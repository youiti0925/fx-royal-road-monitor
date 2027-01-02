"""6 random N=60 shake-outs of big+small two-of-three (seed 97). usage: python cards.py <scratch dir>"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SCRATCH = sys.argv[1]
sys.argv = [sys.argv[0], "cards", SCRATCH]
import fk                                                     # also puts royal_repair/code on the path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import lines_test as LT

R, FR, mk, T1, G = fk.R, fk.FR, fk.mk, fk.T1, fk.G
DOC = fk.ROOT / "docs/research/round97"
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 18, "axes.unicode_minus": False})
TF = dict(H4="4時間足", H1="1時間足", M15="15分足", M5="5分足", M1="1分足")

d = pd.concat([pd.read_csv(fk.OUT / f"per_trade_{z}.csv", parse_dates=["time"]) for z in ("big", "small")])
d = d[(d.list == "two") & d.shake60].sort_values(["time", "ladder", "s"]).reset_index(drop=True)
pick = d.iloc[np.sort(np.random.default_rng(97).choice(len(d), 6, replace=False))]


def candles(ax, b, i0, i1):
    for k, i in enumerate(range(i0, i1)):
        col = "#2a9d5c" if b.c[i] >= b.o[i] else "#d14b4b"
        ax.plot([k, k], [b.l[i], b.h[i]], color=col, lw=0.9)
        ax.add_patch(plt.Rectangle((k - 0.35, min(b.o[i], b.c[i])), 0.7, max(abs(b.c[i] - b.o[i]), 0.001), color=col))
    ax.set_xlim(-1, i1 - i0 + 1)
    step = max((i1 - i0) // 5, 1)
    ax.set_xticks(range(0, i1 - i0, step))
    ax.set_xticklabels([pd.Timestamp(b.t[i0 + k]).strftime("%m/%d %H:%M") for k in range(0, i1 - i0, step)], fontsize=14)
    ax.tick_params(axis="y", labelsize=14)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")


def side_labels(ax, x, items):
    lo, hi = ax.get_ylim()
    unit = (hi - lo) * 0.036
    items = sorted(items, key=lambda v: v[0])
    ys, prev = [], -1e18
    for y, text, col in items:
        h = unit * (text.count("\n") + 1)
        c = max(min(max(y, lo), hi), prev + h / 2 + unit * 0.2)
        ys.append(c)
        prev = c + h / 2
    over = prev - hi
    if over > 0:
        ys = [c - over for c in ys]
    for (y, text, col), c in zip(items, ys):
        if not lo <= y <= hi:
            text += " (図の外)"
        ax.annotate(text, xy=(x, min(max(y, lo), hi)), xytext=(x * 1.035, c), textcoords="data", va="center", color=col,
                    fontsize=18, weight="bold", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=1))


summary = []
for n, x in enumerate(pick.itertuples(), 1):
    htf, ltf = x.ladder.split(">")
    s, e, F = int(x.s), int(x.e), FR[ltf]
    side = LT.Side(htf, ltf, s)
    Hb, Lb, H = mk.bars(htf), mk.bars(ltf), side.H
    j = int(side.sh.j[e])
    xi = int(x.xi)
    c = int(np.searchsorted(F.start, xi, side="right"))           # bar in which the stop was hit
    pin, tp, stop = x.pin, x.tp, x.level

    # ---- take profit early and reverse (T1 / R1)
    T1p, rev, tk = x.T1_place, None, None
    if np.isfinite(T1p):
        w = fk.walk(ltf, F.start[[e]], np.array([s]), np.array([int(x.ctype)]), np.array([stop]), np.array([T1p]))
        if w["res"][0] == 1 and s * (w["pout"][0] - T1p) >= -1e-9:
            tk = int(np.searchsorted(F.start, w["xi"][0], side="right"))
            m = F.start[tk]
            fill = (R.ao if -s > 0 else R.bo)[m]
            rstop = T1p + s * 0.5 * x.atr
            if -s * (fill - rstop) > 0 and -s * (pin - fill) > 0:
                rev = (tk + 1, fill)

    fig, (A, B) = plt.subplots(2, 1, figsize=(20, 22), gridspec_kw=dict(height_ratios=[1, 1.45]))
    fig.subplots_adjust(top=0.90, bottom=0.035, left=0.065, right=0.72, hspace=0.16)
    # ---- upper frame
    hits, has_line = [], bool(x.C)
    wj = int(x.wave_j) if np.isfinite(x.wave_j) and x.wave_j >= 0 else max(j - 80, 0)
    if has_line:
        lv = (float(x.flip_lo) + float(x.flip_hi)) / 2
        a0 = max(0, j + 1 - G.BL.PERIOD - G.BL.K)
        hs, ls = G.BL.swings(pd.DataFrame(dict(h=H.h[a0:j + 1], l=H.l[a0:j + 1])))
        sw = sorted([(a0 + int(i), float(H.h[a0 + i])) for i in hs] + [(a0 + int(i), float(H.l[a0 + i])) for i in ls])
        hits = side.bounces(j, lambda i: lv + 0.0 * i, np.array([i for i, _ in sw]), np.array([v for _, v in sw]))
    i0 = max(min([wj, *hits, j - 60]) - 8, 0)
    candles(A, Hb, i0, j + 1)
    if has_line:
        A.axhline(s * lv, color="#1f4fd1", lw=3)
        for k, i in enumerate(hits):
            high = abs(H.h[i] - lv) <= abs(H.l[i] - lv)
            price = s * (H.h[i] if high else H.l[i])
            A.plot(i - i0, price, "o", ms=14, color="#1f4fd1", zorder=5)
            A.annotate(str(k + 1), (i - i0, price), textcoords="offset points", xytext=(0, 14 if price >= s * lv else -30),
                       ha="center", fontsize=19, color="#0a2a80", weight="bold")
        A.set_xlim(-1, j + 2 - i0)
        side_labels(A, j + 1 - i0, [(s * lv, f"水平線 {s * lv:.3f}\n過去の反発 {len(hits)}回", "#1f4fd1")])
    A.set_title(f"上の足({TF[htf]}): " + ("青い丸 = この線で過去に反発した山・谷" if has_line else "この場面には水平線の根拠が無い(形+半分の所)"),
                fontsize=21)
    # ---- entry frame: from before the entry to 60 bars after the stop
    k0, k1 = max(e - 50, 0), min(c + 61, len(Lb.c))
    if isinstance(x.pts, str) and x.pts:
        pts = [int(q.split(":")[1]) for q in x.pts.split(";")]
        k0 = max(min(min(pts) - 8, k0), e - 160, 0)
    candles(B, Lb, k0, k1)
    w = k1 - k0
    lows = [Lb.l[k0:k1].min(), Lb.h[k0:k1].max(), stop, pin]
    lows += [v for v in (x.S1, x.S2) if np.isfinite(v)]
    lo, hi = min(lows), max(lows)
    span = hi - lo
    for v in (tp, x.S3):                                   # keep far places only if they do not squash the candles
        if np.isfinite(v) and lo - 0.6 * span <= v <= hi + 0.6 * span:
            lo, hi = min(lo, v), max(hi, v)
    pad = 0.08 * (hi - lo)
    B.set_ylim(lo - pad, hi + pad)
    items = []

    def level(y, text, col, ls="-", lw=2.5, start=e - k0):
        if lo - pad <= y <= hi + pad:
            B.hlines(y, start, w, color=col, lw=lw, linestyles=ls)
        items.append((y, f"{text} {y:.3f}", col))

    level(pin, "入る", "#000000")
    level(stop, "損切り(今)", "#d50000", lw=3.5)
    valid = lambda v: np.isfinite(v) and s * (pin - v) > 0
    for v, text, col, ls in ((x.S1, "損切り(線の外)", "#e65100", "--"), (x.S2, "損切り(形の外)", "#8e24aa", "-."),
                             (x.S3, "損切り(波の始まりの外)", "#6d4c41", ":")):
        if valid(v):
            level(v, text, col, ls)
    level(tp, "利確", "#00796b")
    if has_line:
        B.axhline(s * lv, color="#1f4fd1", lw=1.5, ls="--")
        items.append((s * lv, f"水平線 {s * lv:.3f}", "#1f4fd1"))
    if np.isfinite(T1p):
        level(T1p, "先に利確する所", "#00a0c6", "--")
    B.plot(e - k0 + 0.6, pin, ">", ms=18, color="#000", zorder=6)
    B.plot(c - k0, stop, "X", ms=20, color="#d50000", zorder=6)
    B.annotate("ダマシ\n(ここで損切り)", (c - k0, stop), textcoords="offset points", xytext=(30, -75 if s > 0 else 55), ha="center",
               color="#d50000", fontsize=21, weight="bold", arrowprops=dict(arrowstyle="->", color="#d50000", lw=2))
    if rev:
        items.append((rev[1], f"利確して、逆に入る所 {rev[1]:.3f}", "#c2185b"))
        B.plot(rev[0] - k0 - 0.5, rev[1], "v" if s > 0 else "^", ms=18, color="#c2185b", zorder=7)
    else:
        B.text(0.01, 0.02, "利確して逆に入る所: この場面には無い", transform=B.transAxes, color="#c2185b", fontsize=18)
    B.axvline(c - k0, color="#999", lw=1, ls=":")
    B.set_xlim(-1, w + 1)
    side_labels(B, w, items)
    B.set_title(f"入る足({TF[ltf]}): 縦の点線 = 損切りになった足。その後 60 本まで", fontsize=21)
    fig.text(0.5, 0.977, "観測専用 / READY通知不可 / 売買未使用", ha="center", fontsize=32, color="white",
             bbox=dict(facecolor="#b00020", pad=10))
    fig.text(0.5, 0.947, f"{n}/6  ドル円 {'買い' if s > 0 else '売り'}  {x.time:%Y-%m-%d %H:%M}(UTC)  {TF[htf]}→{TF[ltf]}  "
             f"今の結果 {x.pips_now:+.1f} pips({x.pips_now * 100:+,.0f}円)", ha="center", fontsize=25, weight="bold")
    fig.text(0.5, 0.925, "実験。所有者の承認はまだ。損切りで負けた後、60本以内に入った値段へ戻った物から、くじで6つ", ha="center", fontsize=19)
    fig.savefig(DOC / f"card_{n}.png", dpi=72)
    plt.close(fig)
    summary.append(dict(card=n, time=x.time, ladder=x.ladder, side="long" if s > 0 else "short", entry=pin, stop_S0=stop,
                        S1=x.S1, S2=x.S2, S3=x.S3, target=tp, T1=T1p, reverse=rev[1] if rev else np.nan, pips=x.pips_now,
                        a2=x.a2, bounces=len(hits)))
u = pd.DataFrame(summary)
u.to_csv(fk.OUT / "cards.csv", index=False, float_format="%.6g")
print(len(d), "shake-outs\n", u.to_string(index=False))
