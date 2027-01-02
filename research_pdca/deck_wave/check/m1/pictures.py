"""くじの引き直し、カード10枚の照合、別の12件の絵。判断の足まで。使い方: python pictures.py c2のフォルダ 作業フォルダ"""
import sys
from base import *
from PIL import Image
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; plt.rcParams["font.family"] = "IPAPGothic"
C, TMP = sys.argv[1:3]; m, F, ST = get(TMP); cal = R.news_times(); b, _ = gated(C, "M15>M1", F, ST, cal); H, L, st = F["M15"], F["M1"], ST["M15"]
g = b[b.keep].drop_duplicates(["method", "side", "time", "entry", "stop"]); key = pd.read_csv(R.STUDY / "page/key_small.csv", encoding="utf-8-sig"); I = (g.method == "reversal") & (g.pattern == "IHS")
sets = [(3, g[I & (g.break_over_neck2 == 1)]), (2, g[I & (g.break_over_neck2 == 0)]), (2, g[(g.method == "reversal") & (g.pattern == "DB")]), (2, g[g.method == "cont_pull"]), (1, g[g.method == "line_htf"])]
rng = np.random.default_rng(60); used, out, skip = set(), [], 0
for n, x in sets:
    x = list(x.sort_values(["time", "side", "etype"], kind="stable").itertuples()); c = 0
    for k in rng.permutation(len(x)):
        r = x[int(k)]
        if (r.side, r.opp) in used: skip += 1; continue
        used.add((r.side, r.opp)); out.append(r); c += 1
        if c == n: break
out = [out[int(k)] for k in rng.permutation(10)]
print("くじ: 10枚とも同じ", [(r.time, r.side, r.etype, r.pattern) for r in out] == [(k.time, k.side, k.etype, k.pattern) for k in key.itertuples()], "値も同じ", all(abs(getattr(r, q) - getattr(k, q)) < 1e-9 for r, k in zip(out, key.itertuples()) for q in ("entry", "stop", "target")), "同じ押しで飛ばした", skip, "組の大きさ", [len(x) for _, x in sets])
def wave(s, j):
    a = j
    while a > 0 and st[a - 1] == s: a -= 1
    p = a - 1
    while p > 0 and st[p - 1] == st[a - 1]: p -= 1
    A = R.flip(H, s); return p + int(np.argmin(A.l[p:a + 1])), a + int(np.argmax(A.h[a:j + 1]))
def near(im, rgb): return np.nonzero(np.abs(im.astype(int) - rgb).sum(2) < 40)
mid = lambda a: (a.min() + a.max()) / 2
D = R.REPO / "docs/research/round61"
for n, x in enumerate(out, 1):
    s = 1 if x.side == "long" else -1; e = int(x.i); im = np.array(Image.open(D / f"card{n:02d}_b.png").convert("RGB")); z = near(im, (198, 40, 40)); ys = mid(z[0][z[1] < 60]); q = np.nonzero(im[:, 444].astype(int).sum(1) < 60)[0]; ye = mid(max(np.split(q, np.nonzero(np.diff(q) > 1)[0] + 1), key=len)); px = (x.entry - x.stop) / (ys - ye)
    pur = near(im, (142, 36, 170))[0]; hi, lo = x.entry + (ye - pur.min() - 4) * px, x.entry - (pur.max() - 4 - ye) * px
    P = {c: int(getattr(x, "p_" + c)) for c in ("A", "N", "Hd", "N2", "R", "B1") if getattr(x, "p_" + c) == getattr(x, "p_" + c)}; w = [(L.h if ((c[0] == "N" or (x.method == "cont_pull" and c == "A")) == (s > 0)) else L.l)[i] for c, i in P.items()] + [x.entry]
    if not P: w.append(x.target)
    j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1; p, a = wave(s, j); A = np.array(Image.open(D / f"card{n:02d}_a.png").convert("RGB")); bl = near(A, (20, 87, 200)); k = (A.astype(int).sum(2) < 60)[60:]; yy = [r for r in range(len(k)) if any(20 <= len(u) <= 27 for u in np.split(np.nonzero(k[r])[0], np.nonzero(np.diff(np.nonzero(k[r])[0]) > 1)[0] + 1))]; yd = 60 + (min(yy) + max(yy)) / 2
    V = R.flip(H, s); top, bot = (V.h[a], V.l[p]) if s > 0 else (-V.l[p], -V.h[a]); g_ = near(im, (23, 128, 58)); cnt = np.bincount(g_[0][g_[1] < 440], minlength=1); gl = np.nonzero(cnt > 150)[0]
    print(n, x.side, x.pattern, x.etype, x.time, "型の線 絵", round(hi, 3), round(lo, 3), "足", round(max(w), 3), round(min(w), 3), "| 利確", round(x.entry + (ye - mid(gl)) * px, 3) if len(gl) else "矢印", x.target, "| いまの位置 絵", round((yd - bl[0].min() - 6) / (bl[0].max() - bl[0].min() - 12), 2), "足", round((top - x.entry) / (top - bot), 2), "波の端から", j - a, "本 戻り", round((V.h[a] - V.c[j]) / (V.h[a] - V.l[p]), 2), "型の足の数", (P["R"] - P["A"]) if P else "-", "左右比", x.shoulder_ratio, "日足逆", x.daily_against)
def candles(ax, q, lo, hi):
    x = np.arange(lo, hi + 1); col = np.where(q.c[lo:hi + 1] >= q.o[lo:hi + 1], "#2a9d62", "#d1495b"); ax.vlines(x, q.l[lo:hi + 1], q.h[lo:hi + 1], color=col, lw=.7); ax.vlines(x, q.o[lo:hi + 1], q.c[lo:hi + 1] + 1e-4, color=col, lw=min(5, 330 / len(x))); ax.tick_params(labelsize=7)
def sheet(rows, name):
    fig, ax = plt.subplots(len(rows), 3, figsize=(22, 3.9 * len(rows)))
    for q, x in enumerate(rows):
        s = 1 if x.side == "long" else -1; e = int(x.i); j = int(np.searchsorted(H.end, L.end[e], side="right")) - 1; p, a = wave(s, j); P = {c: int(getattr(x, "p_" + c)) for c in ("A", "N", "Hd", "N2", "R", "B1") if getattr(x, "p_" + c) == getattr(x, "p_" + c)}
        u, v, w = ax[q]; candles(u, H, max(0, min(p - 10, j - 80)), j); A = R.flip(H, s); u.plot([p, a], [s * A.l[p], s * A.h[a]], "b", lw=2); u.plot(j + 1, x.entry, "ko"); candles(v, L, min(int(x.top_i), min(P.values(), default=e)) - 10, e); candles(w, L, (min(P.values()) if P else max(int(x.top_i), e - 120)) - 12, e)
        for y in (v, w): y.plot(e, x.entry, "ko", ms=5); y.axhline(x.stop, color="r", ls="--", lw=1)
        v.axhline(x.target, color="b", ls="--", lw=1)
        up = lambda c: (c[0] == "N" or (x.method == "cont_pull" and c == "A")) == (s > 0)
        for c, i in P.items(): w.annotate(c, (i, L.h[i] if up(c) else L.l[i]), color="b", fontsize=11, va="bottom" if up(c) else "top")
        if P: k = [c for c in ("A", "B1", "N", "Hd", "N2", "R") if c in P]; w.plot([P[c] for c in k], [L.h[P[c]] if up(c) else L.l[P[c]] for c in k], color="purple", lw=1.2, alpha=.7)
        w.axhline(x.line, color="orange", lw=.8); u.set_title(f"{q+1} 15分足 {x.side} {x.time}", fontsize=10); v.set_title("押しの始まりから(1分足)", fontsize=10); w.set_title(f"{x.method} {x.pattern} {x.etype} 損{x.stop_pips}pips 利益{x.rr_top}倍 差{x.spread_pips}", fontsize=10)
        print(name, q + 1, x.side, x.time, x.method, x.pattern, x.etype, "損", x.stop_pips, "利", x.rr_top, "型の足の数", (P["R"] - P["A"]) if P else "-", "左右比", x.shoulder_ratio, "型/押し", x.shape_over_pull, "頭より先が前にある", x.bottom_above_low)
    fig.tight_layout(); fig.savefig(HERE / f"{name}.png", dpi=50); plt.close(fig)
sheet(out[:5], "cards_mine_1"); sheet(out[5:], "cards_mine_2")
v = pd.DataFrame([x for x in union([b]) if (x.side, x.opp) not in used]).sample(12, random_state=909).itertuples(); v = list(v); sheet(v[:6], "other12_1"); sheet(v[6:], "other12_2")
f = union([b]); r = [x for x in f if x.pattern == "IHS"]; q = np.array([x.shoulder_ratio for x in r]); wd = np.array([x.p_R - x.p_A for x in f if x.pattern in ("IHS", "DB")]); print("型の長さ(1分足の本数) 真ん中/下1割", np.percentile(wd, [50, 10]), "三尊の左右比 3倍より片寄り", int(((q > 3) | (q < 1 / 3)).sum()), "/", len(q), "頭より先が前にある", sum(x.bottom_above_low == 1 for x in r), "日足が逆", sum(x.daily_against for x in f), "/", len(f), "利益5倍超", sum(x.rr_top > 5 for x in f), "10倍超", sum(x.rr_top > 10 for x in f))
