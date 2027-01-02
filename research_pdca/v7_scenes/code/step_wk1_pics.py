"""実験。観測専用。手順WK1 の絵:ひげの下限で反転の足が外れた 9 場面と、残った 3 場面。入る時刻まで。描くのは足と場面の線だけ。
python3 -B step_wk1_pics.py 出すフォルダ"""
import importlib.util, pickle, random, sys
from pathlib import Path
sys.dont_write_bytecode = True
H = Path(__file__).resolve().parents[1]
s_ = importlib.util.spec_from_file_location("wkp", H / "code/step_wk1.py"); M = importlib.util.module_from_spec(s_); s_.loader.exec_module(M)
F, F7, np, pd, rd, ns = M.F, M.F7, M.np, M.pd, M.rd, M.ns
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["font.family"] = "IPAGothic"
LAST20 = "X2378 R2556 X5325 X1152 X1705 X5818 R2221 X0336 X1918 X3914 X1223 X3659 X1563 X4349 X2132 X5674 BL0137 BL0125 BL0184 BL0256".split()

E = M.env(); X = rd(M.TAB.name).set_index("id"); done = pickle.loads((M.W / "part.pkl").read_bytes()); b = E["J"].b5; end = b["end"]; A = E["J"].atr


def bar_at(t):
    j = int(np.searchsorted(end, ns(t))); assert str(end[j])[:16] == t; return j


def ratio(j, sg):
    return M.wick(b["o"][j], b["h"][j], b["l"][j], b["c"][j], sg) / (float(A[j]) * 10000)


def removed(i):
    sg = 1 if X.at[i, "向き"] == "買い" else -1
    best = max((s.split() for s in X.at[i, "K24_ひげで落とした足"].split(";")), key=lambda s: float(s[2])); return bar_at(best[0]), ratio(bar_at(best[0]), sg)


ids = [i for i in X.index if X.at[i, "組"] == "主" and X.at[i, "形"] == "e2" and i not in LAST20]
gone = {i: removed(i) for i in ids if X.at[i, "K24_下限なし"] == "○" and X.at[i, "K24"] == "×"}
kept = {}
for i in ids:
    if X.at[i, "K24"] == "○" and set(X.at[i, "K24_足"].split("・")) <= {"帯の外で閉じたひげの足", "ピンバー"}:
        j = bar_at(X.at[i, "K24_時刻"]); r = ratio(j, 1 if X.at[i, "向き"] == "買い" else -1)
        if 0.5 <= r <= 0.6: kept[i] = (j, r)
rng = random.Random(20270102); picks = []
for t in (0.1, 0.25, 0.45):
    pool = sorted(i for i, (j, r) in gone.items() if abs(r - t) <= 0.02); picks += [(i, *gone[i], False) for i in rng.sample(pool, 3)]
    print(t, "本分の近く(±0.02)の場面", len(pool))
picks += [(i, *kept[i], True) for i in rng.sample(sorted(kept), 3)]; print("残った 0.5〜0.6 の場面", len(kept))
print([(p[0], str(end[p[1]])[:16], round(p[2], 2)) for p in picks])
jst = lambda j: (pd.Timestamp(end[j]) + pd.Timedelta(hours=9)).strftime("%m-%d %H:%M")


def panel(ax, k, i, j, r, ok):
    sg = 1 if X.at[i, "向き"] == "買い" else -1; T = ns(X.at[i, "入る時刻_utc"][:16]); n = int((end <= T).sum()); a = min(j - 8, n - 26); a = max(a, j - 30)
    o, h, l, c = (b[q] for q in "ohlc"); p = F7.core(E, i); ln = np.array([p["line"](m) for m in range(a, n)]); w = p["w"]; xs = np.arange(a, n) - a
    ax.fill_between(xs, ln - w, ln + w, color="#c9a227", alpha=.22, lw=0); ax.plot(xs, ln, color="#8a6d00", lw=1.2)
    for m in range(a, n):
        x = m - a; col = "#d6453d" if c[m] >= o[m] else "#2d6cdf"; ax.plot([x, x], [l[m], h[m]], color=col, lw=1.6, zorder=3)
        ax.add_patch(plt.Rectangle((x - .36, min(o[m], c[m])), .72, max(abs(c[m] - o[m]), .002), color=col, zorder=4))
    lo, hi = min(min(l[a:n]), min(ln - w)), max(max(h[a:n]), max(ln + w)); d = hi - lo
    ax.set_ylim(lo - (.30 if sg > 0 else .10) * d, hi + (.10 if sg > 0 else .30) * d); ax.set_xlim(-1, n - a + .5)
    x = j - a; tip = l[j] if sg > 0 else h[j]; ty = lo - .20 * d if sg > 0 else hi + .20 * d; span = n - a; tx = min(max(x - 6, span * .22), span * .74)
    word = "下ひげ" if sg > 0 else "上ひげ"; pips = M.wick(o[j], h[j], l[j], c[j], sg) / 100
    ax.annotate(f"{jst(j)} の足の{word} {pips:.1f} pips = 普段の足の {r:.2f} 本分\n" + ("0.5 本分以上 → 反転の足に数える" if ok else "0.5 本分に足りない → 数えない"),
                xy=(x, tip - sg * .012 * d), xytext=(tx, ty), ha="center", va="center", fontsize=12.5, color="#000",
                arrowprops=dict(arrowstyle="-|>", color="#7b2cbf", lw=1.3, shrinkB=2), bbox=dict(boxstyle="round", fc="white", ec="#7b2cbf"), zorder=6)
    ax.set_title(f"{k}. {'買い' if sg > 0 else '売り'}  {'○ のまま' if ok else '○ → ×'}(右の端が入る時 {(pd.Timestamp(end[n - 1]) + pd.Timedelta(hours=9)).year}-{jst(n - 1)}・日本時間)", fontsize=14)
    step = 6; ax.set_xticks(range((n - a - 1) % step, n - a, step)); ax.set_xticklabels([jst(a + t)[6:] for t in ax.get_xticks().astype(int)], fontsize=10)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain"); ax.tick_params(axis="y", labelsize=10); ax.grid(alpha=.25)


out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for f in (1, 2):
    p = out / f"WK1_{f:02d}.png"; assert not p.exists(), p
    fig, axs = plt.subplots(3, 2, figsize=(16, 15.5), dpi=90)
    for q, ax in enumerate(axs.flat): k = (f - 1) * 6 + q; panel(ax, k + 1, *picks[k])
    fig.suptitle("線へ戻った後の反転の足:ひげが小さい足は数えない(5 分足。黄色の帯が線)", fontsize=17)
    fig.tight_layout(rect=(0, 0, 1, .975)); fig.savefig(p); plt.close(fig); print(p, p.stat().st_size)
