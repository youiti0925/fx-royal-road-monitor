"""8 random scenes (seed 104) of the middle reading (page-8 order, with CHoCH), cut at the entry bar, and
4 random 'weak levels'. No outcome is computed."""
from lib import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
F = "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"
fm.fontManager.addfont(F)
plt.rcParams.update({"font.family": fm.FontProperties(fname=F).get_name(), "font.size": 17, "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round104"
NAME = {"D": "日足", "H4": "4時間足", "H1": "1時間足", "M15": "15分足", "M5": "5分足"}


def candles(ax, b, s, a, z):
    """real-price candles of bars a..z-1."""
    for i in range(a, z):
        o, c = s * b["o"][i], s * b["c"][i]
        h, l = sorted((s * b["h"][i], s * b["l"][i]), reverse=True)
        col = "#c0392b" if c >= o else "#2c6fbb"
        ax.vlines(i, l, h, color=col, lw=1)
        ax.add_patch(plt.Rectangle((i - .36, min(o, c)), .72, max(abs(c - o), 0.002), color=col))


def jst(t):
    return (pd.Timestamp(t) + pd.Timedelta("9h")).strftime("%Y-%m-%d %H:%M")


def timeaxis(ax, b, a, z):
    ix = np.linspace(a, z - 1, 6).astype(int)
    ax.set_xticks(ix); ax.set_xticklabels([jst(b["start"][i])[5:] for i in ix], fontsize=13)
    ax.grid(alpha=.25)


def note(ax, text, xy, dxy, col="black", size=18):
    ax.annotate(text, xy=xy, xytext=dxy, textcoords="offset points", fontsize=size, color=col, ha="center",
                arrowprops=dict(arrowstyle="->", color=col, lw=2), bbox=dict(fc="white", ec=col, alpha=.9), zorder=10)


def banner(fig, sub, y=.962):
    fig.text(.5, .992, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=24, color="white",
             bbox=dict(fc="#b00020", ec="none", pad=8))
    fig.text(.5, y, sub, ha="center", va="top", fontsize=19)


def higher(ax, D, s, htf, when, nbars=90):
    b = D.bars(s, htf); j = int(np.searchsorted(D.raw[htf]["end"], when, side="right"))  # closed bars
    _, ev, _, _ = D.st(s, htf)
    ev = [e for e in ev if e[0] < j]
    last = next(e for e in reversed(ev) if e[1] == 1)
    a = max(0, min(j - nbars, last[3] - 10, last[4] - 10))
    candles(ax, b, s, a, j)
    for i, d, lab, p, q in ev:
        if p < a: continue
        y = s * (b["h"][p] if d == 1 else b["l"][p])
        ax.plot([p, i], [y, y], ls="--", color="#333", lw=1.6)
        above = (d == 1) == (s == 1)
        ax.text((p + i) / 2, y, lab, ha="center", va="bottom" if above else "top", fontsize=16, weight="bold",
                color="#b00020" if lab == "CHoCH" else "#10306b")
    q = last[4]; y = s * b["l"][q]
    note(ax, "強い起点\n(ここから前の山谷を抜いた)", (q, y), (0, -62 if s > 0 else 62), "#06603a", 16)
    ax.set_xlim(a - 1, j + 2); ax.margins(y=.17); timeaxis(ax, b, a, j)
    ax.set_title(f"① {NAME[htf]}: BOS(流れの続き) / CHoCH(流れの変わり目) → {'買い' if s > 0 else '売り'}だけ", fontsize=21)


def scene(D, x, no):
    s, htf, ltf, u, m = x["s"], x["htf"], x["ltf"], x["u"], x["m"]
    b = D.bars(s, ltf); line = x["grab"]; up = s > 0
    i = D.minute(x["time"]); fill = s * D.X[s]["fill"][i]; stop = s * D.stop_of(x)
    tb = D.tb(s, htf, x["time"], D.X[s]["fill"][i]); ta = s * x["ta"]
    fig, ax = plt.subplots(2, 1, figsize=(17, 19), gridspec_kw=dict(height_ratios=[1, 1.75]))
    higher(ax[0], D, s, htf, x["time"])
    A = ax[1]
    a = max(0, min(line["p1"], x["pH"]) - 8); n = u + 1; wid = n - a; right = n + max(8, wid * .2)
    candles(A, b, s, a, n)
    lv = s * line["lev"]
    A.plot([line["p1"], line["grab"]], [lv, lv], color="#222", lw=2.5, ls=":")
    A.plot([line["p1"], line["p2"]], [s * b["l"][line["p1"]], s * b["l"][line["p2"]]], "o", ms=17, mfc="none", color="#222", mew=2.5)
    note(A, f"{'サポート' if up else 'レジスタンス'}の線\n(2回はね返った)", (line["p1"], lv), (10, -75 if up else 75))
    sp = line["spike"]
    note(A, "ストップ狩り\n(線を抜けて戻る)", (sp, s * b["l"][sp]), (55, -65 if up else 65), "#b00020")
    lo, hi = sorted((s * x["lo"], s * x["hi"]))
    A.add_patch(plt.Rectangle((m - 1.5, lo), right - m + 1.5, hi - lo, fc="#3b5b8c", alpha=.28, ec="#10306b", lw=2))
    A.text(right - .5, (lo + hi) / 2, "需要ゾーン" if up else "供給ゾーン", ha="right", va="center", fontsize=19, color="#10306b", weight="bold")
    f1, f2 = sorted((s * x["fvg"][0], s * x["fvg"][1]))
    A.add_patch(plt.Rectangle((m - 1, f1), right - m + 1, f2 - f1, fc="#2e9e6b", alpha=.22, ec="#06603a", lw=1.5))
    A.text(right - .5, (f1 + f2) / 2, "FVG(すき間)", ha="right", va="center", fontsize=19, color="#06603a", weight="bold")
    mh = s * b["h"][m]
    note(A, "勢いの足", (m, s * (b["o"][m] + b["c"][m]) / 2), (-105, 0), "#10306b")
    cl = s * b["h"][x["pH"]]
    ci = x["pH"] + int(np.argmax(b["c"][x["pH"] + 1:u + 1] > b["h"][x["pH"]])) + 1
    A.plot([x["pH"], ci], [cl, cl], ls="--", color="#b00020", lw=2.5)
    note(A, "CHoCH\n(流れの変わり目)", ((x["pH"] + ci) / 2, cl), (-30, 55 if up else -55), "#b00020")
    A.plot([n], [fill], marker="^" if up else "v", ms=22, color="black", zorder=9)
    note(A, f"入る({'買い' if up else '売り'})\n{fill:.3f}", (n, fill), (75, 80 if up else -80), "black", 21)

    def level(y, text, col):
        A.plot([u - wid * .12, right], [y, y], color=col, lw=3)
        A.text(right + wid * .01, y, f"{text}\n{y:.3f}", va="center", fontsize=18, color=col, weight="bold")
    level(stop, "損切り", "#b00020")
    pa = s * (ta - fill) / PIP
    if pa > 0: level(ta, f"利確a(抜いた山谷)", "#06603a")
    else: A.text(a, A.get_ylim()[1], "利確a: 入る値がもう超えている → 見送り", fontsize=18, color="#06603a", va="top")
    seen = [s * b[k][a:n] for k in "hl"] + [np.array([stop, fill] + ([ta] if pa > 0 else []))]
    y0, y1 = min(v.min() for v in seen), max(v.max() for v in seen); span = y1 - y0
    far = tb and not (y0 - .5 * span <= s * tb[0] <= y1 + .5 * span)
    if far:
        A.text(right + wid * .2, y1 + .05 * span if up else y0 - .05 * span,
               f"{'↑' if up else '↓'} 利確bは絵の外\n{s * tb[0]:.3f}", ha="right", fontsize=18, color="#7b3fa0", weight="bold")
    elif tb: level(s * tb[0], "利確b(向こうの" + ("供給ゾーン" if tb[1] == "supply" and up else "需要ゾーン" if tb[1] == "supply" else "弱い水準") + ")", "#7b3fa0")
    else: A.text(a, A.get_ylim()[0], "利確b: 向こう側の場所が無い → 見送り", fontsize=18, color="#7b3fa0", va="bottom")
    A.set_xlim(a - 1, right + wid * .2); A.margins(y=.2); timeaxis(A, b, a, n)
    A.set_title(f"② {NAME[ltf]}: ストップ狩り → 勢いの足 → CHoCH → 箱に戻る → 入る(ここで絵を切っています)", fontsize=21, pad=34)
    risk = abs(fill - stop) / PIP
    banner(fig, f"場面{no}  {jst(x['time'])} 日本時間  ドル円  損切りまで {risk:.1f} pips / 利確a {pa:.1f} / 利確b "
           + (f"{s * (s * tb[0] - fill) / PIP:.1f}" if tb else "無し"))
    fig.tight_layout(rect=(0, 0, 1, .945))
    fig.savefig(OUT / f"scene_{no}.png", dpi=80); plt.close(fig)
    print("scene", no, jst(x["time"]), s, htf, ltf, "risk", round(risk, 1), "a", round(pa, 1))


def weak(D, z, s, htf, no):
    b = D.bars(s, htf); up = s > 0
    ph = D.st(s, htf)[2]; q, pH = z["q"], z["pH"]; pH2 = int(ph[np.searchsorted(ph, q)])
    n = z["known"] + 1; a = max(0, pH - 25)
    fig, A = plt.subplots(figsize=(16, 10))
    candles(A, b, s, a, n)
    top = s * b["h"][pH]; low = s * b["l"][q]
    A.plot([pH, n + 3], [top, top], ls="--", color="#333", lw=2)
    note(A, "直近の" + ("高値" if up else "安値"), (pH, top), (-20, 50 if up else -50))
    A.plot([q, n + 3], [low, low], ls=":", color="#b00020", lw=3)
    note(A, "弱い起点(弱い水準)\nここは抜かれやすい、と資料は言う", (q, low), (0, -75 if up else 75), "#b00020")
    note(A, ("高値" if up else "安値") + "の更新に失敗", (pH2, s * b["h"][pH2]), (40, 60 if up else -60), "#10306b")
    A.set_xlim(a - 1, n + 6); A.margins(y=.22); timeaxis(A, b, a, n)
    A.set_title(f"プログラムが「弱い水準」と言った場所({NAME[htf]}、{'下の安値' if up else '上の高値'})", fontsize=21)
    banner(fig, f"弱い水準{no}  {jst(b['end'][n - 1])} 日本時間に分かった時点まで  ドル円", .93)
    fig.tight_layout(rect=(0, 0, 1, .89))
    fig.savefig(OUT / f"weak_{no}.png", dpi=80); plt.close(fig)


if __name__ == "__main__":
    D = Data()
    pool = [x for htf, ltf in PAIRS for x in both(D.entries_p8, htf, ltf, True)]
    rng = np.random.default_rng(104)
    pick = rng.choice(len(pool), 8, replace=False)
    print("pool", len(pool))
    for no, k in enumerate(sorted(pick, key=lambda k: pool[k]["time"]), 1):
        scene(D, pool[k], no)
    W = [(z, s, tf) for s in (1, -1) for tf, _ in PAIRS for z in D.zones(s, tf)
         if z["kind"] == "weak" and START <= D.bars(s, tf)["end"][z["known"]] < END]
    print("weak pool", len(W))
    for no, k in enumerate(rng.choice(len(W), 4, replace=False), 1):
        weak(D, *W[k], no)
