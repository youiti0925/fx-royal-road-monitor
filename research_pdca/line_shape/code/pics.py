"""python -B pics.py : 10 H4 strips + close-ups. EXPERIMENT."""
from ls import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                    # noqa: E402  (line_turn drawing helpers; runs nothing)
import matplotlib.pyplot as plt
P0.ROOT = ROOT
OUT = ROOT / "docs/research/round123"
JST, BC, HOW, candles = P0.JST, P0.BC, P0.HOW, P0.candles
_heads = P0.heads


def strip_heads(fig, a, b=None):
    put = fig.text
    fig.text = lambda x, y, s, **k: put(x, y, s.replace("（先の帯がある時だけ）", "（型の高さぶんと先の帯の近い方）"), **k)
    head = a.split("　横線")[0]
    _heads(fig, head + "　横線の帯で二番底・二番天井が首の線を抜けたら入る【実験】")


def zoom(W, u, v, tf, tag, path):
    b = W.B[tf]; h4 = W.B["H4"]; s = u["sig"]; sg = u["side"]
    bar = lambda mi: int(np.searchsorted(b["start"], W.t[mi], side="right") - 1)
    ie, jh, jt = bar(u["i"]), bar(u["j"]), bar(v["j"])
    i1, i2, iN = s["i1"], s["i2"], s["iN"]
    lead = 90
    a = max(i1 - lead, 0)
    e = min(len(b["c"]), max(ie + 70, jh + 20)); e = min(e, max(a + 260, ie + 50)); n = e - a
    o, h, l, c = (b[q][a:e] for q in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.06, right=.99, top=.905, bottom=.12)
    candles(ax, o, h, l, c)
    low, neck, meas = (min(s["p1"], s["p2"]) if sg > 0 else max(s["p1"], s["p2"])), s["neck"], s["meas"]
    tg = v["target"]
    pts = [l.min(), h.max(), u["stop"], meas] + ([tg] if np.isfinite(tg) and abs(tg - u["entry"]) < 1.5 else [])
    R = max(pts) - min(pts); ylo, yhi = min(pts) - .13 * R, max(pts) + .13 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)
    closed = np.searchsorted(h4["end"], b["start"][a:e], side="right")
    for x, k in enumerate(closed):
        for _, lo, hi, g in W.S4[k]:
            if (lo, hi) != (s["lo"], s["hi"]):
                ax.plot([x - .5, x + .5], [lo, lo], color=BC[g], lw=2, alpha=.3); ax.plot([x - .5, x + .5], [hi, hi], color=BC[g], lw=2, alpha=.3)
    A, blo, bhi = s["A"], s["lo"], s["hi"]
    ax.fill_between([-2, n + 2], blo - .25 * A, bhi + .25 * A, color=BC[sg], alpha=.1, lw=0, zorder=1)
    for y in (blo, bhi): ax.axhline(y, color=BC[sg], lw=5, zorder=1.5)

    def note(x, y, text, col, dx, dy):
        ax.annotate(text, xy=(x, y), xytext=(min(max(x + dx * n, .13 * n), .85 * n), min(max(y + dy * R, ylo + .04 * R), yhi - .04 * R)),
                    fontsize=30, weight="bold", color=col, ha="center", bbox=dict(fc="white", ec=col),
                    arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    word = "底" if sg > 0 else "天井"
    y1, y2 = s["p1"], s["p2"]
    for x, y in ((i1 - a, y1), (i2 - a, y2)):
        ax.plot(x, y, "o", ms=30, mfc="none", mec="#7b1fa2", mew=5, zorder=9)
    note(i1 - a, y1, f"①1つ目の{word}", "#7b1fa2", -.12, -.09 * sg)
    note(i2 - a, y2, f"②2つ目の{word}", "#7b1fa2", .03, -.14 * sg)
    ax.plot([i1 - a, s["br"] - a + 1], [neck, neck], color="black", lw=5, zorder=8)
    ax.plot(iN - a, neck, "s", ms=20, color="black", zorder=8)
    note(iN - a, neck, "③首の線（ネックライン）", "black", -.17, .09 * sg)
    ax.plot(s["br"] - a, c[s["br"] - a], "*", ms=32, color="#ffd400", mec="black", mew=2, zorder=10)
    ax.plot(ie - a, u["entry"], "^" if sg > 0 else "v", ms=30, color=BC[sg], mec="black", mew=2, zorder=11)
    note(ie - a, u["entry"], f"④抜けて次の足も進んだので{'買う' if sg > 0 else '売る'}", BC[sg], -.2, .2 * sg)
    q = min(max(jh, ie + 6) - a, n)
    ax.plot([i1 - a, q], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=7)
    note((ie - a + q) / 2, u["stop"], f"損切り（{u['stopd']:.0f}pips{'下' if sg > 0 else '上'}）", "#d00000", .14, -.07 * sg)
    ax.plot([ie - a, n], [meas] * 2, color="#00796b", lw=3, ls="-.", zorder=7)
    note(n * .72, meas, f"型の高さぶん {meas:.2f}", "#00796b", 0, .06 * sg)
    if np.isfinite(tg) and ylo < tg < yhi and abs(tg - meas) > 1e-6:
        ax.plot([ie - a, n], [tg] * 2, color="#0a9a3c", lw=4, ls=":", zorder=7)
        note(n * .9, tg, f"利確版の目標（先の帯）{tg:.2f}", "#0a9a3c", -.03, -.06 * sg)
    for d, mk, col, name, j, dy in ((u, "X", "#7a0000", "持ち", jh, -.14), (v, "o", "#0a9a3c", "利確版", jt, .12)):
        if a <= j < e and d["how"] != "end":
            ax.plot(j - a, d["exit"], mk, ms=28 if mk == "X" else 18, color=col, mec="black", mew=2, zorder=12 if mk == "o" else 11)
            note(j - a, d["exit"], f"{name}の降り（{HOW[d['how']]}）{d['pips']:+.0f}", col, .13, dy * sg)
    t = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 8).astype(int)
    ax.set_xticks(ticks, [f"{t[i].month}/{t[i].day} {t[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=23); ax.grid(alpha=.22)
    out = "" if jh < e else "　※持ちの降りは画面の外"
    bars = "15分足" if tf == "M15" else "1時間足"
    _heads(fig, f"#{u['no']} {'買い' if sg > 0 else '売り'}　{bars}　{t[i1 - a]:%Y/%m/%d}　{tag}【実験】",
           f"持ち {u['pips']:+.0f}pips（{HOW[u['how']]}）　利確版 {v['pips']:+.0f}pips（{HOW[v['how']]}）{out}")
    fig.text(.012, .01, f"{'青' if sg > 0 else '橙'}の太い線=待っていた線（値段 {blo:.2f}〜{bhi:.2f}）　薄い色の幅=「線の近く」とする範囲　薄い線=ほかの帯　紫の丸=2つの{word}\n"
             "黒い線=首の線　★=首の線をはっきり越えた足　赤い破線=損切り　青緑の一点線=首の線から型の高さぶん　時刻は日本時間",
             fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    W = LSWorld()
    def pairs(tf):
        T = list(zip(W.lstrades(tf, "all", "hold"), W.lstrades(tf, "all", "tp")))
        for n, (x, y) in enumerate(T, 1): x["no"] = y["no"] = n
        return T
    T = pairs("M15")
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    P0.heads = strip_heads
    picks = []
    for k, (s, e) in enumerate(zip(edges[:-1], edges[1:]), 1):
        P0.strip(W, T, int(t.searchsorted(s)), int(t.searchsorted(e)), k, OUT / f"h4_{k:02d}.png")
        if k in (1, 3, 5, 7, 9):
            first = next((x for x in T if np.datetime64(s, "ns") <= W.t[x[0]["i"]] < np.datetime64(e, "ns")), None)
            if first: picks.append((f"m15_first_strip{k}", first, f"4時間足{k}/10の最初の1回"))
            else: print("strip", k, "has no trade")
    used = {p[1][0]["no"] for p in picks}
    worst = [x for x in sorted(T, key=lambda x: x[0]["pips"]) if x[0]["no"] not in used][:3]
    picks += [(f"m15_loss{r}", x, f"持ちの負けが大きい順 {r}番") for r, x in enumerate(worst, 1)]
    for name, (u, v), tag in picks:
        zoom(W, u, v, "M15", tag, OUT / f"{name}.png")
    for u, v in pairs("H1"):
        zoom(W, u, v, "H1", "1時間足版の全部", OUT / f"h1_trade{u['no']}.png")
    print([(p[0], p[1][0]["no"]) for p in picks])
