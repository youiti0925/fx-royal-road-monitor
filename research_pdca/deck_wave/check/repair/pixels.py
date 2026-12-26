"""所有者に見せるカードの絵の点の高さを測り、1分足から作った値段と比べる。もう1つ: 線の追加の数と、くじで飛ばした3件。使い方: python pixels.py c2のフォルダ"""
import contextlib, io, sys
sys.dont_write_bytecode = True
from pathlib import Path
import recheck as R
import numpy as np, pandas as pd
from PIL import Image
with contextlib.redirect_stdout(io.StringIO()): m, F, ST, ok = R.main()
D = R.REPO / "docs/research/round60"; key = pd.read_csv(R.STUDY / "page/key.csv", encoding="utf-8-sig"); b = ok["H4>M15"]; H, L = F["H4"], F["M15"]; st = ST["H4"]
def rows(im, rgb, tol=40): return np.nonzero((np.abs(im.astype(int) - rgb).sum(2) < tol))
def dot(im):  # 黒い丸: 黒が横に20点以上続く行の真ん中
    k = (im.sum(2) < 60); y = [r for r in range(50, im.shape[0]) if k[r].sum() >= 20 and np.diff(np.nonzero(np.diff(np.r_[0, k[r].astype(int), 0]))[0])[::2].max() >= 22]; return (min(y) + max(y)) / 2
for k in key.itertuples():
    x = next(b[(b.time == k.time) & (b.side == k.side) & (b.method == k.method) & (b.etype == k.etype)].itertuples()); s = 1 if k.side == "long" else -1; e = int(x.i)
    im = np.array(Image.open(D / f"card{k.card:02d}_b.png").convert("RGB")); y = lambda a: a.min() + (a.max() - a.min()) / 2
    red = rows(im, (198, 40, 40)); red = np.bincount(red[0][red[1] < 60]).nonzero()[0]; ys = y(red); q = np.nonzero(im[:, 444].astype(int).sum(1) < 60)[0]; q = max(np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1), key=len); ye = y(q)  # 丸は横444の所
    pur = rows(im, (142, 36, 170))[0]; pts = [getattr(x, "p_" + c) for c in ("A", "N", "Hd", "N2", "R", "B1")]; pts = [int(v) for v in pts if v == v]
    px = (k.entry - k.stop) / (ys - ye)          # 1画素の値段
    hi, lo = k.entry + (ye - pur.min() - 4) * px, k.entry - (pur.max() - 4 - ye) * px
    if pts:
        far = {c: (L.h if ((c[0] == "N" or (k.method == "cont_pull" and c == "A")) == (s > 0)) else L.l)[int(getattr(x, "p_" + c))] for c in ("A", "N", "Hd", "N2", "R", "B1") if getattr(x, "p_" + c) == getattr(x, "p_" + c)}
        w = [*far.values(), k.entry]
    else: w = [k.target]
    g = rows(im, (23, 128, 58)); gr = np.bincount(g[0][(g[1] < 440)], minlength=1); gl = np.nonzero(gr > 150)[0]; tp = round(k.entry + (ye - y(gl)) * px, 3) if len(gl) else "矢印"
    A = np.array(Image.open(D / f"card{k.card:02d}_a.png").convert("RGB")); bl = rows(A, (20, 87, 200)); yd = dot(A); j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1
    a = j
    while a > 0 and st[a - 1] == s: a -= 1
    p = a - 1
    while p > 0 and st[p - 1] == st[a - 1]: p -= 1
    V = R.flip(H, s); top = V.h[a:j + 1].max(); bot = V.l[p:a + 1].min(); pa = (yd - bl[0].min() - 6) / (bl[0].max() - bl[0].min() - 12); want = ((s * top if s > 0 else s * bot) - k.entry) / (top - bot)
    slope = "上" if bl[1][bl[0].argmin()] > bl[1][bl[0].argmax()] else "下"
    print(k.card, "1画素", round(px, 4), "| 型の線の上端/下端 絵", round(hi, 3), round(lo, 3), "足", round(max(w), 3), round(min(w), 3), "| 利確 絵", tp, "表", k.target, "| 波の線の傾き", slope, k.side, "いまの位置 絵", round(pa, 2), "足", round(want, 2), "| rr", round(abs(k.target - k.entry) / abs(k.entry - k.stop), 2), k.rr)
print("\n飛ばした3件の頭")
o = pd.read_pickle(Path(sys.argv[1]) / "USDJPY_H4-M15_s4.pkl")
for t, et in (("2024-02-20 11:15:00", "return"), ("2022-03-30 18:45:00", "return"), ("2024-11-22 19:15:00", "break")):
    x = next(o[(o.time == t) & (o.etype == et) & (o.pattern == "IHS")].itertuples()); s = 1 if x.side == "long" else -1; V = R.flip(L, s); print(t, x.side, "頭", s * V.l[int(x.p_Hd)], "首と首の間の端", s * V.l[int(x.p_N):int(x.p_N2) + 1].min())
print("\n線: 抜けの前に、終値が線のATR0.3より先に出ていた(次の足が続かず抜けと数えなかった)行")
bad = {}
for lad in R.LAD:
    ht, lt = lad.split(">"); mine = {}
    for s in (1, -1): mine.update(R.my_line_rows(F[ht], F[lt], ST[ht], s, 2))
    d = ok[lad]; d = d[(d.method == "line_htf") & d.keep]; n = 0
    for x in d.itertuples():
        v = mine[x.side, x.time, x.etype]; A = R.flip(F[ht], v["s"]); u = np.arange(v["tc"][0] + 1, v["i"]); z = bool((A.c[u] > v["s"] * v["line"] + .3 * A.a[u]).any()); n += z; bad[lad, x.side, x.time] = z
    print(lad, n, "/", len(d))
for nm, lads in (("大4h", R.LAD[:1]), ("小", R.LAD[2:])):
    z = {(x.side, x.time): x for l in lads for x in ok[l].itertuples() if x.keep and (x.method == "reversal" or (x.method == "line_htf" and not bad[l, x.side, x.time]))}
    print(nm, "それを外すと 入り", len(z), "機会", len({(x.side, x.opp) for x in z.values()}), "最初", len({(x.side, x.top_time) for x in z.values()}))
