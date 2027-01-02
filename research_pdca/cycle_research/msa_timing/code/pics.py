"""Pictures. Every chart is cut at the signal bar (nothing after it is drawn). Scenes drawn at random, seed 100."""
from common import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 17, "axes.unicode_minus": False})

OUT = ROOT / "docs/research/round100"
B, h4 = load()
m5 = B["M5"]
BANNER = "観測専用 / READY通知不可 / 売買未使用"
NAME = {"A": "A：平均の線（10本・25本）まで戻って、はね返ったら入る",
        "B": "B：戻りの途中の小さい山を、終値で上に抜けたら入る（下向きは逆）",
        "C": "C：下の2本の線（MACD）が、戻りのあとで交差したら入る"}
BEFORE, PAD = 60, 8

def candles(ax, o, h, l, c):
    for x in range(len(c)):
        col = "#d9342b" if c[x] >= o[x] else "#1f5fbf"
        ax.plot([x, x], [l[x], h[x]], color=col, lw=1)
        ax.add_patch(plt.Rectangle((x-.35, min(o[x], c[x])), .7, max(abs(c[x]-o[x]), .002), color=col))

def jst(t):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime("%Y年%-m月%-d日 %H:%M")

def big_panel(ax, i, d):
    """big wave: completed 4-hour bars only, up to the signal time."""
    k = np.searchsorted(h4["end"], m5["end"][i], side="right")
    a = max(0, k - 90)
    candles(ax, *(h4[x][a:k] for x in "ohlc"))
    ax.set_title(f"大きい流れ（4時間足）：{'上向き' if d == 1 else '下向き'} → {'買い' if d == 1 else '売り'}だけ", fontsize=19)
    ax.annotate("いまここ", (k-a-1, h4["c"][k-1]), xytext=(k-a-16, h4["c"][k-1] + (-1 if d == 1 else 1)*(h4["h"][a:k].max()-h4["l"][a:k].min())*.3),
                arrowprops=dict(arrowstyle="->", lw=2), fontsize=16)
    ax.set_xticks([])

def entry_panel(ax, sub, i, d, cand, a, end, mark_bar=None):
    b = m5
    o, h, l, c = (b[x][a:end+1] for x in "ohlc")
    candles(ax, o, h, l, c)
    n = end - a + 1
    s = i - a
    t, j = top_low(b, i, d)
    rng = h.max() - l.min()
    if j > t:
        ax.axvspan(max(t-a, -0.5), j-a+.5, color="#ffd966", alpha=.35)
        ax.text(max(t-a, 0), h.max() + rng*.07, "戻り（黄色）", fontsize=16, color="#8a6d00")
    if cand == "A":
        for w, col in ((10, "#e07b00"), (25, "#1a8f3c")):
            v = pd.Series(b["c"]).rolling(w).mean().values[a:end+1]
            ax.plot(range(n), v, color=col, lw=2.5, label=f"{w}本の平均の線")
        ax.legend(loc="upper left" if d == 1 else "lower left", fontsize=14)
    if cand == "B":
        _, hh, _, _ = mirrored(b, d)
        sw = [k for k in swings(hh) if k + SWING <= i]
        k1 = sw[-1]
        y = b["h"][k1] if d == 1 else b["l"][k1]
        ax.hlines(y, max(k1-a, 0), s+.5, color="black", lw=3)
        ax.plot(k1-a, y, "o", ms=12, mfc="none", color="black") if k1 >= a else None
        ax.text(max(k1-a-2, 0), y + d*rng*.04, "直前の小さい" + ("山" if d == 1 else "谷"), fontsize=16, ha="left", va="bottom" if d == 1 else "top")
    if cand == "C":
        ml, sl = macd(b["c"])
        sub.bar(range(n), (ml-sl)[a:end+1], color="#bbbbbb")
        sub.plot(range(n), ml[a:end+1], color="#d9342b", lw=2.5)
        sub.plot(range(n), sl[a:end+1], color="#1f5fbf", lw=2.5)
        sub.axhline(0, color="k", lw=.8)
        sub.plot(s, ml[i], "o", ms=18, mfc="none", color="black", mew=3)
        sub.set_title("2本の線（MACD）：○で交差", fontsize=16); sub.set_xticks([]); sub.set_yticks([]); sub.set_xlim(-1, n+PAD)
    price = b["c"][i]
    ax.annotate("ここで入る合図", (s, price), xytext=(s-24, l.min()-rng*.2 if d == 1 else h.max()+rng*.2),
                fontsize=22, fontweight="bold", color="#b00000", arrowprops=dict(arrowstyle="-|>", lw=3, color="#b00000"),
                bbox=dict(fc="#fff2f2", ec="#b00000"))
    ax.plot(s, price, "o", ms=16, mfc="none", color="#b00000", mew=3)
    ax.set_xlim(-1, n+PAD); ax.set_ylim(l.min()-rng*.3, h.max()+rng*.3); ax.set_xticks([])

def cell(fig, gs, cand, i, d, title):
    n_rows = 3 if cand == "C" else 2
    g = gs.subgridspec(n_rows, 1, height_ratios=[1, 2.2, .9][:n_rows], hspace=.28)
    big_panel(fig.add_subplot(g[0]), i, d)
    ax = fig.add_subplot(g[1])
    sub = fig.add_subplot(g[2]) if cand == "C" else None
    entry_panel(ax, sub, i, d, cand, i - BEFORE, i)
    ax.set_title(title, fontsize=18)

def banner(fig, title, note, ys=(.985, .955, .928)):
    fig.text(.5, ys[0], BANNER, ha="center", va="top", fontsize=26, color="white", bbox=dict(fc="#b00000", ec="none", pad=8))
    fig.text(.5, ys[1], title, ha="center", va="top", fontsize=30, fontweight="bold")
    fig.text(.5, ys[2], note, ha="center", va="top", fontsize=18)

S = {k: signals(m5, k) for k in CANDS}
rng = np.random.default_rng(100)
scenes = []
for cand in CANDS:
    pool = [(i, d) for i, d in S[cand] if i > BEFORE + 100]
    pick = [pool[k] for k in rng.choice(len(pool), 4, replace=False)]
    fig = plt.figure(figsize=(24, 24))
    gs = fig.add_gridspec(2, 2, top=.89, bottom=.02, left=.04, right=.98, hspace=.16, wspace=.1)
    for n, (i, d) in enumerate(pick):
        cell(fig, gs[n//2, n % 2], cand, i, d, f"場面{n+1}　5分足　{jst(m5['end'][i])}（日本時間）")
        scenes.append(dict(sheet=cand, scene=n+1, signal_close_utc=str(pd.Timestamp(m5['end'][i])), direction=d))
    banner(fig, NAME[cand], "くじ引きで選んだ4場面（良い例を選んでいない）。合図より後の値動きは描いていない。")
    fig.savefig(OUT / f"{cand}_4scenes.png", dpi=70); plt.close(fig)

# comparison: pullbacks where all three fired within 30 bars, one drawn at random
pool = []
for i, d in S["B"]:
    near = {k: [j for j, dd in S[k] if dd == d and i-15 <= j <= i+15] for k in ("A", "C")}
    if near["A"] and near["C"] and i > BEFORE + 100:
        trip = dict(A=near["A"][0], B=i, C=near["C"][0])
        if max(trip.values()) - min(trip.values()) >= 2: pool.append((trip, d))
trip, d = pool[rng.integers(len(pool))]
end = max(trip.values()); a = min(trip.values()) - BEFORE + 10
fig = plt.figure(figsize=(33, 14))
gs = fig.add_gridspec(1, 3, top=.79, bottom=.03, left=.03, right=.99, wspace=.1)
for n, k in enumerate("ABC"):
    g = gs[n].subgridspec(3, 1, height_ratios=[1, 2.4, .9], hspace=.28)
    big_panel(fig.add_subplot(g[0]), end, d)
    ax = fig.add_subplot(g[1]); sub = fig.add_subplot(g[2])
    if k != "C": sub.axis("off")
    entry_panel(ax, sub if k == "C" else None, trip[k], d, k, a, end)
    ax.axvline(trip[k]-a, color="#b00000", ls="--", lw=1.5)
    head = {"A": "A：平均の線ではね返り", "B": "B：小さい" + ("山を上" if d == 1 else "谷を下") + "に抜ける", "C": "C：2本の線が交差（MACD）"}[k]
    ax.set_title(f"{head}\n合図 {jst(m5['end'][trip[k]])[-5:]}", fontsize=24, fontweight="bold")
    scenes.append(dict(sheet="compare", scene=k, signal_close_utc=str(pd.Timestamp(m5['end'][trip[k]])), direction=d))
banner(fig, "MSA はどれの事に近いですか　（A / B / C）",
       f"同じ場面（5分足 {jst(m5['end'][end])}）。3つの合図が近くに出た場面の中から、くじ引きで1つ。合図より後は、ほかの案の合図までしか描いていない。", (.985, .935, .88))
fig.savefig(OUT / "compare_ABC.png", dpi=65); plt.close(fig)
pd.DataFrame(scenes).to_csv(ROOT / "research_pdca/cycle_research/msa_timing/tables/scenes.csv", index=False)
print(len(pool), trip, d)
