"""python -B pics.py : pictures only (no totals). EXPERIMENT."""
from zt import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round119"
JST = pd.Timedelta("9h")
BANNER = "観測専用 / READY通知不可 / 売買未使用"
ZC = {1: "#1560d0", -1: "#f07800"}
HOW = {"stop": "損切り", "tp": "利確", "k14": "谷(山)割れ", "end": "期間の終わり"}


def candles(ax, o, h, l, c, lw=1.0):
    k = np.arange(len(c)); up = c >= o
    ax.vlines(k, l, h, color="#333", lw=lw, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444", edgecolor="#333", lw=.8, zorder=3)


def trades_all(W):
    a, b = W.trades("ZT-hold"), W.trades("ZT-tp")
    for n, (x, y) in enumerate(zip(a, b), 1): x["no"] = y["no"] = n
    return list(zip(a, b))


def strip(W, T, j0, j1, no, path):
    b = W.B["H4"]; n = j1 - j0
    o, h, l, c = (b[q][j0:j1] for q in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.05, right=.99, top=.925, bottom=.13)
    candles(ax, o, h, l, c)
    lo, hi = l.min(), h.max(); R = hi - lo
    pos = lambda t: float(np.searchsorted(b["start"], t, side="right") - 1 - j0)
    pm = lambda m: pos(W.t[m])
    for P in M["reversal"](b, K): pass
    ax.plot([q[1] - j0 for q in P], [q[2] for q in P], color="#8e44ad", lw=2, alpha=.45, zorder=4)
    for q in P:
        if j0 <= q[1] < j1: ax.plot(q[1] - j0, q[2], "o", ms=9, color="#8e44ad", zorder=5)
    m15 = W.B["M15"]; ys = [lo, hi]
    for z in W.zones:
        a = pos(z["t0"] - np.timedelta64(1, "m")) + 1
        e = n + 5 if z["t1"] is None else pos(z["t1"] - np.timedelta64(1, "m")) + 1
        if e <= 0 or a >= n: continue
        p, q = max(a, 0) - .5, min(e, n) - .5
        sg = z["side"]; y0, y1 = sorted((z["far"], z["edge"]))
        ax.fill_between([p, q], y0, y1, color=ZC[sg], alpha=.16, lw=0, zorder=1)
        ax.plot([p, q], [z["edge"]] * 2, color=ZC[sg], lw=2.5, zorder=1)
        ax.plot([p, q], [z["far"]] * 2, color=ZC[sg], lw=2.5, ls=(0, (2, 1.5)), zorder=1)
        ys += [y0, y1]
        if z["arr"] is not None:
            x = pos(m15["start"][z["arr"]])
            if 0 <= x < n:
                y = m15["l"][z["arr"]] if sg > 0 else m15["h"][z["arr"]]
                ax.plot(x, y, "D", ms=17, color="#ffd400", mec="black", mew=1.5, zorder=8)
    k = 0
    for u, v in T:
        p = pm(u["i"]); q1, q2 = pm(u["j"]), pm(v["j"])
        if max(q1, q2) < 0 or p >= n: continue
        sg = u["side"]; s0, s1 = max(p, 0), min(max(q1, p + .8), n - 1)
        ax.plot([s0, s1], [u["stop"]] * 2, color="#d00000", lw=3.5, ls="--", zorder=6)
        ax.plot([s0, min(max(q2, p + .8), n - 1)], [u["target"]] * 2, color="#0a9a3c", lw=2.5, ls=":", zorder=6)
        xs = [pos(t) for t, _ in u["line"]] + [q1]; vals = [x for _, x in u["line"]]
        for a_, z_, val in zip(xs[:-1], xs[1:], vals):
            if z_ > 0 and a_ < n: ax.plot([max(a_, 0), min(z_, n - 1)], [val] * 2, color="#777", lw=2, ls="-.", zorder=5)
        ys += [u["stop"]]
        if 0 <= p < n:
            ax.plot(p, u["entry"], "^" if sg > 0 else "v", ms=28, color=ZC[sg], mec="black", mew=2, zorder=10)
        for d, mk, col, ms in ((u, "X", "#d00000", 22), (v, "o", "#0a9a3c", 14)):
            q = pm(d["j"])
            if 0 <= q < n and d["how"] != "end": ax.plot(q, d["exit"], mk, ms=ms, color=col, mec="black", mew=1.5, zorder=11 if mk == "o" else 9)
        x = min(max(p, n * (.17 if p < 0 else .1)), n * .9)
        y = (lo - .03 * R - .033 * R * (k % 4)) if sg > 0 else (hi + .03 * R + .033 * R * (k % 4))
        ax.annotate(f"#{u['no']} {'買' if sg > 0 else '売'} 持ち{u['pips']:+.0f}／利確{v['pips']:+.0f}" + ("" if p >= 0 else "（前の画面から）"),
                    xy=(s0, u["entry"]), xytext=(x, y), ha="center", va="center", fontsize=25, weight="bold",
                    color=ZC[sg], arrowprops=dict(arrowstyle="-", color=ZC[sg], lw=1, alpha=.5),
                    bbox=dict(fc="white", ec=ZC[sg], alpha=.92), zorder=12)
        k += 1
    ax.set_xlim(-1, n); ax.set_ylim(min(ys + [lo]) - .15 * R, max(ys + [hi]) + .15 * R)
    t = pd.DatetimeIndex(b["start"][j0:j1]) + JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    ax.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days]); ax.tick_params(labelsize=24); ax.grid(alpha=.22)
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .962, f"ドル円 4時間足 {no}/10　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　大きい足で場所を決め、15分足の向き直りで入る【実験】",
             ha="center", va="top", fontsize=32)
    fig.text(.012, .008,
             "青の帯=買いで待つ場所　橙の帯=売りで待つ場所（実線=前の天井／床、点々=押しの谷／戻りの山。帯がある間だけ有効）\n"
             "黄色◆=場所に届いた　▲=買いで入った　▼=売りで入った　赤い破線=損切り　灰の一点線=谷（山）割れの線　緑の点線=利確の目標\n"
             "赤×=「持ち」の降り　緑●=「利確」の降り　数字=1回の損益(pips、費用込み)　紫=4時間足の山と谷（分かるのは少し後）",
             fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


def zoom(W, u, v, tag, path):
    m = W.B["M15"]; s = u["sig"]; z = s["z"]; sg = u["side"]
    bar = lambda mi: int(np.searchsorted(m["start"], W.t[mi], side="right") - 1)
    ie, jh, jt = bar(u["i"]), bar(u["j"]), bar(v["j"])
    a = max(z["arr"] - 120, 0)
    e = min(len(m["c"]), max(ie + 120, jh + 30)); e = min(e, a + 520); n = e - a
    o, h, l, c = (m[q][a:e] for q in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.06, right=.99, top=.91, bottom=.13)
    candles(ax, o, h, l, c)
    for P in M["reversal"](m, K): pass
    ax.plot([q[1] - a for q in P], [q[2] for q in P], color="#8e44ad", lw=1.8, alpha=.4, zorder=4)
    zs = max(float(np.searchsorted(m["start"], z["t0"]) - a), -1)
    ze = n if z["t1"] is None else min(float(np.searchsorted(m["start"], z["t1"]) - a), n)
    y0, y1 = sorted((z["far"], z["edge"]))
    ax.fill_between([zs, ze], y0, y1, color=ZC[sg], alpha=.14, lw=0, zorder=1)
    ax.plot([zs, ze], [z["edge"]] * 2, color=ZC[sg], lw=3); ax.plot([zs, ze], [z["far"]] * 2, color=ZC[sg], lw=3, ls=(0, (2, 1.5)))
    R = max(h.max(), u["stop"]) - min(l.min(), u["stop"])
    ylo, yhi = min(l.min(), u["stop"]) - .12 * R, max(h.max(), u["stop"]) + .12 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)

    def note(x, y, text, col, dx, dy):
        ax.annotate(text, xy=(x, y), xytext=(min(max(x + dx * n, .1 * n), .88 * n), min(max(y + dy * R, ylo + .04 * R), yhi - .04 * R)),
                    fontsize=30, weight="bold", color=col, ha="center", bbox=dict(fc="white", ec=col),
                    arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    arr = z["arr"] - a
    ay = l[arr] if sg > 0 else h[arr]
    ax.plot(arr, ay, "D", ms=22, color="#ffd400", mec="black", mew=2, zorder=9)
    note(arr, ay, "①場所に届いた", "#8a6d00", -.16, -.06 * sg)
    sb = max(s["swing_bar"] - a, 0)
    ax.plot([sb, s["i"] - a], [s["swing"]] * 2, color="black", lw=4, zorder=8)
    note(sb, s["swing"], "②直前の小さい山" if sg > 0 else "②直前の小さい谷", "black", -.06, .12 * sg)
    ax.plot(s["i"] - a, c[s["i"] - a], "*", ms=30, color="#ffd400", mec="black", zorder=10)
    ax.plot(ie - a, u["entry"], "^" if sg > 0 else "v", ms=30, color=ZC[sg], mec="black", mew=2, zorder=11)
    note(ie - a, u["entry"], f"③終値で越えた次で{'買う' if sg > 0 else '売る'}", ZC[sg], -.1, -.22 * sg)
    q = min(max(jh, ie + 1) - a, n)
    ax.plot([ie - a, q], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=7)
    note((ie - a + q) / 2, u["stop"], f"損切り（{u['stop_pips']:.0f}pips下）" if sg > 0 else f"損切り（{u['stop_pips']:.0f}pips上）", "#d00000", .1, -.07 * sg)
    ax.axhline(u["target"], color="#0a9a3c", lw=3, ls=":") if ylo < u["target"] < yhi else None
    for d, mk, col, name, j, dy in ((u, "X", "#d00000", "持ち", jh, .1), (v, "o", "#0a9a3c", "利確", jt, .2)):
        if a <= j < e and d["how"] != "end":
            ax.plot(j - a, d["exit"], mk, ms=26 if mk == "X" else 17, color=col, mec="black", mew=2, zorder=12 if mk == "o" else 11)
            note(j - a, d["exit"], f"{name}の降り（{HOW[d['how']]}）{d['pips']:+.0f}", col, .14, dy * sg)
    t = pd.DatetimeIndex(m["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 8).astype(int)
    ax.set_xticks(ticks, [f"{t[i].month}/{t[i].day} {t[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=23); ax.grid(alpha=.22)
    out = "" if jh < e else "　※持ちの降りは画面の外"
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .962, f"#{u['no']} {'買い' if sg > 0 else '売り'}　15分足　{tag}【実験】\n持ち {u['pips']:+.0f}pips（{HOW[u['how']]}）　利確 {v['pips']:+.0f}pips（{HOW[v['how']]}）{out}",
             ha="center", va="top", fontsize=32)
    fig.text(.012, .01, f"{'青' if sg > 0 else '橙'}の帯=4時間足で先に決めた待つ場所（実線={'前の天井' if sg > 0 else '前の床'}、点々={'押しの谷' if sg > 0 else '戻りの山'}）　◆=届いた　黒い太線=越える必要があった小さい{'山' if sg > 0 else '谷'}\n"
             f"★=越えた足　赤い破線=損切り（届いてからの一番{'安い' if sg > 0 else '高い'}所の少し外）　緑の点線=利確の目標（画面に入る時だけ）　紫=15分足の山と谷　時刻は日本時間",
             fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    W = ZTWorld(); W.check_no_lookahead(); W.check_no_lookahead_zt()
    T = trades_all(W)
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    firsts = []
    for m, (s, e) in enumerate(zip(edges[:-1], edges[1:]), 1):
        strip(W, T, int(t.searchsorted(s)), int(t.searchsorted(e)), m, OUT / f"h4_{m:02d}.png")
        if m in (1, 5, 9):
            firsts.append((m, next(x for x in T if W.t[x[0]["i"]] >= np.datetime64(s, "ns"))))
    used = set()
    for m, (u, v) in firsts:
        used.add(u["no"]); zoom(W, u, v, f"4時間足{m}/10の最初の1回", OUT / f"m15_first_strip{m}.png")
    worst = [x for x in sorted(T, key=lambda x: x[0]["pips"]) if x[0]["no"] not in used][:3]
    for r, (u, v) in enumerate(worst, 1):
        zoom(W, u, v, f"持ちの負けが大きい順 {r}番", OUT / f"m15_loss{r}.png")
    jst = lambda i: str(pd.Timestamp(W.t[i]) + JST)[:16]
    rows = []
    for u, v in T:
        rows.append(dict(no=u["no"], side=u["side"], entry_jst=jst(u["i"]), entry=round(u["entry"], 3), stop=round(u["stop"], 3),
                         target=round(u["target"], 3), A_pips=round(u["A"] * 100), dist_atr=round(u["dist"], 2), stop_pips=round(u["stop_pips"]),
                         hold_exit=jst(u["j"]), hold_how=u["how"], hold_pips=round(u["pips"]), tp_exit=jst(v["j"]), tp_how=v["how"], tp_pips=round(v["pips"]),
                         past_target=u["past_target"]))
    pd.DataFrame(rows).to_csv(HERE / "tables/picture_trades.csv", index=False)
    zr = [dict(side=z["side"], fixed_jst=str(pd.Timestamp(z["t0"]) + JST)[:16], end_jst="" if z["t1"] is None else str(pd.Timestamp(z["t1"]) + JST)[:16],
               why_end=z["why"], edge=z["edge"], far=z["far"], target=z["target"], A_pips=round(z["A"] * 100), reached=z["arr"] is not None, entered=z["entered"]) for z in W.zones]
    pd.DataFrame(zr).to_csv(HERE / "tables/zones.csv", index=False)
    pd.DataFrame([dict(side=x["side"], jst=str(pd.Timestamp(x["t"]) + JST)[:16], why=x["why"]) for x in W.skipped]).to_csv(HERE / "tables/zones_skipped.csv", index=False)
    print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(zr).to_string(index=False))
    print(pd.DataFrame(W.skipped).groupby(["side", "why"]).size())
