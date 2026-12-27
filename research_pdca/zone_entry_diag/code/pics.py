"""python -B pics.py : two sheets (fast losers / runners), E2a zone (../PREREG.md). EXPERIMENT."""
from zd import *
from pics12 import plt, candles                        # drawing helpers only

OUT = ROOT / "docs/research/round145"


def sheet(lab, L, title, path):
    m = lab.m; n = len(L); N = n // 6
    pick = list(range(n)) if n < 6 else [k * N for k in range(6)]
    fig = plt.figure(figsize=(24, 33), dpi=100)
    fig.text(.5, .997, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .977, f"【実験】{title}（全{n}回から{N}回おきに6回）", ha="center", va="top", fontsize=46, weight="bold")
    fig.text(.5, .958, "5分足。黒丸＝1つ目と2つ目の点、紫＝首の線、青い三角＝入った所、黄色＝入ってからの12本（1時間）、×＝降りた所", ha="center", va="top", fontsize=28)
    for q, k in enumerate(pick):
        u = L[k]; s = u["sig"]; up = u["side"] > 0; je = u["je"]
        a = max(s["i1"] - 36, 0); e = min(je + 37, len(m["c"])); x = lambda i: i - a
        ax = fig.add_axes([.05 + .49 * (q % 2), .645 - .305 * (q // 2), .43, .245])
        o, h, l, c = (m[z][a:e] for z in "ohlc")
        ax.axvspan(x(je) - .5, x(je) + 11.5, color="#ffd84d", alpha=.38, zorder=0)
        candles(ax, o, h, l, c)
        ax.plot([x(s["iN"]), e - a], [u["neck"]] * 2, color="#7a1fb4", lw=4, zorder=5)
        R = h.max() - l.min()
        for i, p, lab_ in ((s["i1"], s["p1"], "1"), (s["i2"], s["p2"], "2")):
            ax.plot(x(i), p, "o", ms=26, mfc="none", mec="black", mew=3.5, zorder=9)
            ax.annotate(lab_, (x(i), p), xytext=(0, -38 if up else 38), textcoords="offset points", ha="center", va="center", fontsize=30, weight="bold")
        ax.plot(x(je), u["entry"], "^" if up else "v", ms=28, color="#1560d0", mec="white", mew=2, zorder=12)
        if u["jx"] < e: ax.plot(x(u["jx"]), u["exit"], "X", ms=24, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=11)
        ax.set_ylim(l.min() - .12 * R, h.max() + .12 * R); ax.set_xlim(-1, e - a + 1)
        T = pd.DatetimeIndex(m["start"][a:e]) + JST
        ticks = np.linspace(0, e - a - 1, 4).astype(int)
        ax.set_xticks(ticks, [f"{T[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=24); ax.grid(alpha=.22)
        ax.ticklabel_format(axis="y", useOffset=False)
        d = pd.Timestamp(lab.t[u["i"]]) + JST
        res = f"+{u['pips']:.0f}" if u["pips"] > 0 else f"−{-u['pips']:.1f}"
        out = "" if u["jx"] < e else "（降りたのは絵の外）"
        flags = [t for f, t in (("d1", "波が大足2本頼み"), ("d2", "先にもっと深く押していた")) if u[f]]
        ax.set_title(f"{d:%Y/%m/%d %H:%M}　{'買い' if up else '売り'}　結果 {res} pips\n{u['bars']*5}分後に降りた{out}\n"
                     f"波の{u['pct']:.0f}%戻り　首まで ATR×{u['dist']:.1f}　{'／'.join(flags) or '欠点の印なし'}", fontsize=25, color="#0a6a24" if u["pips"] > 0 else "#900000")
        print(path.name, k + 1, f"{d:%Y-%m-%d %H:%M}", up, round(float(u["pips"]), 1), u["bars"], {f: u[f] for f in ("d1", "d2", "S1", "S2", "S4", "S5", "S6", "S7")})
    fig.text(.05, .008, "波の選び方・降り方・印の決め方は AI の仮の決め方。所有者は未確認。王道の検証ではない。", fontsize=28)
    fig.savefig(path); plt.close(fig)


lab = Lab()
Z = lab.group("E2a zone")
sheet(lab, [u for u in Z if u["fast"]], "すぐ負けた6回", OUT / "losers.png")
sheet(lab, [u for u in Z if u["runner"]], "大きく伸びた6回（+20 pips以上）", OUT / "runners.png")
