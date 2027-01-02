"""python -B zs_pics.py : 8 zone trades of R3x E2a, every N-th (../PREREG.md). EXPERIMENT."""
from collections import Counter
from zs import *
from pics12 import plt, Patch, Line2D, draw_wave, candles   # drawing helpers only
OUT = ROOT / "docs/research/round142"


def reason(u):
    up = u["side"] > 0
    return {"neck": "首の線を割った" if up else "首の線の上に戻った", "stairs": "階段の線を割った" if up else "階段の線を上に抜けた",
            "stop": "遠い損切り(予備)に当たった", "end": "期間の終わり"}[u["how"]]


def picture(X, no, nth, total, u, path):
    m, t, h1 = X.m, X.t, X.B["H1"]; s = u["sig"]; sg = u["side"]; up = sg > 0; w = u["wave"]
    T = m["end"][s["i"]]
    end1 = int(np.searchsorted(h1["end"], T, side="right"))
    x0 = int(np.searchsorted(h1["start"], w["s_time"]))
    a = max(min(x0 - 24, end1 - 168), 0)                                       # >= 7 days of H1
    n1 = end1 - a
    et = h1["start"][max(int(np.searchsorted(h1["start"], w["e_time"], side="right")) - 1, 0)]
    g = dict(side=w["side"], s=(None, w["S"]), e=(None, w["E"]), s_time=w["s_time"], e_time=et, size=w["size"])
    tt = pd.Timestamp(t[u["i"]]) + JST
    fig = plt.figure(figsize=(24, 31), dpi=100)
    fig.text(.5, .996, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=32, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    kind = "押し目買い" if up else "戻り売り"
    fig.text(.5, .973, f"【実験】波の半分〜6割の所の{kind}　{nth}/8（全{total}回のうち{no}番目）", ha="center", va="top", fontsize=40, weight="bold")
    fig.text(.5, .953, f"{'買い' if up else '売り'}　{tt:%Y年%m月%d日 %H:%M}（日本時間）　{'2つ目の底' if up else '2つ目の天井'}は波の {u['pct']:.0f}% 戻り", ha="center", va="top", fontsize=34)
    fig.legend(handles=[Line2D([], [], color="#0044dd", lw=10, label="青い矢印＝測る波"), Patch(fc="#ffb000", alpha=.38, label="オレンジの帯＝半分〜6割戻した所")],
               loc="upper center", ncol=2, fontsize=32, frameon=False, bbox_to_anchor=(.5, .938))
    A = fig.add_axes([.06, .545, .88, .34])
    o, h, l, c = (h1[z][a:end1] for z in "ohlc")
    candles(A, o, h, l, c); draw_wave(A, X.B, g, a, n1)
    lo, hi = min(l.min(), w["S"], w["E"]), max(h.max(), w["S"], w["E"]); R = hi - lo
    A.set_ylim(lo - .09 * R, hi + .09 * R); A.set_xlim(-2, n1 + 16)
    A.plot(n1 - .5, u["entry"], "^" if up else "v", ms=30, color="#d00000", mec="white", mew=3, zorder=12)
    A.annotate("ここで入る", (n1 - .5, u["entry"]), xytext=(10, -70 if up else 70), textcoords="offset points", ha="center", fontsize=30, color="#d00000", zorder=13,
               bbox=dict(fc="white", ec="#d00000"), arrowprops=dict(arrowstyle="->", color="#d00000", lw=2))
    T1 = pd.DatetimeIndex(h1["start"][a:end1]) + JST
    ticks = np.linspace(0, n1 - 1, 7).astype(int)
    A.set_xticks(ticks, [f"{T1[i].month}/{T1[i].day}" for i in ticks]); A.tick_params(labelsize=26); A.grid(alpha=.22)
    A.set_title("上の絵：入る時までの1時間足", fontsize=30)

    bar = lambda mi: int(np.searchsorted(m["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a5 = max(min(s["i1"] - 15, ie - 40), 0); e5 = min(len(m["c"]), jx + max(24, int(.5 * (jx - ie))) + 1); n5 = e5 - a5
    o, h, l, c = (m[z][a5:e5] for z in "ohlc")
    A = fig.add_axes([.06, .125, .73, .365])
    candles(A, o, h, l, c)
    lo, hi = min(l.min(), u["stop"]), max(h.max(), u["stop"]); R = hi - lo
    A.set_ylim(lo - .14 * R, hi + .14 * R); A.set_xlim(-2, n5 + 2)
    xe, xx = ie - a5, jx - a5
    neck, entry, risk = u["neck"], u["entry"], u["nd"] + .5
    A.plot([s["iN"] - a5, xx], [neck] * 2, color="#7a1fb4", lw=6, zorder=7)
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        z = st["known"] - a5 + .5; xs += [z, z]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    A.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    A.plot([xe, n5 + 2], [u["stop"]] * 2, color="#d00000", lw=2.5, ls="--", zorder=5)
    A.plot([xe, n5 + 2], [entry] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    for q, p, lab, ha in ((s["i1"], s["p1"], "1つ目", "right"), (s["i2"], s["p2"], "2つ目", "left")):
        A.plot(q - a5, p, "o", ms=30, mfc="none", mec="black", mew=3, zorder=9)
        A.annotate(lab + ("の底" if up else "の天井"), (q - a5, p), xytext=(12 if ha == "right" else -12, -48 if up else 48), textcoords="offset points", ha=ha, va="center", fontsize=26, zorder=15)
    A.plot(xe, entry, "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    A.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    items = [(neck, f"首の線\n負けたら −{risk:.0f} pips", "#7a1fb4"), (entry, f"入った値段\n{entry:.3f}", "#1560d0"), (u["stop"], f"遠い損切り(予備)\n{u['stop']:.3f}", "#d00000")]
    if u["steps"]: items.append((lv[-1], f"階段の線\n{lv[-1]:.3f}", "#e06000"))
    items.sort(key=lambda z: z[0])
    gap = .11 * R; ys = []
    for y, _, _ in items: ys.append(y if not ys else max(y, ys[-1] + gap))
    shift = np.mean(ys) - np.mean([z[0] for z in items]); ys = [y - shift for y in ys]
    for (y, text, col), yy in zip(items, ys):
        A.annotate(text, (n5 + 2, y), xytext=(n5 + 2 + .03 * n5, yy), fontsize=28, weight="bold", color=col, va="center", annotation_clip=False,
                   arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    top, low = hi + .08 * R, lo - .08 * R
    A.annotate("入る", (xe, entry), xytext=(xe, top if up else low), ha="center", va="center", fontsize=32, weight="bold", color="#1560d0",
               bbox=dict(fc="white", ec="#1560d0", lw=3), arrowprops=dict(arrowstyle="->", color="#1560d0", lw=2.5), zorder=20)
    A.annotate("降りる：" + reason(u), (xx, u["exit"]), xytext=(min(max(xx + .14 * n5, .22 * n5), .8 * n5), low if up else top), ha="center", va="center", fontsize=32, weight="bold",
               bbox=dict(fc="white", ec="black", lw=3), arrowprops=dict(arrowstyle="->", color="black", lw=2.5), zorder=20)
    T5 = pd.DatetimeIndex(m["start"][a5:e5]) + JST
    ticks = np.linspace(0, n5 - 1, 6).astype(int)
    A.set_xticks(ticks, [f"{T5[i].month}/{T5[i].day} {T5[i]:%H:%M}" for i in ticks]); A.tick_params(labelsize=26); A.grid(alpha=.22)
    A.set_title(f"下の絵：5分足（{'二つの底' if up else '二つの天井'}と首の線）", fontsize=30)
    res = f"取れた ＋{u['pips']:.1f}" if u["pips"] > 0 else f"負けた −{-u['pips']:.1f}"
    fig.text(.04, .082, f"負けたら −{risk:.0f} pips のつもり　→　結果：{res} pips（1万通貨で {u['pips']*100:+,.0f}円）", fontsize=38, weight="bold", color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.04, .057, f"降りた理由：{reason(u)}", fontsize=32)
    fig.text(.04, .014, "紫＝首の線。足の終わりがこの線の逆側なら次の足で降りる。橙＝階段の損切り線。右側の足は降りた後の動き。\n"
                        "50%・61.8%は資料。波の選び方・降り方はAIの仮の決め方。所有者は未確認。", fontsize=26, linespacing=1.6)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt), sg, "pct", round(u["pct"]), "pips", round(u["pips"], 1), "nd", round(u["nd"], 1), u["how"], "wave",
          round(w["S"], 2), str(pd.Timestamp(w["s_time"]) + JST)[:16], round(w["E"], 2), str(pd.Timestamp(w["e_time"]) + JST)[:16], "withband", u["withband"])


def main():
    X = Env()
    sigs = sorted(detect(X.m, "E2a"), key=lambda s: s["end"])
    tr = sorted([u for u in X.take("R3x", "E2a", sigs, Counter()) if u["band"] == ZONE], key=lambda u: u["i"])
    n = len(tr); N = n // 8
    print("zone trades", n, "N", N)
    top = sorted(tr, key=lambda u: -u["pips"])[:5]
    for u in top: print("top5", str(pd.Timestamp(X.t[u["i"]]) + JST)[:16], u["side"], round(u["pips"], 1), u["how"], "hours", round((X.t[u["j"]] - X.t[u["i"]]) / np.timedelta64(1, "h"), 1))
    idx = range(n) if n < 8 else range(0, 8 * N, N)
    for q, k in enumerate(idx, 1):
        picture(X, k + 1, q, n, tr[k], OUT / f"zone_{q}.png")


if __name__ == "__main__":
    main()
