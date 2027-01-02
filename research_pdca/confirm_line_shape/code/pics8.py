"""python -B pics8.py : 8 of the primary C1 trades (E1, RC+N+W, small), every floor(n/8)-th in entry order. Layout from run_cut2/code/pics.py. EXPERIMENT."""
from period import *
from rc2 import run, events, hist_of, mfe, PIP
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round136"
JST = pd.Timedelta("9h")


def c1():
    m1 = load("new", "tiny")[0].B["M15"]; W, S = load("new", "small")
    ev, hist = events(W.B["M15"], 2.0), hist_of(W.B["M15"])
    tr = [u for lo, hi in ends("new", W.t) for u in run(W, S["E1"], "E1", "RC+N+W", ev, hist, lo, hi, m1)]
    tr.sort(key=lambda u: u["i"])
    return W, tr


def picture(W, no, nth, total, u, path):
    b, t = W.B["M15"], W.t; s = u["sig"]; sg = u["side"]; up = sg > 0
    bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
    ie, jx = bar(u["i"]), bar(u["j"])
    a = max(min(s["i1"] - 20, ie - 40), 0)
    e = min(len(b["c"]), jx + max(30, int(.5 * (jx - ie))) + 1); n = e - a
    o, h, l, c = (b[k][a:e] for k in "ohlc")
    entry, stop = u["entry"], u["stop"]; risk = u["stopd"] + .5
    fig = plt.figure(figsize=(24, 24), dpi=100)
    ax = fig.add_axes([.07, .21, .72, .69])
    P0.candles(ax, o, h, l, c, lw=1.8 if n < 200 else 1.0)
    lo = min(l.min(), stop, s["lo"]); hi = max(h.max(), stop, s["hi"]); R = hi - lo
    ax.set_ylim(lo - .14 * R, hi + .14 * R); ax.set_xlim(-2, n + 2)
    xe, xx = ie - a, jx - a
    zl, zh = s["lo"] - .25 * s["A"], s["hi"] + .25 * s["A"]           # the band as the rule uses it (line +/- 0.25 A)
    ax.axhspan(zl, zh, color="#f2b705", alpha=.22, zorder=1)
    for y in {s["lo"], s["hi"]}: ax.axhline(y, color="#b38600", lw=3, zorder=1.5)
    xs, lv = [xe], [stop]
    for st in u["steps"]:
        x = st["known"] - a + .5; xs += [x, x]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    if u["steps"]: ax.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    ax.plot([xe, n + 2], [stop] * 2, color="#d00000", lw=3, ls="--", zorder=5)
    ax.plot([xe, n + 2], [entry] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    word = "底" if up else "天井"
    for q, (x, p) in enumerate(((s["i1"], s["p1"]), (s["i2"], s["p2"])), 1):
        ax.plot(x - a, p, "o", ms=30, mfc="none", mec="#000000", mew=3.5, zorder=9)
        ax.annotate(f"{q}つ目の{word}", (x - a, p), xytext=(-40 if q == 1 else 40, -48 if up else 48), textcoords="offset points", ha="center", va="center", fontsize=28, weight="bold",
                    bbox=dict(fc="white", ec="none", alpha=.85))
    ax.plot(xe, entry, "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    items = [(entry, f"入った値段\n{entry:.3f}", "#1560d0"), (stop, f"損切り {stop:.3f}\n負けたら −{risk:.0f} pips", "#d00000"),
             ((zl + zh) / 2, f"横線の帯\n{s['lo']:.3f}〜{s['hi']:.3f}" if s["hi"] - s["lo"] > .0005 else f"横線の帯\n{s['lo']:.3f}", "#8a6800")]
    if u["steps"]: items.append((lv[-1], f"階段の線\n{lv[-1]:.3f}", "#e06000"))
    items.sort(key=lambda z: z[0])
    gap = .09 * R; ys = []
    for y, _, _ in items: ys.append(y if not ys else max(y, ys[-1] + gap))
    shift = np.mean(ys) - np.mean([z[0] for z in items]); ys = [y - shift for y in ys]
    for (y, text, col), yy in zip(items, ys):
        ax.annotate(text, (n + 2, y), xytext=(n + 2 + .03 * n, yy), fontsize=28, weight="bold", color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    reason = {"stop": "損切りの値段に当たった", "stairs": "階段の線を割った" if up else "階段の線を上に抜けた", "end": "区切りの期間の終わり"}[u["how"]]
    top = hi + .08 * R; low = lo - .08 * R
    clip = lambda x: min(max(x, .12 * n), .84 * n)
    ax.annotate("入る（" + ("買い" if up else "売り") + "）", (xe, entry), xytext=(clip(xe - .08 * n), top if up else low), ha="center", va="center", fontsize=34, weight="bold", color="#1560d0",
                bbox=dict(fc="white", ec="#1560d0", lw=3), arrowprops=dict(arrowstyle="->", color="#1560d0", lw=2.5), zorder=20)
    ax.annotate("降りる：" + reason, (xx, u["exit"]), xytext=(clip(max(xx + .15 * n, .45 * n)), low if up else top), ha="center", va="center", fontsize=34, weight="bold",
                bbox=dict(fc="white", ec="black", lw=3), arrowprops=dict(arrowstyle="->", color="black", lw=2.5), zorder=20)
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    P0.heads(fig, f"二つの{word}で入る形　{nth}/8（全{total}回のうち{no}番目）　{'買い' if up else '売り'}　5分足　{tt[xe]:%Y年%m月%d日}【実験・確かめ】")
    mf = mfe(W, u)
    res = f"取れた ＋{u['pips']:.0f}" if u["pips"] > 0 else f"負け −{-u['pips']:.0f}"
    fig.text(.03, .155, f"負けたら −{risk:.0f} pips のつもり　→　結果：{res} pips（1万通貨で {u['pips'] * 100:+,.0f}円）", fontsize=40, weight="bold",
             color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.03, .125, f"降りた理由：{reason}。持っている間の一番いい所は ＋{mf:.0f} pips。", fontsize=30)
    fig.text(.03, .025, f"黄色＝横線の帯。赤い点線＝損切り。橙＝階段（新しい{'谷' if up else '山'}ができるたびに{'上げる' if up else '下げる'}線）。\n"
                       f"足の実体が階段の{'下' if up else '上'}で終わったら次の足で降りる。右側のローソクは降りた後の動き（判断には使っていない）。\n"
                       "時刻は日本時間。入り方は資料にない AI の仮の形。", fontsize=26, linespacing=1.6)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt[xe]), sg, "pips", round(u["pips"], 1), "mfe", round(mf, 1), "risk", round(risk, 1), u["how"], "bars", jx - ie)


def main():
    W, tr = c1()
    d = pd.read_csv(HERE / "tables/new_trades_small.csv"); d = d[(d.entry_type == "E1") & (d.row == "RC+N+W")].sort_values("i")
    assert list(d.i) == [u["i"] for u in tr] and np.allclose(d.pips, [u["pips"] for u in tr], atol=2e-3)
    n = len(tr); N = n // 8
    print("trades", n, "every", N)
    for q, idx in enumerate(range(0, 8 * N, N), 1):
        picture(W, idx + 1, q, n, tr[idx], OUT / f"confirm_line_shape_{q}.png")
    T = pd.DatetimeIndex(W.t)
    for u in tr:
        g = np.diff(W.t[u["i"]:u["j"] + 1])
        if len(g) and g.max() > np.timedelta64(72, "h"): print("trade across a data hole:", T[u["i"]], T[u["j"]], round(u["pips"], 1))
    print("wins", [round(u["pips"]) for u in tr if u["pips"] > 0])
    print("best-open >= risk but lost:", sum(mfe(W, u) >= u["stopd"] + .5 and u["pips"] <= 0 for u in tr))


if __name__ == "__main__":
    main()
