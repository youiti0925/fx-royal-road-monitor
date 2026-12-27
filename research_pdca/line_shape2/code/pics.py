"""python -B pics.py : every LS-retest trade as an M15 close-up. EXPERIMENT."""
from ls2 import *
sys.path.insert(0, str(L0.ROOT / "research_pdca/line_turn/code"))
import pics as P0                                    # noqa: E402  (line_turn drawing helpers; runs nothing)
import matplotlib.pyplot as plt

OUT = L0.ROOT / "docs/research/round124"
W = W2(); b = W.B["M15"]; h4 = W.B["H4"]; t = W.t
JST, BC, HOW = P0.JST, P0.BC, P0.HOW
ends = [(0, len(t))]
T = {k: W.run(k, "M15", "all", 0, len(t)) for k in ("retest-mm", "retest-Q7")}
key = lambda u: u["sig"]["k"]
mm_, q7_ = ({key(u): u for u in T[k]} for k in ("retest-mm", "retest-Q7"))
keys = sorted(set(mm_) | set(q7_))
bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
for no, k in enumerate(keys, 1):
    u = mm_.get(k) or q7_[k]; s = u["sig"]; sg = u["side"]
    i1, i2, iN = s["i1"], s["i2"], s["iN"]; br = s["br"]; ie = bar(u["i"])
    jj = [bar(x[k]["j"]) for x in (mm_, q7_) if k in x]
    a = max(i1 - 50, 0)
    e = min(len(b["c"]), max(ie + 60, max(jj) + 15)); e = min(e, a + 320); e = max(e, ie + 40); n = e - a
    o, h, l, c = (b[q][a:e] for q in "ohlc")
    line = W.both_targets(s, u["entry"], u["i"])[1]
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.07, right=.98, top=.9, bottom=.14)
    P0.candles(ax, o, h, l, c)
    pts = [l.min(), h.max(), u["stop"], s["meas"]]
    lo_, hi_ = min(pts), max(pts)
    inside = line is not None and lo_ - .8 * (hi_ - lo_) <= line <= hi_ + .8 * (hi_ - lo_)
    if inside: lo_, hi_ = min(lo_, line), max(hi_, line)
    R = hi_ - lo_; ylo, yhi = lo_ - .16 * R, hi_ + .16 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)
    A, blo, bhi = s["A"], s["lo"], s["hi"]
    ax.fill_between([-2, n + 2], blo - .25 * A, bhi + .25 * A, color=BC[sg], alpha=.1, lw=0, zorder=1)
    for y in (blo, bhi): ax.axhline(y, color=BC[sg], lw=4, zorder=1.5)

    def note(x, y, text, col, fx, fy):
        ax.annotate(text, xy=(x, y), xycoords="data", xytext=(fx, fy), textcoords="axes fraction", fontsize=29, weight="bold",
                    color=col, ha="center", bbox=dict(fc="white", ec=col, alpha=.92), arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    up = sg > 0
    fy = lambda v: v if up else 1 - v                         # label heights, mirrored for sells
    word = "底" if up else "天井"
    for x, y in ((i1 - a, s["p1"]), (i2 - a, s["p2"])):
        ax.plot(x, y, "o", ms=28, mfc="none", mec="#7b1fa2", mew=5, zorder=9)
    note(i1 - a, s["p1"], f"①1つ目の{word}", "#7b1fa2", .12, fy(.035))
    note(i2 - a, s["p2"], f"②2つ目の{word}", "#7b1fa2", .34, fy(.035))
    neck = s["neck"]
    ax.plot([i1 - a, min(ie - a + 6, n)], [neck, neck], color="black", lw=4, zorder=8)
    ax.plot(iN - a, neck, "s", ms=18, color="black", zorder=8)
    note(iN - a, neck, "③首の線（ネックライン）", "black", .14, fy(.8))
    ax.plot(br - a, b["c"][br], "*", ms=32, color="#ffd400", mec="black", mew=2, zorder=10)
    note(br - a, b["c"][br], "④首の線を抜けた", "#8a6d00", .3, fy(.9))
    first, ub = s["first"], s["u"]
    ax.plot(first - a, (b["l"] if up else b["h"])[first], "D", ms=20, color="#ff2fa0", mec="black", zorder=10)
    note(first - a, (b["l"] if up else b["h"])[first], "⑤首の線まで戻った", "#c2005f", .5, fy(.2))
    ax.plot(ie - a, u["entry"], "^" if up else "v", ms=30, color=BC[sg], mec="black", mew=2, zorder=12)
    note(ie - a, u["entry"], f"⑥はね返った足の次で{'買う' if up else '売る'} {u['entry']:.2f}", BC[sg], .57, fy(.94))
    end_stop = min(max(max(jj), ie + 8) - a, n)
    ax.plot([i2 - a, end_stop], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=7)
    note((ie - a + end_stop) / 2, u["stop"], f"損切り {u['stop']:.2f}（{u['stopd']:.0f}pips）", "#d00000", .62, fy(.035))
    ax.plot([ie - a, n], [s["meas"]] * 2, color="#00796b", lw=4, ls="-.", zorder=7)
    note(n * .93, s["meas"], f"目標A 型の高さぶん {s['meas']:.2f}", "#00796b", .83, fy(.7))
    if inside:
        ax.plot([ie - a, n], [line] * 2, color="#0a9a3c", lw=5, ls=":", zorder=7)
        note(n * .8, line, f"目標B 先の線 {line:.2f}", "#067a2c", .64, fy(.84))
    else:
        txt = "目標B 先の線は無い（目標Aを使う）" if line is None else f"目標B 先の線 {line:.2f}\n（画面の{'上' if up else '下'}の外・{abs(line - u['entry']) / L0.PIP:.0f}pips先）"
        ax.text(.8, fy(.86), txt, transform=ax.transAxes, fontsize=29, weight="bold", color="#067a2c", ha="center", bbox=dict(fc="white", ec="#067a2c"))
    res = []
    for dct, mk, col, name, pos in ((mm_, "o", "#00796b", "A版", (.86, .42)), (q7_, "X", "#7a0000", "B版", (.86, .3))):
        if k not in dct: res.append(f"{name}は入らない"); continue
        v = dct[k]; j = bar(v["j"])
        res.append(f"{name} {v['pips']:+.0f}pips（{HOW[v['how']]}）")
        if a <= j < e:
            ax.plot(j - a, v["exit"], mk, ms=26, color=col, mec="black", mew=2, zorder=13)
            note(j - a, v["exit"], f"{name}の出口（{HOW[v['how']]}）", col, pos[0], fy(pos[1]))
        else:
            when = pd.Timestamp(t[v["j"]]) + JST
            ax.text(pos[0], fy(pos[1]), f"{name}の出口は画面の外\n（{when:%m/%d %H:%M} {HOW[v['how']]} {v['exit']:.2f}）", transform=ax.transAxes,
                    fontsize=29, weight="bold", color=col, ha="center", bbox=dict(fc="white", ec=col), zorder=20)
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 7).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=24); ax.grid(alpha=.22)
    P0.heads(fig, f"戻りで入る版 {no}/{len(keys)}　{'買い' if up else '売り'}　15分足　{tt[i1 - a]:%Y/%m/%d}【実験】", "　".join(res))
    fig.text(.012, .012, f"{'青' if up else '橙'}の太い線=待っていた線（{blo:.2f}〜{bhi:.2f}）　薄い色の幅=「線の近く」の範囲　紫の丸=2つの{word}　黒=首の線　★=抜けた足　ピンクのひし形=戻った足\n"
             "赤い破線=損切り　目標A(青緑の一点線)=首の線から型の高さぶん　目標B(緑の点線)=先にある反対側の線　時刻は日本時間", fontsize=23, va="bottom")
    fig.savefig(OUT / f"retest_{no}.png"); plt.close(fig)
    print(no, k, sg, str(pd.Timestamp(b["start"][i1]) + JST), res)
