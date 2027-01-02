"""点検の絵と追加の数。判断の足まで。成績は計算しない。使い方: python draw.py c2のフォルダ"""
import contextlib, io, sys
sys.dont_write_bytecode = True
from collections import Counter
from pathlib import Path
import recheck as R
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
C = Path(sys.argv[1]); SEED = 71
with contextlib.redirect_stdout(io.StringIO()): m, F, ST, ok = R.main()
plt.rcParams["font.family"] = "IPAPGothic"

print("[線] 線の決まりをきびしくした時、線の行がいくつ残るか")
drop = {}
for lad in R.LAD:
    ht, lt = lad.split(">"); b = ok[lad]; mine = {}
    for s in (1, -1): mine.update(R.my_line_rows(F[ht], F[lt], ST[ht], s, 2))
    c = Counter(); drop[lad] = {}; ex = []
    for x in b[(b.method == "line_htf") & b.keep].itertuples():
        v = mine[x.side, x.time, x.etype]; A = R.flip(F[ht], v["s"]); tc, i, lv = v["tc"], v["i"], v["s"] * v["line"]; a = A.a[i]
        mid = slice(tc[0], tc[-1] + 1); aft = slice(tc[-1] + 1, i); z = set()
        if (A.c[mid] > lv).any(): z.add("接触の間に終値が線の上")
        if (A.c[mid] > lv + .3 * A.a[mid]).any(): z.add("接触の間に終値が線のATR0.3上")
        if (A.c[aft] > lv).any(): z.add("最後の接触から抜けの前に終値が線の上")
        if (A.h[tc[0]:i] > lv + .5 * a).any(): z.add("抜けの前に高値が線のATR0.5上")
        if x.prior_breaks >= 3: z.add("前に3回以上またいだ")
        if len(tc) == 2: z.add("接触2回")
        for k in z: c[k] += 1
        c["全部"] += 1; drop[lad][x.side, x.time] = (z, v); ex.append((A.h[tc[0]:i].max() - lv) / a)
    print(lad, dict(c), "線を越えた高さATR 真ん中/上1割", np.round(np.percentile(ex, [50, 90]), 2))
def tot(lads, bad):
    seen = {}
    for l in lads:
        for x in ok[l].itertuples():
            if x.keep and x.method in ("reversal", "line_htf") and not (x.method == "line_htf" and bad and drop[l][x.side, x.time][0] & bad): seen.setdefault((x.side, x.time), x)
    f = {(x.side, x.top_time) for x in seen.values()}; o = {(x.side, x.opp) for x in seen.values()}
    return len(seen), len(o), len(f), round(len(o) / 177, 2), round(len(f) / 177, 2), round(len(o) / 873, 2), round(len(f) / 873, 2)
for lab, bad in (("今", set()), ("接触の間に終値が線の上に出た線を外す", {"接触の間に終値が線の上"}), ("抜けの前に一度でも終値が線の上に出た線を外す", {"接触の間に終値が線の上", "最後の接触から抜けの前に終値が線の上"}), ("3回以上またいだ線を外す(K23)", {"前に3回以上またいだ"}), ("3回接触だけ(K23)", {"接触2回"})):
    print(lab, "入り/機会/最初/週機会/週最初/日機会/日最初 大4h", tot(R.LAD[:1], bad), "小", tot(R.LAD[2:], bad))
g = ok["H4>M15"]; g = g[g.keep & (g.method == "reversal")]; print("[頭] 通った三尊のうち、頭より先の値が押しの中(左肩より前)にある", int((g[g.pattern == "IHS"].bottom_above_low == 1).sum()), "/", int((g.pattern == "IHS").sum()))


def candles(ax, b, lo, hi):
    x = np.arange(lo, hi + 1); up = b.c[lo:hi + 1] >= b.o[lo:hi + 1]; col = np.where(up, "#2a9d62", "#d1495b")
    ax.vlines(x, b.l[lo:hi + 1], b.h[lo:hi + 1], color=col, lw=.7); ax.vlines(x, b.o[lo:hi + 1], b.c[lo:hi + 1] + 1e-4, color=col, lw=min(5, 420 / len(x)))
    ax.tick_params(labelsize=7)

print("[絵] 2回接触の線。乱数", SEED)
for lad in R.LAD:
    ht, lt = lad.split(">"); H, L = F[ht], F[lt]; b = ok[lad]; b = b[(b.method == "line_htf") & b.keep & (b.touches == 2)].sort_values(["time", "side"]).drop_duplicates(["side", "time"])
    pick = b.sample(6, random_state=SEED); fig, ax = plt.subplots(6, 2, figsize=(17, 24))
    for q, x in enumerate(pick.itertuples()):
        z, v = drop[lad][x.side, x.time]; tc, i, s = v["tc"], v["i"], v["s"]; e = int(x.i); j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
        u, w = ax[q]; candles(u, H, max(0, tc[0] - 15), j); candles(w, L, max(0, int(x.top_i) - 40), e)
        far = H.h if s > 0 else H.l
        for k in tc: u.plot(k, far[k], "o", mfc="none", mec="b", ms=11)
        u.axvline(i, color="purple", lw=.8, ls=":"); w.plot(e, x.entry, "ko", ms=6)
        for y in (u, w): y.axhline(x.line, color="orange", lw=1.2)
        w.axhline(x.stop, color="r", ls="--", lw=1); w.axhline(x.target, color="b", ls="--", lw=1)
        u.set_title(f"{q+1} {ht} {x.side} {x.time} 接触{len(tc)} またぎ{x.prior_breaks:.0f} 抜け=点線", fontsize=9); w.set_title(f"{lt} {x.etype} rr{x.rr_top} 損切り{x.stop_pips}pips 足:{x.candle}", fontsize=9)
        print(lad, q + 1, x.side, x.time, x.etype, sorted(z))
    fig.tight_layout(); fig.savefig(R.HERE / f"line2_{lad.replace('>', '-')}.png", dpi=62); plt.close(fig)

print("[カード] key.csv の行と、自分の足で描いた絵")
key = pd.read_csv(R.STUDY / "page/key.csv", encoding="utf-8-sig"); b = ok["H4>M15"]; H, L = F["H4"], F["M15"]; st = ST["H4"]
fig, ax = plt.subplots(10, 2, figsize=(17, 38))
for q, k in enumerate(key.itertuples()):
    x = b[(b.time == k.time) & (b.side == k.side) & (b.method == k.method) & (b.etype == k.etype)]; assert len(x) == 1; x = next(x.itertuples())
    s = 1 if k.side == "long" else -1; e = int(x.i); j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
    a = j
    while a > 0 and st[a - 1] == s: a -= 1          # 向きが変わった足
    p = a - 1
    while p > 0 and st[p - 1] == st[a - 1]: p -= 1  # 前の向きの始まり
    A = R.flip(H, s); end = a + int(np.argmax(A.h[a:j + 1])); beg = p + int(np.argmin(A.l[p:a + 1]))
    P = {c[2:]: int(getattr(x, c)) for c in ("p_A", "p_N", "p_Hd", "p_N2", "p_R", "p_B1") if getattr(x, c) == getattr(x, c)}
    lo = min([*P.values(), int(x.top_i)] if P else [int(x.top_i)]); u, w = ax[q]
    candles(u, H, max(0, min(beg - 10, j - 120)), j); u.plot([beg, end], [s * A.l[beg], s * A.h[end]], "b", lw=2); u.plot(j + 1, k.entry, "ko")
    candles(w, L, max(0, (min(P.values()) if P else lo) - 20), e); w.plot(e, k.entry, "ko"); w.axhline(k.stop, color="r", ls="--")
    for c, i in P.items(): w.annotate(c, (i, L.h[i] if ((c[0] == "N" or (k.method == "cont_pull" and c == "A")) == (s > 0)) else L.l[i]), fontsize=12, color="b")
    if x.line == x.line and k.method == "line_htf": w.axhline(x.line, color="orange")
    u.set_title(f"{k.card} {k.side} {k.pattern} 波 {pd.Timestamp(H.t[beg])} {s*A.l[beg]:.3f} → {pd.Timestamp(H.t[end])} {s*A.h[end]:.3f}", fontsize=9)
    w.set_title(f"入 {k.entry} 損 {k.stop} 利 {k.target}", fontsize=9)
    print(k.card, k.side, k.pattern, k.etype, k.time, "終値", L.c[e], "利確の足", s * R.flip(L, s).h[int(x.top_i)], "| 波", str(pd.Timestamp(H.t[beg])), "→", str(pd.Timestamp(H.t[end])), "波の端からの本数", j - end, "戻り", round((A.h[end] - A.c[j]) / (A.h[end] - A.l[beg]), 2), "| 点", {c: str(pd.Timestamp(L.t[i]))[5:16] for c, i in P.items()}, "頭より先の値が押しにある" if x.bottom_above_low == 1 else "")
fig.tight_layout(); fig.savefig(R.HERE / "cards_mine.png", dpi=50); plt.close(fig)
