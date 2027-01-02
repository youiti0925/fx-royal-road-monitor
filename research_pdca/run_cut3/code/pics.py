"""python -B pics.py : 8 small-size E2a trades of row RC+N+K, every N-th (../PREREG.md). EXPERIMENT."""
from rc3 import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
from e3 import M, K as KK                                     # noqa: E402
import matplotlib.pyplot as plt
OUT = ROOT / "docs/research/round135"
JST = P0.JST


def reason(u):
    up = u["side"] > 0
    return {"neck": "首の線を割った" if up else "首の線の上に戻った", "stairs": "階段を割った" if up else "階段を上に抜けた",
            "stop": "遠い損切りに当たった", "end": "期間の終わり"}[u["how"]]


def spread(ys, gap):
    order = np.argsort(ys); out = np.array(ys, float)
    prev = -np.inf
    for k in order:
        out[k] = max(out[k], prev + gap); prev = out[k]
    return out - (out.mean() - np.mean(ys))


def labels(ax, n, items, gap):
    ys = spread([z[0] for z in items], gap)
    for (y, text, col), yy in zip(items, ys):
        ax.annotate(text, (n + 1, y), xytext=(n + 1 + .03 * n, yy), fontsize=26, weight="bold", color=col, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col, lw=2), zorder=20)


def stamps(ax, bars, a, n, step=5):
    tt = pd.DatetimeIndex(bars["start"][a:a + n]) + JST
    ticks = np.linspace(0, n - 1, step).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=24); ax.grid(alpha=.22)


def picture(W, pts_full, no, nth, total, u, path):
    b, h1, t = W.B["M15"], W.B["H4"], W.t; s = u["sig"]; sg = u["side"]; up = sg > 0; kv = u["K"]
    bar = lambda B, mi: int(np.searchsorted(B["start"], t[mi], side="right") - 1)
    ie, jx = bar(b, u["i"]), bar(b, u["j"])
    neck, entry, place = u["neck"], u["entry"], kv["place"]
    loss = kv["risk_neck"]; mult = kv["room"] / kv["risk"]
    fig = plt.figure(figsize=(24, 36), dpi=100)
    P0.heads(fig, f"次の場所が遠い時だけ入る版　{nth}/8（全{total}回のうち{no}番目）　ドル円　{'買い' if up else '売り'}　{pd.Timestamp(t[u['i']]) + JST:%Y年%m月%d日}【実験】")
    # ---- top: line frame (1 hour): where the room place comes from
    ax = fig.add_axes([.06, .665, .70, .265])
    k = int(np.searchsorted(h1["end"], t[u["i"]], side="right"))
    is_band = kv["t1"] is not None and np.isclose(place, kv["t1"])
    src = None
    if not is_band:
        side = "H" if up else "L"
        cand = [(sw, pr) for kn, sw, pr in pts_full[side] if kn < k and np.isclose(pr, place)]
        src = cand[-1][0] if cand else None
    a = max(k - 140, 0)
    if src is not None: a = max(min(a, src - 15), k - 600, 0)
    e = min(len(h1["c"]), bar(h1, u["j"]) + 20, k + 80); n = e - a
    o, h, l, c = (h1[q][a:e] for q in "ohlc")
    P0.candles(ax, o, h, l, c, lw=1.4)
    lo, hi = min(l.min(), neck, place), max(h.max(), neck, place); R = hi - lo
    ax.set_ylim(lo - .08 * R, hi + .10 * R); ax.set_xlim(-2, n + 1)
    band = None
    if is_band:
        band = next(((x, y) for _, x, y, r in W.S4[k] if r == -sg and np.isclose(x if up else y, place)), None)
        if band:
            ax.axhspan(*band, color="#f07800", alpha=.25, lw=0)
            for y in set(band): ax.axhline(y, color="#f07800", lw=2)
    ax.axhline(place, color="#0a7a2c", lw=5)
    ax.axhline(neck, color="#7a1fb4", lw=3)
    ax.axvline(k - a - .5, color="black", lw=2, ls=":")
    ax.annotate("ここで入る", (k - a - .5, hi + .06 * R), ha="center", fontsize=26, weight="bold", bbox=dict(fc="white", ec="black"))
    what = "反対側の線の帯の手前" if is_band else ("前の山" if up else "前の谷")
    if src is not None and src >= a:
        when = pd.Timestamp(h1["start"][src]) + JST
        ax.plot(src - a, place, "o", ms=40, mfc="none", mec="#0a7a2c", mew=5, zorder=12)
        ax.annotate(f"この{what[-1]}（{when:%Y/%m/%d}）", (src - a, place), xytext=(0, 55 if up else -55), textcoords="offset points", ha="center", va="center", fontsize=26, color="#0a7a2c", weight="bold")
    elif src is not None:
        when = pd.Timestamp(h1["start"][src]) + JST
        what += f"\n（{when:%Y/%m/%d}\nこの絵より左）"
    labels(ax, n, [(place, f"次の場所\n{what}\n{place:.3f}", "#0a7a2c"), (neck, f"首の線 {neck:.3f}", "#7a1fb4")], (.24 if "\n" in what else .15) * R)
    stamps(ax, h1, a, n)
    ax.set_title("① 広く見る（1本＝1時間）：次の場所はどこから来たか", fontsize=32, loc="left")
    # ---- bottom: shape frame (5 minutes)
    ax = fig.add_axes([.06, .135, .70, .485])
    a = max(min(s["i1"] - 15, ie - 30), 0)
    e = min(len(b["c"]), jx + max(30, int(.5 * (jx - ie))) + 1); n = e - a
    o, h, l, c = (b[q][a:e] for q in "ohlc")
    P0.candles(ax, o, h, l, c, lw=1.6 if n < 200 else 1.0)
    lo, hi = min(l.min(), neck, place, s["lo"]), max(h.max(), neck, place, s["hi"]); R = hi - lo
    ax.set_ylim(lo - .12 * R, hi + .12 * R); ax.set_xlim(-2, n + 1)
    xe, xx = ie - a, jx - a
    ax.axhspan(s["lo"] - .25 * s["A"], s["hi"] + .25 * s["A"], color="#1560d0", alpha=.12, lw=0)
    for y in {s["lo"], s["hi"]}: ax.axhline(y, color="#1560d0", lw=2.5, alpha=.7)
    shape_x = [s["i1"] - a, s["iN"] - a, s["i2"] - a, xe]; shape_y = [s["p1"], neck, s["p2"], entry]
    ax.plot(shape_x, shape_y, color="#555555", lw=3, alpha=.8, zorder=8)
    ax.plot([s["i1"] - a, xx], [neck] * 2, color="#7a1fb4", lw=6, zorder=7)
    ax.plot([xe, n + 1], [place] * 2, color="#0a7a2c", lw=5, zorder=6)
    ax.plot([xe, n + 1], [entry] * 2, color="#1560d0", lw=2.5, ls=":", zorder=6)
    far_in = lo - .10 * R <= u["stop"] <= hi + .10 * R
    if far_in: ax.plot([xe, n + 1], [u["stop"]] * 2, color="#d00000", lw=2.5, ls="--", zorder=5)
    xs, lv = [xe], [u["stop"]]
    for st in u["steps"]:
        x = st["known"] - a + .5; xs += [x, x]; lv += [lv[-1], st["level"]]
    xs.append(xx); lv.append(lv[-1])
    ax.plot(xs, lv, color="#e06000", lw=5, zorder=6.5)
    for x, p, nm in ((s["i1"], s["p1"], "1つ目の"), (s["i2"], s["p2"], "2つ目の")):
        ax.plot(x - a, p, "o", ms=30, mfc="none", mec="#555555", mew=3, zorder=9)
        close = (s["i2"] - s["i1"]) < .14 * n
        dx = (-95 if nm == "1つ目の" else 95) if close else 0
        ax.annotate(nm + ("底" if up else "天井"), (x - a, p), xytext=(dx, -45 if up else 45), textcoords="offset points", ha="center", va="center", fontsize=26)
    ax.plot(xe, entry, "^" if up else "v", ms=32, color="#1560d0", mec="white", mew=2, zorder=12)
    ax.plot(xx, u["exit"], "X", ms=34, color="#0a9a3c" if u["pips"] > 0 else "#d00000", mec="black", mew=2, zorder=12)
    floored = f"\n（判定では最低 {kv['risk']:.1f} で計算）" if kv["floor"] > kv["risk_neck"] else ""
    items = [(neck, f"首の線 {neck:.3f}\n負けたら −{loss:.1f} pips{floored}", "#7a1fb4"), (entry, f"入った値段 {entry:.3f}", "#1560d0"),
             (place, f"次の場所まで {kv['room']:.0f} pips\n（負ける幅の {mult:.1f} 倍）", "#0a7a2c")]
    if u["steps"]: items.append((lv[-1], f"階段の線 {lv[-1]:.3f}", "#e06000"))
    if far_in: items.append((u["stop"], f"遠い損切り(予備)\n{u['stop']:.3f}", "#d00000"))
    labels(ax, n, items, .08 * R)
    top = hi + .07 * R; low = lo - .07 * R
    ax.annotate("入る", (xe, entry), xytext=(xe, top if up else low), ha="center", va="center", fontsize=34, weight="bold", color="#1560d0",
                bbox=dict(fc="white", ec="#1560d0", lw=3), arrowprops=dict(arrowstyle="->", color="#1560d0", lw=2.5), zorder=20)
    ax.annotate("降りる：" + reason(u), (xx, u["exit"]), xytext=(min(max(xx + .14 * n, .2 * n), .8 * n), low if up else top), ha="center", va="center", fontsize=34, weight="bold",
                bbox=dict(fc="white", ec="black", lw=3), arrowprops=dict(arrowstyle="->", color="black", lw=2.5), zorder=20)
    stamps(ax, b, a, n)
    ax.set_title("② 近くで見る（1本＝5分）：帯・形・首の線・入る所・降りる所", fontsize=32, loc="left")
    res = f"取れた ＋{u['pips']:.0f}" if u["pips"] > 0 else f"負け −{-u['pips']:.0f}"
    mf = mfe(W, u)
    fig.text(.03, .085, f"{res} pips（1万通貨で {u['pips'] * 100:+,.0f}円）", fontsize=48, weight="bold", color="#0a7a2c" if u["pips"] > 0 else "#b00000")
    fig.text(.03, .065, f"降りた理由：{reason(u)}。途中で一番いい所は ＋{abs(mf):.0f}。次の場所（{kv['room']:.0f}）{'を通り過ぎた' if mf >= kv['room'] else 'には届かなかった'}。", fontsize=30)
    fig.text(.03, .012, f"青の帯＝形ができた横線。灰色の折れ線＝二つの{'底' if up else '天井'}の形。紫＝首の線（実体がこの{'下' if up else '上'}で終わったら次の足で降りる）。\n"
                       "緑＝次の場所（入るかどうかを決めるだけで、ここでは利確しない）。橙＝階段。\n"
                       "右側のローソクは降りた後の動き（判断には使っていない）。時刻は日本時間。", fontsize=26, linespacing=1.6)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(pd.Timestamp(t[u["i"]]) + JST), sg, "pips", round(u["pips"], 1), "mfe", round(mf, 1), "risk", round(kv["risk_neck"], 1), round(kv["risk"], 1),
          "room", round(kv["room"], 1), "src", "band" if is_band else "swing", None if src is None else str(pd.Timestamp(h1["start"][src])), "T1", kv["t1"], "T2", kv["t2"], u["how"], "bars", jx - ie)


def main():
    m1, W, S, ev, hist, info = setup("small")
    tr = [u for lo, hi in ends(W.t) for u in run(W, S["E2a"], "E2a", "RC+N+K", ev, hist, lo, hi, m1, info)]
    tr.sort(key=lambda u: u["i"])
    full = {"H": [], "L": []}
    for i, P in enumerate(M["reversal"](W.B["H4"], KK)):
        if P and P[-1][3] == i: full[P[-1][0]].append((i, P[-1][1], P[-1][2]))
    n = len(tr); N = max(n // 8, 1)
    print("trades", n, "N", N)
    for q, idx in enumerate(range(0, min(8 * N, n), N), 1):
        picture(W, full, idx + 1, q, n, tr[idx], OUT / f"run_cut3_{q}.png")


if __name__ == "__main__":
    main()
