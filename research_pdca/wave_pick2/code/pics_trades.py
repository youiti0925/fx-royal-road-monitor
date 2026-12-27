"""python -B pics_trades.py : small E1 trades inside 50-61.8 with the R2x wave, every N-th (../PREREG.md). EXPERIMENT."""
from part3 import *
from pics12 import OUT, plt, Patch, Line2D, draw_wave, candles

C, got, _ = ax.build("small")
B = bars(); W = compute(B); m, t, h1 = C.m, C.t, B["H1"]
tr = []
for x in got:
    if x["entry"] != "E1": continue
    g, pct, w = group(B["H4"], W["R2x"], m, x["u"]["sig"], x["u"]["side"])
    if g == ZONE: tr.append((x["u"], pct, w))
tr.sort(key=lambda z: z[0]["i"])
n = len(tr); N = n // 4
idx = list(range(n)) if n < 4 else [0, N, 2 * N, 3 * N]
print("zone trades", n, "N", N)
for q, k in enumerate(idx, 1):
    u, pct, w = tr[k]; s = u["sig"]; sg = u["side"]; up = sg > 0
    T = m["end"][s["i"]]
    end1 = int(np.searchsorted(h1["end"], T, side="right"))
    x0 = int(np.searchsorted(h1["start"], w["s_time"]))
    a = max(min(x0 - 24, end1 - 144), 0); n1 = end1 - a
    et = h1["start"][max(int(np.searchsorted(h1["start"], w["e_time"], side="right")) - 1, 0)]
    g = dict(side=w["side"], s=(None, w["S"]), e=(None, w["E"]), s_time=w["s_time"], e_time=et, size=w["size"])
    fig = plt.figure(figsize=(24, 30), dpi=100)
    tt = pd.Timestamp(t[u["i"]]) + JST
    fig.text(.5, .995, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=32, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .972, f"【実験】波の半分〜6割の所で入った取引　{q}/4（{n}回のうち{k+1}番目）", ha="center", va="top", fontsize=38, weight="bold")
    fig.text(.5, .951, f"小さい版　{'買い' if up else '売り'}　{tt:%Y年%m月%d日 %H:%M}（日本時間）　{'2つ目の底' if up else '2つ目の天井'}は波の {pct:.0f}% 戻り", ha="center", va="top", fontsize=34)
    fig.legend(handles=[Line2D([], [], color="#0044dd", lw=10, label="青い矢印＝測った波"), Patch(fc="#ffb000", alpha=.38, label="オレンジの帯＝半分〜6割戻した所")],
               loc="upper center", ncol=2, fontsize=32, frameon=False, bbox_to_anchor=(.5, .935))
    A = fig.add_axes([.06, .52, .88, .355])
    o, h, l, c = (h1[z][a:end1] for z in "ohlc")
    candles(A, o, h, l, c); draw_wave(A, B, g, a, n1)
    lo, hi = min(l.min(), w["S"], w["E"]), max(h.max(), w["S"], w["E"]); R = hi - lo
    A.set_ylim(lo - .07 * R, hi + .07 * R); A.set_xlim(-2, n1 + 14)
    A.plot(n1 - 1, u["entry"], "^" if up else "v", ms=30, color="#d00000", mec="white", mew=3, zorder=12)
    A.annotate("ここで入る", (n1 - 1, u["entry"]), xytext=(20, -50 if up else 50), textcoords="offset points", ha="center", fontsize=30, color="#d00000", zorder=13, bbox=dict(fc="white", ec="#d00000"))
    T1 = pd.DatetimeIndex(h1["start"][a:end1]) + JST
    ticks = np.linspace(0, n1 - 1, 7).astype(int)
    A.set_xticks(ticks, [f"{T1[i].month}/{T1[i].day}" for i in ticks]); A.tick_params(labelsize=26); A.grid(alpha=.22)
    A.set_title("上の絵：入る時までの1時間足", fontsize=30)
    bar = lambda mi: int(np.searchsorted(m["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a5 = max(min(s["i1"] - 15, ie - 40), 0); e5 = min(len(m["c"]), jx + max(30, int(.5 * (jx - ie))) + 1); n5 = e5 - a5
    o, h, l, c = (m[z][a5:e5] for z in "ohlc")
    A = fig.add_axes([.06, .09, .82, .37])
    candles(A, o, h, l, c)
    lo, hi = min(l.min(), u["stop"]), max(h.max(), u["stop"]); R = hi - lo
    A.set_ylim(lo - .1 * R, hi + .1 * R); A.set_xlim(-2, n5 + 2)
    xe, xx = ie - a5, jx - a5
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        z = st["known"] - a5 + .5; xs += [z, z]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    A.plot(xs, lv, color="#e06000", lw=5, zorder=6.5, label="階段の損切り線")
    A.axhline(u["stop"], color="#d00000", lw=3, ls="--", label=f"最初の損切り {u['stop']:.3f}")
    A.axhline(u["entry"], color="#1560d0", lw=2.5, ls=":", label=f"入った値段 {u['entry']:.3f}")
    for qq, p, lab in ((s["i1"], s["p1"], "1つ目"), (s["i2"], s["p2"], "2つ目")):
        A.plot(qq - a5, p, "o", ms=30, mfc="none", mec="black", mew=3, zorder=9)
        A.annotate(lab + ("の底" if up else "の天井"), (qq - a5, p), xytext=(0, -46 if up else 46), textcoords="offset points", ha="center", va="center", fontsize=26, zorder=15)
    A.plot(xe, u["entry"], "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    A.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12, label="×＝降りた所")
    A.legend(fontsize=26, loc="best")
    T5 = pd.DatetimeIndex(m["start"][a5:e5]) + JST
    ticks = np.linspace(0, n5 - 1, 6).astype(int)
    A.set_xticks(ticks, [f"{T5[i].month}/{T5[i].day} {T5[i]:%H:%M}" for i in ticks]); A.tick_params(labelsize=26); A.grid(alpha=.22)
    A.set_title(f"下の絵：5分足の取引（{'二つの底' if up else '二つの天井'}）", fontsize=30)
    res = f"取れた ＋{u['pips']:.1f} pips" if u["pips"] > 0 else f"負けた −{-u['pips']:.1f} pips"
    fig.text(.05, .048, f"結果：{res}（1万通貨で {u['pips']*100:+,.0f}円）", fontsize=36, weight="bold", color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.05, .018, "50%・61.8%は資料。波の選び方・入り方(E1)はAIの仮の決め方。所有者は未確認。", fontsize=28)
    fig.savefig(OUT / f"trade_{q}.png"); plt.close(fig)
    print(q, k + 1, str(tt), sg, round(pct, 1), round(u["pips"], 1), u["how"], "wave", round(w["S"], 2), str(pd.Timestamp(w["s_time"]) + JST), round(w["E"], 2), str(pd.Timestamp(w["e_time"]) + JST), "p2", s["p2"])
