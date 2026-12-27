"""python -B pics.py : pictures for the owner into docs/research/round96. No outcomes."""
from core import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Patch

fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "font.size": 20, "axes.unicode_minus": False})
OUT = HERE.parents[1] / "docs/research/round96"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
COL = {1: "#2a78d6", -1: "#eb6834", 0: "#9a9a96", 9: "#ffffff"}
WORD = {1: "上昇", -1: "下降", 0: "レンジ", 9: "まだ不明"}
SIZE = {"A": "A(小さい山と谷)", "B": "B(中くらい)", "C": "C(大きい山と谷)"}
RULE = {"A": "A の決まり:左右5本の中で一番高い所が山、一番低い所が谷",
        "B": "B の決まり:そこから「ふつうの足3本ぶん」以上戻ったら、山・谷と決める",
        "C": "C の決まり:左右10本の中で一番、かつ前の山(谷)から「ふつうの足5本ぶん」以上はなれた所"}
B = load_bars()
R = {(tf, c): analyse(B[tf], c) for tf in ("D", "H4") for c in CANDS}


def panel(ax, tf, c, r, a, z, title, fs=20):
    b = B[tf]; start = pd.DatetimeIndex(b["start"])
    idx = np.arange(a, z)
    for i in idx:
        up = b["c"][i] >= b["o"][i]
        ax.vlines(i, b["l"][i], b["h"][i], color="#55554f", lw=1)
        ax.add_patch(Rectangle((i - .35, min(b["o"][i], b["c"][i])), .7, max(abs(b["c"][i] - b["o"][i]), .01),
                               fc="white" if up else "#55554f", ec="#55554f", lw=1, zorder=2))
    lo, hi = b["l"][a:z].min(), b["h"][a:z].max()
    for x in r["boxes"]:
        if x["known"] < z and x["end"] > a: lo, hi = min(lo, x["bot"]), max(hi, x["top"])
    pad = (hi - lo) * .10
    ybot, ytop = lo - pad * 2.1, hi + pad
    band = (hi - lo) * .075
    for x in r["boxes"]:
        x0, x1 = max(x["known"], a), min(x["end"], z - 1)
        if x1 > x0:
            ax.add_patch(Rectangle((x0 - .5, x["bot"]), x1 - x0 + 1, x["top"] - x["bot"], fc="#8c8c88", alpha=.28, ec="#44443f", lw=2.5, zorder=1))
    s = r["st"]; i = a
    while i < z:
        j = i
        while j < z and s[j] == s[i]: j += 1
        ax.add_patch(Rectangle((i - .5, ybot), j - i, band, fc=COL[int(s[i])], ec="#333330" if s[i] == 9 else "none", lw=1))
        if (j - i) / (z - a) > (.035 if s[i] != 9 else .06):
            ax.text((i + j - 1) / 2, ybot + band / 2, WORD[int(s[i])], ha="center", va="center", fontsize=fs, color="black" if s[i] in (0, 9) else "white")
        i = j
    piv = r["piv"]
    for n, p in enumerate(piv):
        typ, k, price = p[0], p[1], p[2]
        if not a <= k < z: continue
        prev = [q for q in piv[:n] if q[0] == typ]
        arrow = "" if not prev else "↑" if price > prev[-1][2] else "↓" if price < prev[-1][2] else "→"
        ax.plot(k, price, "o", ms=10, color="black", zorder=4)
        ax.annotate(("山" if typ == "H" else "谷") + arrow, (k, price), xytext=(0, 9 if typ == "H" else -9), textcoords="offset points",
                    ha="center", va="bottom" if typ == "H" else "top", fontsize=fs, fontweight="bold", zorder=5,
                    bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none", alpha=.8))
    ax.set_xlim(a - 2, z + 1); ax.set_ylim(ybot - band * .2, ytop)
    if tf == "D":
        ticks = [i for i in idx[1:] if start[i].month != start[i - 1].month and start[i].month % 3 == 1]
        labs = [f"{(start[i] + pd.Timedelta('1D')).year}年{(start[i] + pd.Timedelta('1D')).month}月" for i in ticks]
    else:
        ticks = [i for i in idx[1:] if start[i].week != start[i - 1].week]
        labs = [f"{start[i].month}/{start[i].day + 0}" for i in ticks]
        labs = [f"{(start[i] + pd.Timedelta('7h')).month}/{(start[i] + pd.Timedelta('7h')).day}" for i in ticks]
    ax.set_xticks(ticks, labs); ax.set_ylabel("円")
    ax.set_title(title, fontsize=fs + 8, loc="left", pad=12)
    ax.grid(axis="y", color="#e4e4e0", lw=1); ax.set_axisbelow(True)


def head(fig, lines, h):
    y = 1 - .25 / h
    fig.text(.5, y, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    for n, (t, size) in enumerate(lines):
        fig.text(.015, 1 - (1.0 + n * .55) / h, t, ha="left", va="top", fontsize=size)
    fig.legend(handles=[Patch(fc=COL[1], label="下の帯:上昇"), Patch(fc=COL[-1], label="下降"), Patch(fc=COL[0], label="レンジ"),
                        Patch(fc="white", ec="black", label="まだ不明"), Patch(fc="#d8d8d5", ec="#44443f", label="灰色の箱=レンジの上と下")],
               loc="upper left", bbox_to_anchor=(.01, 1 - (1.0 + len(lines) * .55) / h), ncol=5, fontsize=24, frameon=False)


MARKS = "山↑=高値切り上げ 山↓=高値切り下げ 谷↑=安値切り上げ 谷↓=安値切り下げ"
NOTE = "下の帯は、その時点で分かっていた形(山と谷は後から決まるので、帯の色は少し遅れて変わる)"


def month_range(tf, ym):
    t = pd.DatetimeIndex(B[tf]["start"]) + pd.Timedelta("7h")
    w = np.flatnonzero(t.strftime("%Y-%m") == ym)
    return int(w[0]), int(w[-1]) + 1


def declutter(fig):
    """push swing labels further from the dot until no two overlap."""
    fig.canvas.draw(); rd = fig.canvas.get_renderer(); moved = left = 0
    for ax in fig.axes:
        placed = []
        for t in ax.texts:
            if not t.get_text().startswith(("山", "谷")): continue
            sg = 1 if t.get_text().startswith("山") else -1
            for n in range(5):
                box = t.get_window_extent(rd).expanded(1.08, 1.0)
                if not any(box.overlaps(q) for q in placed): break
                x, y = t.get_position(); t.set_position((x, y + sg * 24)); moved += 1
            else:
                left += 1
            placed.append(t.get_window_extent(rd))
            if abs(t.get_position()[1]) > 9:
                ax.annotate("", xy=t.xy, xytext=t.get_position(), textcoords="offset points",
                            arrowprops=dict(arrowstyle="-", color="#777772", lw=1, shrinkA=0, shrinkB=5), zorder=3)
    if moved or left: print("labels moved", moved, "still overlapping", left)


def save(fig, name):
    declutter(fig)
    fig.savefig(OUT / name, dpi=100); plt.close(fig); print(name)


for c in CANDS:
    h = 13
    fig, ax = plt.subplots(figsize=(24, h))
    fig.subplots_adjust(left=.045, right=.99, top=1 - 3.9 / h, bottom=.06)
    head(fig, [(f"ドル円 日足 2022年2月〜2024年1月  {SIZE[c]}", 34), (RULE[c], 26), (MARKS, 24), (NOTE, 22)], h)
    panel(ax, "D", c, R["D", c], 0, len(B["D"]["c"]), "")
    save(fig, f"{c}_daily.png")

    h = 30
    fig, axs = plt.subplots(3, 1, figsize=(24, h))
    fig.subplots_adjust(left=.045, right=.99, top=1 - 5.5 / h, bottom=.03, hspace=.2)
    head(fig, [(f"ドル円 4時間足 3か月  {SIZE[c]}", 34), (RULE[c], 26), (MARKS, 24), (NOTE, 22), ("3か月は見る前に決めたもの:2022年6月・2023年3月・2023年8月", 22)], h)
    for ax, ym in zip(axs, ("2022-06", "2023-03", "2023-08")):
        a, z = month_range("H4", ym)
        panel(ax, "H4", c, R["H4", c], a, z, f"{ym[:4]}年{int(ym[5:])}月", 22)
    save(fig, f"{c}_h4_3months.png")

h = 30
fig, axs = plt.subplots(3, 1, figsize=(24, h))
fig.subplots_adjust(left=.045, right=.99, top=1 - 4.9 / h, bottom=.03, hspace=.2)
head(fig, [("どの大きさの山と谷が、あなたの見方に近いですか(A / B / C)", 40), ("同じ場面:ドル円 4時間足 2023年3月", 28), (MARKS, 24), (NOTE, 22)], h)
a, z = month_range("H4", "2023-03")
for ax, c in zip(axs, CANDS):
    panel(ax, "H4", c, R["H4", c], a, z, RULE[c].replace("の決まり", ""), 22)
save(fig, "compare_ABC_h4_202303.png")

keep = analyse(B["H4"], "A", keep=True)
diff = {ym: int((R["H4", "A"]["st"][slice(*month_range("H4", ym))] != keep["st"][slice(*month_range("H4", ym))]).sum())
        for ym in sorted(set((pd.DatetimeIndex(B["H4"]["start"]) + pd.Timedelta("7h")).strftime("%Y-%m")))}
ym = max(diff, key=diff.get)
print("bars where the two readings differ:", diff[ym], "->", ym)
a, z = month_range("H4", ym)
label = f"{ym[:4]}年{int(ym[5:])}月"
h = 22
fig, axs = plt.subplots(2, 1, figsize=(24, h))
fig.subplots_adjust(left=.045, right=.99, top=1 - 5.5 / h, bottom=.04, hspace=.22)
head(fig, [("山の高さが切り下がったが、前の谷はまだ割れていない時、どちらで見ますか", 36), (f"同じ場面:ドル円 4時間足 {label}(2年の中で、2つの見方がいちばん違う月。上の3か月はほぼ同じだったため)、大きさは A", 28), (MARKS, 24), (NOTE, 22),
           ("どちらも、前の谷(山)を終値で割ったら(超えたら)流れは終わり", 24)], h)
panel(axs[0], "H4", "A", R["H4", "A"], a, z, "ア:高値も安値もそろって切り上げ(切り下げ)ていなければ、すぐレンジ", 22)
panel(axs[1], "H4", "A", keep, a, z, "イ:前の谷(山)を終値で割るまで(超えるまで)、流れは続く", 22)
save(fig, f"compare_range_rule_h4_{ym.replace('-', '')}.png")
