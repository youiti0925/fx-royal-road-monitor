"""python -B pics.py : 13 pictures (../PREREG.md). EXPERIMENT."""
from lab import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round138"
JST = pd.Timedelta("9h")
COL = {UP: "#8fdc9a", DOWN: "#ff9d9d", BUP: "#ffe45c", BDN: "#ffe45c", NONE: "#ffffff"}
SHORT = {UP: "上向き", DOWN: "下向き", BUP: "変わり\nかけ↑", BDN: "変わり\nかけ↓", NONE: "どちら\nでもない"}
MONTHS = ("2022-04", "2022-08", "2022-12", "2023-04", "2023-08", "2023-12")
SW = {"2ATR": "山と谷＝値が「ふだんの値幅の2倍」戻ったら決まる", "5-5": "山と谷＝4時間足の左右5本より高い（低い）所"}


def message(e, before):
    o, n = e["old"], e["new"]
    if o in (UP, DOWN) and before != o:        # the swings said up/down but the level was already broken
        return "もう実体で超えている\n→ 下向きにしない" if o == DOWN else "もう実体で割っている\n→ 上向きにしない"
    if o == DOWN: return "ここを実体で超えた\n→ 下向き終わり"
    if o == UP: return "ここを実体で割った\n→ 上向き終わり"
    return "ここを実体で超えた\n→ 上へ変わりかけ" if n == BUP else "ここを実体で割った\n→ 下へ変わりかけ"


def panel(ax, B, R, lab, a, b, font, entry=None):
    h1, h4 = B["H1"], B["H4"]; S, ev, P = R
    o, h, l, c = (h1[k][a:b] for k in "ohlc"); n = b - a
    st = at_ends(B, "H4", S[lab], h1["end"][a:b])
    lo, hi = l.min(), h.max(); rg = hi - lo
    ax.set_ylim(lo - .17 * rg, hi + .30 * rg); ax.set_xlim(-4, n + 3)
    j = 0
    for i in range(1, n + 1):
        if i == n or st[i] != st[j]:
            ax.axvspan(j - .5, i - .5, color=COL[int(st[j])], alpha=.55, lw=0, zorder=0)
            if i - j >= (7 if font > 24 else 14):
                ax.text((j + i - 1) / 2, hi + .29 * rg, SHORT[int(st[j])], ha="center", va="top", fontsize=font - 2, zorder=4)
            j = i
    k = np.arange(n); up = c >= o
    ax.vlines(k, l, h, color="#222", lw=1.6, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .006)[up], .72, o[up], color="white", edgecolor="#222", lw=1, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .72, c[~up], color="#333", edgecolor="#222", lw=1, zorder=3)

    def pos(q, typ):
        x = int(np.searchsorted(h1["start"], h4["start"][q])); y = int(np.searchsorted(h1["start"], h4["end"][q]))
        v = h1["h" if typ == "H" else "l"][x:y]
        return x + int(np.argmax(v) if typ == "H" else np.argmin(v)) - a
    for typ, q, price, known in P:
        x = pos(q, typ)
        if 0 <= x < n:
            top = typ == "H"
            ax.plot(x, price + (.025 if top else -.025) * rg, "v" if top else "^", ms=22, color="#7a007a", mec="white", zorder=7)
            ax.annotate(f"{'山' if top else '谷'} {price:.2f}", (x, price), xytext=(0, 34 if top else -34), textcoords="offset points",
                        ha="left" if x < .04 * n else "right" if x > .96 * n else "center", va="center", fontsize=font - 4, color="#7a007a", zorder=8)
    said = []
    if lab != "L0":
        for e in ev[lab]:
            x = int(np.searchsorted(h1["end"], h4["end"][e["bar"]], side="right")) - 1 - a
            if not 0 <= x < n: continue
            top = e["new"] == BUP; x0 = pos(e["sw"], "H" if top else "L")
            ax.plot([max(x0, -1), x], [e["price"]] * 2, color="#0033cc", lw=4, ls="--", zorder=6)
            ax.plot(x, h4["c"][e["bar"]], "o", ms=24, mfc="none", mec="#0033cc", mew=4, zorder=9)
            text = message(e, int(S[lab][e["bar"] - 1]))
            when = pd.Timestamp(h1["start"][a + max(x0, 0)]) + JST
            if x0 < 0:
                q = pd.Timestamp(h4["start"][e["sw"]]) + JST
                text += f"\n（線は{q.month}/{q.day}の{'山' if top else '谷'} {e['price']:.2f}）"
            tx = min(max(x, .14 * n), .86 * n)
            level = sum(abs(tx - t) < .27 * n for t, u in said if u == top); said.append((tx, top))
            ty = hi + (.15 - .12 * level) * rg if top else lo - (.09 - .12 * level) * rg
            ax.annotate(text, (x, h4["c"][e["bar"]]), xytext=(tx, ty), fontsize=font - 2, color="#0033cc", ha="center", va="center", zorder=11,
                        bbox=dict(fc="white", ec="#0033cc", lw=2), arrowprops=dict(arrowstyle="->", color="#0033cc", lw=2.5))
    if entry is not None:
        x = int(np.searchsorted(h1["start"], entry[0], side="right")) - 1 - a
        ax.plot(x, entry[1], "v", ms=28, color="#1560d0", mec="white", mew=2, zorder=10)
        ax.annotate("ここで売った 13:35（前の絵の取引）\nこの4時間足が閉じる14:00より前\n→ その時はまだ「下向き」", (x, entry[1]), xytext=(-260, 75), textcoords="offset points", fontsize=font - 3, color="#1560d0", ha="center", zorder=11)
    T = pd.DatetimeIndex(h1["start"][a:b]) + JST
    days = [i for i in range(n) if i == 0 or T[i].date() != T[i - 1].date()]
    days = [d for d in days if T[d].dayofweek < 5]
    ax.set_xticks(days, [f"{T[d].month}/{T[d].day}" for d in days]); ax.tick_params(labelsize=font); ax.grid(axis="y", alpha=.25)


def frame(fig, title, sub):
    fig.text(.5, .992, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .952, title, ha="center", va="top", fontsize=40, weight="bold")
    fig.text(.5, .910, sub, ha="center", va="top", fontsize=25)
    hs = [Patch(fc=COL[UP], alpha=.55, label="緑＝上向き"), Patch(fc=COL[DOWN], alpha=.55, label="赤＝下向き"),
          Patch(fc=COL[BUP], alpha=.55, label="黄＝向きが変わりかけ"), Patch(fc="white", ec="#888", label="白＝どちらでもない"),
          Line2D([], [], color="#0033cc", lw=4, ls="--", label="超えた（割った）山・谷の線")]
    fig.legend(handles=hs, loc="lower center", ncol=5, fontsize=25, frameon=False, bbox_to_anchor=(.5, .062), handlelength=1.6, columnspacing=1.2)
    fig.text(.5, .056, "山・谷の印は後から分かるもの。色は、その時までに分かった事だけで塗っています。超えた・割ったは4時間足の終値（ひげは数えない）。\n"
                       "1本＝1時間足。日本時間。決め方はAIの仮（所有者の確認前）。", ha="center", va="top", fontsize=23, linespacing=1.5)


def span(B, start, end):
    s = B["H1"]["start"]
    return int(np.searchsorted(s, np.datetime64(start - JST, "ns"))), int(np.searchsorted(s, np.datetime64(end - JST, "ns")))


def main():
    B = load_bars(("H4", "H1"))
    for v in B.values(): assert v["end"][-1] <= np.datetime64("2024-02-01T00:00", "ns")
    R = compute(B)
    for z, tag in (("2ATR", "atr"), ("5-5", "c55")):
        for no, month in enumerate(MONTHS, 1):
            d0 = pd.Timestamp(month + "-01"); d0 += pd.Timedelta(days=(7 - d0.dayofweek) % 7)
            a, b = span(B, d0, d0 + pd.Timedelta("14D")); d1 = d0 + pd.Timedelta("13D")
            fig = plt.figure(figsize=(24, 17), dpi=100)
            frame(fig, f"【実験】大きい向き（4時間足）　{d0.year}年{d0.month}月{d0.day}日～{d1.month}月{d1.day}日　{'A' if tag == 'atr' else 'B'}-{no}", SW[z])
            ax = fig.add_axes([.05, .14, .93, .725])
            panel(ax, B, R[("H4", z)], "L1", a, b, 27)
            fig.savefig(OUT / f"dir_{tag}_{no}.png"); plt.close(fig)
            e = [x for x in R[("H4", z)][1]["L1"] if B["H1"]["start"][a] < B["H4"]["end"][x["bar"]] <= B["H1"]["end"][b - 1]]
            print(tag, no, d0.date(), d1.date(), "bars", b - a, "breaks", len(e))
    a, b = span(B, pd.Timestamp("2023-07-20"), pd.Timestamp("2023-08-01"))
    entry = (np.datetime64(pd.Timestamp("2023-07-31 13:35") - JST, "ns"), 141.805)
    fig = plt.figure(figsize=(24, 17), dpi=100)
    frame(fig, "【実験】同じ場所を2つの決め方で　2023年7月20日～31日　（4時間足）", SW["2ATR"])
    for x, lab, name in ((.04, "L0", "前の決め方：山2つと谷2つの並びだけ"), (.53, "L1", "直した決め方：実体で超えたら終わり")):
        ax = fig.add_axes([x, .14, .45, .70])
        panel(ax, B, R[("H4", "2ATR")], lab, a, b, 22, entry)
        ax.set_title(name, fontsize=32, weight="bold", pad=12)
    fig.savefig(OUT / "dir_compare_20230720.png"); plt.close(fig)


if __name__ == "__main__":
    main()
