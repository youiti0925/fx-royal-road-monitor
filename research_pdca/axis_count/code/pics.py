"""python -B pics.py : 3 trades with all of A, C, dir and 3 with none (../PREREG.md). EXPERIMENT."""
from ax import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round139"
JST = pd.Timedelta("9h")
WORD = {1: "上向き", -1: "下向き", 2: "上に抜けた直後（向き未定）", -2: "下に抜けた直後（向き未定）", 0: "どちらでもない"}


def picture(C, x, group, no, total, nth, path):
    u, L, size = x["u"], x["lab"], x["size"]
    m, t = C.m, C.t; s = u["sig"]; sg = u["side"]; up = sg > 0
    h1, h4, line = C.D.b["H1"], C.D.b["H4"], C.W.B["H4"]
    T = m["end"][s["i"]]
    end1 = int(np.searchsorted(h1["end"], T, side="right"))
    at = lambda time: max(int(np.searchsorted(h1["start"], time, side="right")) - 1, 0)

    def pos(i4, typ):
        a_ = int(np.searchsorted(h1["start"], h4["start"][i4])); b_ = int(np.searchsorted(h1["start"], h4["end"][i4]))
        v = h1["h" if typ == "H" else "l"][a_:b_]
        return a_ + int(np.argmax(v) if typ == "H" else np.argmin(v))
    leg = L["leg"]
    if leg:
        p_start, p_end = pos(leg[0][0], "L" if up else "H"), pos(leg[1][0], "H" if up else "L")
    r1 = at(line["start"][L["flip_r"]]) if L["C"] else None
    first = min(([p_start] if leg else []) + ([r1 - 40] if r1 is not None else []) + [end1 - 120])
    a = max(min(first - 24, end1 - 144), 0); n = end1 - a

    fig = plt.figure(figsize=(24, 32), dpi=100)
    fig.text(.5, .996, P0.BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    tt = pd.Timestamp(t[u["i"]]) + JST
    fig.text(.5, .977, f"【実験】{group}　{no}/3（{total}回のうち{nth}番目）", ha="center", va="top", fontsize=38, weight="bold")
    fig.text(.5, .958, f"{'小さい版' if size == 'small' else '大きい波'}　{'買い' if up else '売り'}　{tt:%Y年%m月%d日 %H:%M}（日本時間）", ha="center", va="top", fontsize=34)
    mark = lambda v: "○ ある" if v else "× ない"
    agree = "取引と同じ向き" if L["D"] else "取引と同じ向きではない"
    pct = "測れない" if np.isnan(L["pct"]) else f"{L['pct']:.0f}% 戻り"
    fig.text(.06, .934, f"① 戻りが50〜61.8%の中：{mark(L['A'])}（{pct}）", fontsize=32, va="center")
    fig.text(.06, .917, f"② {'天井が床' if up else '床が天井'}に変わった線：{mark(L['C'])}", fontsize=32, va="center")
    fig.text(.06, .900, f"③ 4時間の向き：「{WORD[L['l1']]}」＝{agree}　{mark(L['D'])}", fontsize=32, va="center")

    ax = fig.add_axes([.06, .53, .79, .33])
    o, h, l, c = (h1[k][a:end1] for k in "ohlc")
    P0.candles(ax, o, h, l, c, lw=1.6 if n < 250 else 1.0)
    lo, hi = min(l.min(), s["lo"]), max(h.max(), s["hi"])
    right = n + max(6, int(.02 * n))
    if leg:
        y0, y1 = leg[0][1], leg[1][1]
        lv50, lv62 = y1 - (y1 - y0) * .5, y1 - (y1 - y0) * .618
        x0, x1 = p_start - a, p_end - a
        ax.plot([x0, x1], [y0, y1], color="#8b008b", lw=6, zorder=7)
        ax.plot([x0, x1], [y0, y1], "o", ms=26, mfc="none", mec="#8b008b", mew=4, zorder=8)
        for xx, yy, lab, top in ((x0, y0, "波の始まり", not up), (x1, y1, "波の終わり", up)):
            ax.annotate(f"{lab} {yy:.2f}", (xx, yy), xytext=(0, 40 if top else -40), textcoords="offset points", ha="center", va="center", fontsize=28, color="#8b008b", weight="bold", zorder=15, bbox=dict(fc="white", ec="#8b008b", alpha=.9))
        ax.fill_between([x1, right], min(lv50, lv62), max(lv50, lv62), color="#d4a000", alpha=.35, lw=0, zorder=1)
        for v, lab in ((lv50, "50%"), (lv62, "61.8%")):
            ax.plot([x1, right], [v, v], color="#a07000", lw=2.5, zorder=4)
            ax.text(right + .005 * n, v, lab, fontsize=28, color="#a07000", va="center", weight="bold")
        lo, hi = min(lo, y0, y1, lv62), max(hi, y0, y1, lv62)
    R = hi - lo
    ax.set_ylim(lo - .13 * R, hi + .13 * R); ax.set_xlim(-2, right + .09 * n)
    col = "#1560d0" if up else "#f07800"
    ax.axhspan(s["lo"], max(s["hi"], s["lo"] + .006 * R), color=col, alpha=.4, lw=0, zorder=1.5)
    text = ("前は天井 → 今は床" if up else "前は床 → 今は天井") if L["C"] else "待っていた線"
    ax.text(n * .02, s["lo"] if up else s["hi"], text, fontsize=34, color=col, weight="bold", va="top" if up else "bottom", zorder=15, bbox=dict(fc="white", ec=col, alpha=.9))
    if r1 is not None:
        ax.annotate(f"ここまで線の{'下' if up else '上'}にいた", (r1 - a, line["c"][L["flip_r"]]), xytext=(0, -130 if up else 130), textcoords="offset points", ha="center", fontsize=26, color=col, zorder=15, arrowprops=dict(arrowstyle="->", color=col, lw=3), bbox=dict(fc="white", ec=col, alpha=.9))
    ax.plot(n - 1, u["entry"], "^" if up else "v", ms=34, color="#1560d0", mec="white", mew=2, zorder=12)
    T1 = pd.DatetimeIndex(h1["start"][a:end1]) + JST
    ticks = np.linspace(0, n - 1, 7).astype(int)
    ax.set_xticks(ticks, [f"{T1[i].month}/{T1[i].day}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    ax.set_title(f"上の絵：入る時までの1時間足。紫＝測った4時間の波。黄色＝50〜61.8%戻りの場所", fontsize=30)

    bar = lambda mi: int(np.searchsorted(m["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a5 = max(min(s["i1"] - 15, ie - 40), 0); e5 = min(len(m["c"]), jx + max(30, int(.5 * (jx - ie))) + 1); n5 = e5 - a5
    o, h, l, c = (m[k][a5:e5] for k in "ohlc")
    ax = fig.add_axes([.06, .09, .74, .37])
    P0.candles(ax, o, h, l, c, lw=1.8 if n5 < 200 else 1.0)
    lo, hi = min(l.min(), u["stop"], s["lo"]), max(h.max(), u["stop"], s["hi"]); R = hi - lo
    ax.set_ylim(lo - .12 * R, hi + .12 * R); ax.set_xlim(-2, n5 + 2)
    xe, xx = ie - a5, jx - a5
    ax.axhspan(s["lo"], max(s["hi"], s["lo"] + .004 * R), color=col, alpha=.3, lw=0, zorder=1)
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        q = st["known"] - a5 + .5; xs += [q, q]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    ax.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    ax.plot([xe, n5 + 2], [u["stop"]] * 2, color="#d00000", lw=3, ls="--", zorder=5)
    ax.plot([xe, n5 + 2], [u["entry"]] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    for q, p, lab in ((s["i1"], s["p1"], "1つ目"), (s["i2"], s["p2"], "2つ目")):
        ax.plot(q - a5, p, "o", ms=30, mfc="none", mec="black", mew=3, zorder=9)
        ax.annotate(lab + ("の底" if up else "の天井"), (q - a5, p), xytext=(0, -48 if up else 48), textcoords="offset points", ha="center", va="center", fontsize=26, zorder=15)
    ax.plot(xe, u["entry"], "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    items = [(u["entry"], f"入った値段\n{u['entry']:.3f}", "#1560d0"), (u["stop"], f"最初の損切り\n{u['stop']:.3f}", "#d00000")]
    if u["steps"]: items.append((lv[-1], f"階段の線\n{lv[-1]:.3f}", "#e06000"))
    items.sort(key=lambda z: z[0]); gap = .11 * R; ys = []
    for y, _, _ in items: ys.append(y if not ys else max(y, ys[-1] + gap))
    shift = np.mean(ys) - np.mean([z[0] for z in items]); ys = [y - shift for y in ys]
    for (y, text, cc), yy in zip(items, ys):
        ax.annotate(text, (n5 + 2, y), xytext=(n5 + 2 + .03 * n5, yy), fontsize=28, weight="bold", color=cc, va="center", annotation_clip=False, arrowprops=dict(arrowstyle="-", color=cc, lw=2), bbox=dict(fc="white", ec=cc))
    T5 = pd.DatetimeIndex(m["start"][a5:e5]) + JST
    ticks = np.linspace(0, n5 - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{T5[i].month}/{T5[i].day} {T5[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    ax.set_title(f"下の絵：{'5分足' if size == 'small' else '15分足（大きい波の形を見る足）'}の取引。{'二つの底' if up else '二つの天井'}。×＝降りた所", fontsize=30)
    how = {"stairs": "階段の線を越えた", "stop": "損切りに当たった", "end": "期間の終わり", "neck": "首の線を割った"}[u["how"]]
    res = f"取れた ＋{u['pips']:.1f} pips" if u["pips"] > 0 else f"負けた −{-u['pips']:.1f} pips"
    fig.text(.05, .048, f"結果：{res}（1万通貨で {u['pips'] * 100:+,.0f}円）　降りた理由：{how}", fontsize=36, weight="bold", color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.05, .018, "50%・61.8%は資料。波の選び方・線が変わった判定（20本）はAIの仮の決め方。所有者は未確認。", fontsize=28)
    fig.savefig(path); plt.close(fig)
    print(path.name, size, x["entry"], str(tt), sg, "pips", round(u["pips"], 1), "A", L["A"], "C", L["C"], "D", L["D"], "pct", L["pct"],
          "leg", None if not leg else [(str(pd.Timestamp(h4["start"][i]) + JST), p) for i, p in leg], "band", s["lo"], s["hi"], "p2", s["p2"], u["how"], flush=True)


def main():
    pool, ctx = {}, {}
    for size in ("big", "small"):                 # small last: watch_lines globals are not used when drawing
        ctx[size], got, _ = build(size)
        for x in got:                             # got is in entry order E1, E2a, E2
            pool.setdefault((size, x["u"]["sig"]["i"], x["u"]["side"]), x)
    for want, tag, group in ((3, "three", "根拠が3つそろった取引"), (0, "zero", "根拠が0の取引")):
        tr = sorted([x for x in pool.values() if x["lab"]["n3"] == want], key=lambda x: (ctx[x["size"]].t[x["u"]["i"]], x["size"]))
        n = len(tr); N = n // 3
        idx = list(range(n)) if n < 3 else [0, N, 2 * N]
        print(tag, "pool", n, "N", N, flush=True)
        for q, k in enumerate(idx):
            x = tr[k]
            picture(ctx[x["size"]], x, group, q + 1, n, k + 1, OUT / f"axis_{tag}_{q + 1}.png")


if __name__ == "__main__":
    main()
