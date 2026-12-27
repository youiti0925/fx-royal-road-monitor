"""python -B pics.py : pictures for the owner into docs/research/round98. No trade outcomes."""
from core import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 22, "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round98"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
COL = {1: "#2a78d6", -1: "#eb6834", 0: "#9a9a96", 9: "#ffffff"}
WORD = {1: "上", -1: "下", 0: "レンジ", 9: "不明"}
LC = ("#1f5fd0", "#d0680f", "#8a2bb0")
B = load_bars()
ST = {tf: states(B[tf]) for tf in B}


def jst_like(b):   # trading-day clock (same as wave_range pictures)
    return pd.DatetimeIndex(b["start"]) + pd.Timedelta("7h")


def candles(ax, b, a, z, alpha=1.0):
    i = np.arange(a, z); o, h, l, c = (b[k][a:z] for k in "ohlc")
    ax.vlines(i, l, h, color="#8d8d86", lw=1, alpha=alpha)
    up = c >= o
    ax.bar(i[up], np.maximum(c - o, .005)[up], .7, o[up], color="white", edgecolor="#8d8d86", lw=1, alpha=alpha, zorder=2)
    ax.bar(i[~up], (o - c)[~up], .7, c[~up], color="#8d8d86", edgecolor="#8d8d86", lw=1, alpha=alpha, zorder=2)


def dates(ax, b, a, z, daily=False, nmax=7):
    t = jst_like(b)
    if daily:
        ticks = [i for i in range(a + 1, z) if t[i].month != t[i-1].month and t[i].month % 3 == 1]
        ax.set_xticks(ticks, [f"{t[i].year}年{t[i].month}月" for i in ticks])
    else:
        ticks = list(range(a, z, max(1, (z - a) // nmax)))
        fine = (t[a+1] - t[a]).total_seconds() < 3600
        ax.set_xticks(ticks, [f"{t[i].month}/{t[i].day}" + (f" {t[i].hour}時" if fine else "") for i in ticks])


def banner(fig, title, subs, h):
    fig.text(.5, 1 - .2 / h, BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, 1 - .95 / h, title, ha="left", va="top", fontsize=40)
    for n, s in enumerate(subs):
        fig.text(.02, 1 - (1.75 + n * .48) / h, s, ha="left", va="top", fontsize=26)


def boxof(t, rd):      # the label only, not its pointer line
    t.update_positions(rd); t.update_bbox_position_size(rd)
    return t.get_bbox_patch().get_window_extent(rd).expanded(1.05, 1.1)


def nudge(fig, texts, step):
    """move captions in y until none overlap (per axes)."""
    fig.canvas.draw(); rd = fig.canvas.get_renderer(); left = 0
    for ax in fig.axes:
        placed = []
        for t, sg in [x for x in texts if x[0].axes is ax]:
            for n in range(14):
                box = boxof(t, rd)
                if not any(box.overlaps(q) for q in placed): break
                x, y = t.xyann; t.xyann = (x, y + sg * step)
            else:
                left += 1
            placed.append(boxof(t, rd))
    if left: print("captions still overlapping:", left)


def wave_panel(ax, tf, a, z, texts, daily=False):
    b = B[tf]; st, W = ST[tf]; P = W.big; S = W.children()
    candles(ax, b, a, z, .75)
    lo, hi = b["l"][a:z].min(), b["h"][a:z].max(); r = hi - lo
    ax.set_ylim(lo - r * .28, hi + r * .16); ax.set_xlim(a - 1, z)
    ax.plot([x[1] for x in S], [x[2] for x in S], color="#1f6fe0", lw=2.2, zorder=3)
    ax.plot([x[1] for x in P], [x[2] for x in P], color="black", lw=6, zorder=4, alpha=.85)
    for x in P:
        if a <= x[1] < z and x[3] < z:
            ax.plot([x[1], x[3]], [x[2], x[2]], ":", color="#b00020", lw=2.5, zorder=5)
            ax.plot(x[3], x[2], "D", ms=11, mfc="white", mec="#b00020", mew=2.5, zorder=6)
    # unfinished last leg
    k = P[-1][1]
    if k < z - 1:
        arr = b["h"] if P[-1][0] == "L" else b["l"]
        e = k + 1 + int((np.argmax if P[-1][0] == "L" else np.argmin)(arr[k+1:z]))
        ax.plot([k, e], [P[-1][2], arr[e]], "--", color="black", lw=5, zorder=4)
    for n in range(1, len(P)):
        p, q = P[n-1], P[n]
        x0, x1 = max(p[1], a), min(q[1], z - 1)
        if x1 - x0 < (z - a) * .02: continue
        up = q[2] > p[2]
        word = "大きい上げ" if up else "大きい下げ"
        if n >= 2:
            ratio = abs(q[2] - p[2]) / abs(p[2] - P[n-2][2])
            if ratio < 1: word = f"{'戻り' if up else '押し'} {ratio*100:.0f}%"
        xm = (x0 + x1) / 2; ym = p[2] + (q[2] - p[2]) * (xm - p[1]) / (q[1] - p[1])
        xm = min(max(xm, a + (z - a) * .04), z - (z - a) * .05)
        sg = 1 if n % 2 else -1
        t = ax.annotate(word, (xm, ym), xytext=(0, sg * 75), textcoords="offset points", ha="center", va="center", fontsize=26,
                        fontweight="bold", zorder=8, bbox=dict(fc="#fffbe0", ec="black", lw=1.5),
                        arrowprops=dict(arrowstyle="-", color="black", lw=1.2))
        texts.append((t, sg))
    # what the system said at the time
    band = r * .085; y0 = lo - r * .26; i = a
    s = [x["dir"] for x in st]
    while i < z:
        j = i
        while j < z and s[j] == s[i]: j += 1
        ax.add_patch(Rectangle((i - .5, y0), j - i, band, fc=COL[s[i]], ec="#555" if s[i] == 9 else "none"))
        if (j - i) / (z - a) > .05:
            ax.text((i + j - 1) / 2, y0 + band / 2, WORD[s[i]], ha="center", va="center", color="white" if s[i] in (1, -1) else "black", fontsize=24)
        i = j
    dates(ax, b, a, z, daily)


KEY = ["太い黒線=大きい波   細い青線=その中の小さい波   黒の点線=まだ決まっていない波",
       "赤い ◇ = 山(谷)だと分かった時(それより前は、まだ分からない)",
       "黄色の札は後から付けた名前。押し=上げの途中の下げ / 戻り=下げの途中の上げ(%は前の波の何割戻ったか)",
       "下の帯=その時にシステムが言えたこと(青=上 / だいだい=下 / 灰=レンジ)"]


def month(tf, ym):
    w = np.flatnonzero(jst_like(B[tf]).strftime("%Y-%m") == ym)
    return int(w[0]), int(w[-1]) + 1


for ym in ("2023-03", "2022-06", "2023-08"):
    h = 15; fig, ax = plt.subplots(figsize=(24, h)); texts = []
    fig.subplots_adjust(left=.05, right=.98, top=1 - 3.9 / h, bottom=.05)
    banner(fig, f"ドル円 4時間足 {ym[:4]}年{int(ym[5:])}月:大きい波と、その中の小さい波", KEY, h)
    wave_panel(ax, "H4", *month("H4", ym), texts)
    nudge(fig, texts, 40); fig.savefig(OUT / f"waves_h4_{ym.replace('-', '')}.png", dpi=90); plt.close(fig)
h = 15; fig, ax = plt.subplots(figsize=(30, h)); texts = []
fig.subplots_adjust(left=.04, right=.98, top=1 - 3.9 / h, bottom=.05)
banner(fig, "ドル円 日足 2022年2月〜2024年1月:大きい波と、その中の小さい波", KEY, h)
wave_panel(ax, "D", 0, len(B["D"]["c"]), texts, daily=True)
nudge(fig, texts, 40); fig.savefig(OUT / "waves_daily.png", dpi=80); plt.close(fig)


def draw_line_events(ax, q, color, f):
    for j, k, side, kind in q["ev"]:
        if kind == "none": continue
        m, ms, mfc = dict(bounce=("o", 13, color), **{"pass": ("X", 16, "black"), "flip": ("D", 15, "white")})[kind]
        ax.plot(j, f(j), m, ms=ms, mfc=mfc, mec=color if kind != "pass" else "white", mew=3 if kind == "flip" else 1.5, zorder=6)


rng = np.random.default_rng(98)
picked = []
for tf, name in (("H4", "4時間足"), ("M15", "15分足")):
    b = B[tf]
    T = [int(x) for x in rng.choice(np.arange(LOOK, len(b["c"])), 6, replace=False)]
    for sheet in (1, 2):
        h = 29; fig, axs = plt.subplots(3, 1, figsize=(24, h))
        fig.subplots_adjust(left=.05, right=.76, top=1 - 3.4 / h, bottom=.025, hspace=.17)
        banner(fig, f"ドル円 {name}:今の値段の近くの、強い線 3 本まで({sheet}枚目/2枚)",
               ["● 跳ね返った   × 突き抜けた(黒)   ◇ 抜けた後に、逆から跳ね返った   点線=斜めの線",
                "場面はくじ引き(くじの番号 98)。右はしが「今」。今より先の値段は使っていない。線の強さ=跳ね返り−突き抜け(新しいほど重い)"], h)
        for n, (ax, t) in enumerate(zip(axs, T[(sheet-1)*3:sheet*3])):
            a = max(0, t - LOOK); _, W = ST[tf]
            # rebuild with only bars up to t
            cut = {k: v[:t+1] for k, v in b.items()}
            Wt = Waves(cut)
            for i in range(t + 1): Wt.step(i)
            hz = horizontal(cut, Wt, t)[:3]; sl = slanted(cut, Wt, t)
            candles(ax, cut, a, t + 1)
            lo, hi = cut["l"][a:].min(), cut["h"][a:].max(); r = hi - lo
            ax.set_ylim(lo - r * .08, hi + r * .08); ax.set_xlim(a - 2, t + 2)
            x = 1.012; y = .97
            def note(s, c):
                global y
                ax.text(x, y, s, transform=ax.transAxes, va="top", ha="left", fontsize=24, color=c, linespacing=1.25); y -= .215
            for m, q in enumerate(hz):
                ax.axhline(q["price"], color=LC[m], lw=3, zorder=3)
                draw_line_events(ax, q, LC[m], flat(q["price"]))
                ax.text(a + 1 + m * 8, q["price"], "①②③"[m], color=LC[m], fontsize=30, va="bottom", zorder=8, bbox=dict(fc="white", ec="none", pad=0))
                note(f"{'①②③'[m]} {q['price']:.2f}円\n跳ね返り {q['bounce']}回 / 突き抜け {q['pass']}回\n逆から跳ね返り {q['flip']}回", LC[m])
            for q in sl:
                col = "#0b7a53" if q["slope"] > 0 else "#a0103c"
                xs = np.array([q["s"], t]); ax.plot(xs, q["f"](xs), "--", color=col, lw=3, zorder=3)
                draw_line_events(ax, q, col, q["f"])
                note(f"斜め({'安値' if q['slope'] > 0 else '高値'}を結ぶ線)\n跳ね返り {q['bounce']}回 / 突き抜け {q['pass']}回\n逆から跳ね返り {q['flip']}回", col)
            ax.axvline(t, color="black", lw=2); ax.plot(t, cut["c"][t], "<", ms=18, color="black", zorder=7)
            d = jst_like(b)[t]
            ax.set_title(f"場面 {(sheet-1)*3+n+1}:{d.year}年{d.month}月{d.day}日(今の値段 {cut['c'][t]:.2f}円)", loc="left", fontsize=32)
            dates(ax, cut, a, t + 1)
            picked.append(dict(tf=tf, scene=(sheet-1)*3+n+1, bar=t, date=str(d), close=cut["c"][t],
                               lines=";".join(f"{q['price']:.3f}:{q['bounce']}/{q['pass']}/{q['flip']}" for q in hz), slanted=len(sl)))
        fig.savefig(OUT / f"lines_{tf.lower()}_{sheet}.png", dpi=80); plt.close(fig)

# one "now" card
b = B["H4"]; t = int(rng.integers(LOOK, len(b["c"])))
cut = {k: v[:t+1] for k, v in b.items()}
st, W = states(cut); s = st[-1]; c = cut["c"][t]
hz = horizontal(cut, W, t)
below = next((q for q in hz if q["price"] < c - .0001), None); above = next((q for q in hz if q["price"] > c + .0001), None)
d = s["dir"]; push_end_word = "押し" if d == 1 else "戻り"
say = [f"大きい波 = {WORD[d] if d else 'レンジ'}"]
if d in (1, -1):
    deep = lambda x: "浅い" if x < .382 else "深い" if x > .618 else "ふつう"
    if s["phase"] == "pull":
        say += [f"今は{push_end_word}(大きい{'上げ' if d == 1 else '下げ'}の途中の{'下げ' if d == 1 else '上げ'})",
                f"{push_end_word}の深さ {s['depth']*100:.0f}%({deep(s['depth'])})。一番深い時 {s['deep']*100:.0f}%"]
    elif s["phase"] == "push":
        prev_end, a_, b_ = W.big[-1][2], W.big[-3][2], W.big[-2][2]
        say += [f"今は{'上げ' if d == 1 else '下げ'}の波(前の{'山' if d == 1 else '谷'}を超えて進んでいる)",
                "今は波の端にいる(まだ戻していない)" if s["depth"] < .05 else f"この波の端から {s['depth']*100:.0f}% 戻している",
                f"ひとつ前の{push_end_word}の深さは {abs(prev_end-b_)/abs(b_-a_)*100:.0f}%"]
    else:
        say += [f"今は{'また上げ' if d == 1 else 'また下げ'}(前の{'山' if d == 1 else '谷'}はまだ超えていない)",
                f"{push_end_word}は一番深い時 {s['deep']*100:.0f}%({deep(s['deep'])})"]
    if s["phase"] != "push":
        say += [f"{push_end_word}が終わった形(小さい波で):{'出た' if s['done'] else 'まだ'}"]
elif d == 0:
    say += [f"今はレンジの下から {s['pos']*100:.0f}% の所"]
say += [f"今の大きい波の中で、小さい山・谷は {s['nsmall']} 個できた"]
w = {"up": "切り上げ", "down": "切り下げ", "": "まだ不明"}
say += [f"小さい波:安値は{w[s['hlow']]} / 高値は{w[s['hhigh']]}"]
for q, nm in ((above, "上"), (below, "下")):
    say += [f"{nm}の線(近くで一番強い):{abs(q['price']-c)/.01:.0f} pips 先の {q['price']:.2f}円\n　(跳ね返り {q['bounce']}回 / 突き抜け {q['pass']}回 / 逆から {q['flip']}回)"
            if q else f"{nm}の近くに線はない"]
h = 24; fig = plt.figure(figsize=(20, h))
dd = jst_like(b)[t]
banner(fig, f"今の読み:ドル円 4時間足 {dd.year}年{dd.month}月{dd.day}日(今 {c:.2f}円)", ["場面はくじ引き(くじの番号 98)。この時までに分かったことだけ"], h)
y = 1 - 2.6 / h
for line in say:
    fig.text(.04, y, "・" + line, fontsize=36, va="top", linespacing=1.3); y -= (1.35 if "\n" in line else .72) / h
fig.text(.04, y - .1 / h, "注意:次に線まで来た時、跳ね返ったのは約5割。でたらめな場所の線でも同じくらいだった。\n　　　過去に3回以上跳ね返った線でも増えなかった。「強い」は過去の回数が多いという意味だけ。",
         fontsize=28, va="top", color="#a00000")
ax = fig.add_axes([.07, .04, .88, (y - 2.2 / h) - .04])
a = t - 150; candles(ax, cut, a, t + 1, .8); ax.set_xlim(a - 1, t + 2)
lo, hi = cut["l"][a:].min(), cut["h"][a:].max()
for q in (above, below):
    if q: lo, hi = min(lo, q["price"]), max(hi, q["price"])
ax.set_ylim(lo - (hi - lo) * .06, hi + (hi - lo) * .06)
S = W.children()
ax.plot([x[1] for x in S], [x[2] for x in S], color="#1f6fe0", lw=2.2, zorder=3)
ax.plot([x[1] for x in W.big], [x[2] for x in W.big], color="black", lw=6, zorder=4)
k = W.big[-1][1]; up = W.big[-1][0] == "L"; arr = cut["h"] if up else cut["l"]
e = k + 1 + int((np.argmax if up else np.argmin)(arr[k+1:]))
ax.plot([k, e, t], [W.big[-1][2], arr[e], c], "--", color="black", lw=3.5, zorder=4)
for q, col, nm in ((above, LC[1], "上の線"), (below, LC[0], "下の線")):
    if q:
        ax.axhline(q["price"], color=col, lw=3.5)
        ax.text(a + 1, q["price"], f"{nm} {q['price']:.2f}", color=col, fontsize=28, va="bottom", bbox=dict(fc="white", ec="none", alpha=.85))
ax.plot(t, c, "<", ms=20, color="black", zorder=7)
ax.set_title("太い黒=大きい波 / 細い青=小さい波 / 黒の点線=まだ決まっていない", loc="left", fontsize=26)
dates(ax, cut, a, t + 1)
fig.savefig(OUT / "now_card.png", dpi=80); plt.close(fig)
picked.append(dict(tf="H4", scene="card", bar=t, date=str(dd), close=c))
pd.DataFrame(picked).to_csv(HERE / "tables/picked_scenes.csv", index=False)
print("\n".join(say)); print(pd.DataFrame(picked).to_string(index=False))
