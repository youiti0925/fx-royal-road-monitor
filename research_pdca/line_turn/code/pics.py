"""python -B pics.py : 10 H4 strips + 8 M15 close-ups. EXPERIMENT."""
from lt import *
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Rectangle
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})
OUT = ROOT / "docs/research/round122"
JST = pd.Timedelta("9h")
BANNER = "観測専用 / READY通知不可 / 売買未使用"
BC = {1: "#1560d0", -1: "#f07800"}
WIN, LOSS = "#0a9a3c", "#d00000"
HOW = {"stop": "損切り", "tp": "利確", "k14": "谷(山)割れ", "end": "期間の終わり"}


def candles(ax, o, h, l, c, lw=1.0):
    k = np.arange(len(c)); up = c >= o
    ax.vlines(k, l, h, color="#333", lw=lw, zorder=2)
    ax.bar(k[up], np.maximum(c - o, .004)[up], .7, o[up], color="white", edgecolor="#333", lw=.8, zorder=3)
    ax.bar(k[~up], (o - c)[~up], .7, c[~up], color="#444", edgecolor="#333", lw=.8, zorder=3)


def heads(fig, a, b=None):
    fig.text(.5, .993, BANNER, ha="center", va="top", fontsize=28, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .962, a, ha="center", va="top", fontsize=32)
    if b: fig.text(.5, .937, b, ha="center", va="top", fontsize=28)


def strip(W, T, j0, j1, no, path):
    h4 = W.B["H4"]; n = j1 - j0
    o, h, l, c = (h4[q][j0:j1] for q in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.05, right=.99, top=.915, bottom=.115)
    candles(ax, o, h, l, c)
    seg = {1: [], -1: []}; box = {1: [], -1: []}
    for t in range(j0, j1):
        x = t - j0
        for _, lo, hi, sg in W.S4[t]:
            seg[sg] += [[(x - .5, lo), (x + .5, lo)], [(x - .5, hi), (x + .5, hi)]]
            if hi > lo: box[sg].append(Rectangle((x - .5, lo), 1, hi - lo))
    for sg in (1, -1):
        ax.add_collection(PatchCollection(box[sg], facecolor=BC[sg], alpha=.25, lw=0, zorder=1))
        ax.add_collection(LineCollection(seg[sg], colors=BC[sg], lw=2.6, alpha=.75, zorder=1.5))
    lo, hi = l.min(), h.max(); R = hi - lo
    pos = lambda mi: int(np.searchsorted(h4["start"], W.t[mi], side="right") - 1) - j0
    ys, k = [lo, hi], 0
    for u, v in T:
        p, q1, q2 = pos(u["i"]), pos(u["j"]), pos(v["j"])
        if max(q1, q2) < 0 or p >= n: continue
        s0 = max(p, 0)
        e1, e2 = min(max(q1, p + 2), n - 1), min(max(q2, p + 2), n - 1)
        if e1 > s0: ax.plot([s0, e1], [u["stop"]] * 2, color="#d00000", lw=3, ls="--", zorder=6)
        if np.isfinite(v["target"]) and e2 > s0: ax.plot([s0, e2], [v["target"]] * 2, color="#0a9a3c", lw=3, ls=":", zorder=6)
        col = WIN if u["pips"] > 0 else LOSS
        ys.append(u["stop"])
        if 0 <= q1 < n and u["how"] != "end": ax.plot(q1, u["exit"], "x", ms=16, mew=4, color=col, zorder=9)
        if 0 <= p < n:
            ax.plot(p, u["entry"], "^" if u["side"] > 0 else "v", ms=24, color=col, mec="black", mew=1.8, zorder=10)
            y = (lo - .025 * R - .032 * R * (k % 5)) if u["side"] > 0 else (hi + .025 * R + .032 * R * (k % 5))
            x = min(max(p, n * .03), n * .97)
            ax.annotate(f"#{u['no']} {u['pips']:+.0f}", xy=(p, u["entry"]), xytext=(x, y), ha="center", va="center",
                        fontsize=23, weight="bold", color=col, bbox=dict(fc="white", ec=col, alpha=.93),
                        arrowprops=dict(arrowstyle="-", color=col, lw=1, alpha=.45), zorder=12)
            k += 1
    ax.set_xlim(-1, n); ax.set_ylim(min(ys) - .19 * R, max(ys) + .19 * R)
    t = pd.DatetimeIndex(h4["start"][j0:j1]) + JST
    days = [i for i in range(n) if i == 0 or t[i].isocalendar().week != t[i - 1].isocalendar().week]
    if len(days) > 1 and days[1] < 8: days = days[1:]
    ax.set_xticks(days, [f"{t[i].month}/{t[i].day}" for i in days]); ax.tick_params(labelsize=24); ax.grid(alpha=.2)
    heads(fig, f"ドル円 4時間足 {no}/10　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　横線の帯で待って、15分足の向き直りで入る【実験】")
    fig.text(.012, .008,
             "青の帯・線=下で支える線（買いで待つ）　橙の帯・線=上で押さえる線（売りで待つ）　線は引けるようになった時から描く\n"
             "▲=買いで入った　▼=売りで入った　緑=勝ち、赤=負け（「持ち」の降り方）　数字=1回の損益(pips、費用込み)　×=降りた所\n"
             "赤い破線=その回の損切り　緑の点線=その回の利確の目標（先の帯がある時だけ）",
             fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


def zoom(W, u, v, tag, path):
    m = W.B["M15"]; h4 = W.B["H4"]; s = u["sig"]; sg = u["side"]
    bar = lambda mi: int(np.searchsorted(m["start"], W.t[mi], side="right") - 1)
    ie, jh, jt = bar(u["i"]), bar(u["j"]), bar(v["j"])
    a = max(s["arr"] - 130, 0)
    e = min(len(m["c"]), max(ie + 120, jh + 30)); e = min(e, max(a + 480, ie + 60)); n = e - a
    o, h, l, c = (m[q][a:e] for q in "ohlc")
    fig, ax = plt.subplots(figsize=(24, 24), dpi=100)
    fig.subplots_adjust(left=.06, right=.99, top=.905, bottom=.12)
    candles(ax, o, h, l, c)
    for P in M["reversal"](m, K): pass
    ax.plot([q[1] - a for q in P], [q[2] for q in P], color="#8e44ad", lw=1.8, alpha=.4, zorder=4)
    A, blo, bhi = s["A"], s["lo"], s["hi"]
    R = max(h.max(), u["stop"]) - min(l.min(), u["stop"])
    ylo, yhi = min(l.min(), u["stop"]) - .14 * R, max(h.max(), u["stop"]) + .14 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)
    closed = np.searchsorted(h4["end"], m["start"][a:e], side="right")
    for x, k in enumerate(closed):                        # every other band, faint
        for _, lo, hi, g in W.S4[k]:
            if (lo, hi) != (blo, bhi):
                ax.plot([x - .5, x + .5], [lo, lo], color=BC[g], lw=2, alpha=.35); ax.plot([x - .5, x + .5], [hi, hi], color=BC[g], lw=2, alpha=.35)
    ax.fill_between([-2, n + 2], blo, bhi, color=BC[sg], alpha=.2, lw=0, zorder=1)
    for y in (blo, bhi): ax.axhline(y, color=BC[sg], lw=4, zorder=1.5)
    ax.axhline(bhi + .25 * A if sg > 0 else blo - .25 * A, color=BC[sg], lw=2, ls=(0, (2, 3)), zorder=1.5)

    def note(x, y, text, col, dx, dy):
        ax.annotate(text, xy=(x, y), xytext=(min(max(x + dx * n, .12 * n), .86 * n), min(max(y + dy * R, ylo + .04 * R), yhi - .04 * R)),
                    fontsize=30, weight="bold", color=col, ha="center", bbox=dict(fc="white", ec=col),
                    arrowprops=dict(arrowstyle="->", color=col, lw=2.5), zorder=20)
    arr = s["arr"] - a
    ay = l[arr] if sg > 0 else h[arr]
    ax.plot(arr, ay, "D", ms=22, color="#ffd400", mec="black", mew=2, zorder=9)
    note(arr, ay, "①線に届いた", "#8a6d00", -.16, -.09 * sg)
    sb = max(s["swing_bar"] - a, 0)
    ax.plot([sb, s["i"] - a], [s["swing"]] * 2, color="black", lw=4, zorder=8)
    note(sb, s["swing"], "②直前の小さい山" if sg > 0 else "②直前の小さい谷", "black", -.08, .14 * sg)
    ax.plot(s["i"] - a, c[s["i"] - a], "*", ms=30, color="#ffd400", mec="black", zorder=10)
    ax.plot(ie - a, u["entry"], "^" if sg > 0 else "v", ms=30, color=BC[sg], mec="black", mew=2, zorder=11)
    note(ie - a, u["entry"], f"③終値で越えた次で{'買う' if sg > 0 else '売る'}", BC[sg], -.02, .25 * sg)
    q = min(max(jh, ie + 2) - a, n)
    ax.plot([ie - a, q], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=7)
    note((ie - a + q) / 2, u["stop"], f"損切り（{u['stopd']:.0f}pips{'下' if sg > 0 else '上'}）", "#d00000", .12, -.08 * sg)
    tg = v["target"]
    if not np.isfinite(tg): tline = "利確の目標なし（先に帯がない）"
    elif ylo < tg < yhi:
        tline = f"利確の目標 {tg:.2f}"
        ax.plot([ie - a, n], [tg] * 2, color="#0a9a3c", lw=4, ls=":", zorder=7)
        note(n * .8, tg, "利確の目標", "#0a9a3c", 0, .05 * sg)
    else: tline = f"利確の目標 {tg:.2f}（画面の外、{abs(tg - u['entry']) * 100:.0f}pips先）"
    for d, mk, col, name, j, dy in ((u, "X", "#7a0000", "持ち", jh, .1), (v, "o", "#0a9a3c", "利確版", jt, .2)):
        if a <= j < e and d["how"] != "end":
            ax.plot(j - a, d["exit"], mk, ms=26 if mk == "X" else 17, color=col, mec="black", mew=2, zorder=12 if mk == "o" else 11)
            note(j - a, d["exit"], f"{name}の降り（{HOW[d['how']]}）{d['pips']:+.0f}", col, .14, dy * sg)
    t = pd.DatetimeIndex(m["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 8).astype(int)
    ax.set_xticks(ticks, [f"{t[i].month}/{t[i].day} {t[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=23); ax.grid(alpha=.22)
    out = "" if jh < e else "　※持ちの降りは画面の外"
    heads(fig, f"#{u['no']} {'買い' if sg > 0 else '売り'}　15分足　{tag}【実験】",
          f"持ち {u['pips']:+.0f}pips（{HOW[u['how']]}）　利確版 {v['pips']:+.0f}pips（{HOW[v['how']]}）　{tline}{out}")
    fig.text(.012, .01, f"{'青' if sg > 0 else '橙'}の太い線と帯=待っていた線（値段 {blo:.2f}〜{bhi:.2f}）　点々=ここまで来たら「届いた」　薄い線=ほかの帯　◆=届いた\n"
             "黒い太線=越える必要があった直前の小さい山(谷)　★=越えた足　赤い破線=損切り　紫=15分足の山と谷　時刻は日本時間",
             fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    W = LTWorld()
    U, V = W.ltrades("all", "hold"), W.ltrades("all", "tp")
    for n, (x, y) in enumerate(zip(U, V), 1): x["no"] = y["no"] = n
    T = list(zip(U, V))
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    picks = []
    for k, (s, e) in enumerate(zip(edges[:-1], edges[1:]), 1):
        strip(W, T, int(t.searchsorted(s)), int(t.searchsorted(e)), k, OUT / f"h4_{k:02d}.png")
        if k in (1, 3, 5, 7, 9):
            first = next((x for x in T if np.datetime64(s, "ns") <= W.t[x[0]["i"]]), None)
            if first and first[0]["no"] not in [p[1][0]["no"] for p in picks]:
                picks.append((f"m15_first_strip{k}", first, f"4時間足{k}/10の最初の1回"))
    used = {p[1][0]["no"] for p in picks}
    worst = [x for x in sorted(T, key=lambda x: x[0]["pips"]) if x[0]["no"] not in used][:3]
    picks += [(f"m15_loss{r}", x, f"持ちの負けが大きい順 {r}番") for r, x in enumerate(worst, 1)]
    for name, (u, v), tag in picks:
        zoom(W, u, v, tag, OUT / f"{name}.png")
    jst = lambda i: str(pd.Timestamp(W.t[i]) + JST)[:16]
    rows = []
    for u, v in T:
        s = u["sig"]
        rows.append(dict(no=u["no"], side=u["side"], entry_jst=jst(u["i"]), entry=round(u["entry"], 3), stop=round(u["stop"], 3),
            target=round(v["target"], 3), band_lo=round(s["lo"], 3), band_hi=round(s["hi"], 3), A_pips=round(s["A"] * 100), stop_pips=round(u["stopd"]),
            with_state=W.keep("with", s), noagainst=W.keep("noagainst", s), hold_exit=jst(u["j"]), hold_how=u["how"], hold_pips=round(u["pips"]),
            tp_exit=jst(v["j"]), tp_how=v["how"], tp_pips=round(v["pips"])))
    r = pd.DataFrame(rows); r.to_csv(HERE / "tables/trades.csv", index=False)
    print(r.to_string(index=False))
    print([(p[0], p[1][0]["no"]) for p in picks])
