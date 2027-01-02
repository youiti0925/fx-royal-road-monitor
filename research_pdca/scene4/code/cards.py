"""python -B cards.py : scene4 cards (12 at random, seed 101) and the last bar. Cut 1 bar after the entry. No outcomes."""
from draw import *
from features import *
from features import closed_index, waves_at, feat
import pickle, textwrap, draw
draw.clock = lambda b: pd.DatetimeIndex(b["start"]) + pd.Timedelta("9h")   # cards use Japan time
clock = draw.clock
TF = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"
CLS = dict(a="a 大きい流れに乗る(日足も4時間足も同じ向き)", b="b 日足は横ばい、4時間足の向きに従う",
           c="c 流れの変わり目(波の向きが崩れ、割れた線に戻った)", x="入らない:流れに逆らう・そろわない")
Q = ["波の向き(ダウ)がはっきり", "支えになる線がある", "上の足と下の足がそろう", "移動平均も同じ向き(記録だけ)", "はっきりした足の形", "損切りの場所がある"]
yn = lambda v: "○" if v else "×"


def info(wtf, p, now=None):
    wb, rtf = B[wtf], RT[wtf]; rb = B[rtf]
    boxes = ST[wtf][1]
    if p is not None:
        x = feat(wtf, p); e, t = x["e"], x["t"]
    else:
        e = now; t = closed_index(wtf, rb["start"][e]); s = ST[wtf][0][t]
        x = dict(wtf=wtf, rtf=rtf, e=e, t=t, a=wb["a"][t], m=MARGIN * wb["a"][t], s=s, q=None, d=s["dir"] if s["dir"] in (1, -1) else 0,
                 tol=TOLK * rb["a"][e-1], dirs=dirs_at(wtf, rb["start"][e]))
    W = Waves(wb)
    for i in range(t + 1): W.step(i)
    x.update(W=W, boxes=boxes, c=rb["c"][e])
    m = x["m"]; s = x["s"]; d = x["d"]; cache = {}
    a0 = max(0, t - LOOK); lines = []
    for price in sorted({v[2] for v in W.big + W.raw if v[1] >= a0 and v[3] <= t and abs(v[2] - x["c"]) <= NEAR * x["a"]}):
        h = history(wb, dict(kind="flat", price=price), t, cache)
        if any(ev[3] != "none" for ev in h["ev"]): lines.append(dict(price=price, **h))
    kept = []
    for l in sorted(lines, key=lambda l: -l["strength"]):
        if all(abs(l["price"] - k["price"]) > 2 * m for k in kept): kept.append(l)
    x["lines"] = kept
    x["slants"] = [dict(sl, **history(wb, sl, t, cache)) for sl in slant_defs(wb, W, t)]
    if p is None:
        push = d and np.isfinite(s["S"]) and (s["E"] - s["S"]) * s["dir"] > 0
        x["fib"] = {f: s["E"] - f * (s["E"] - s["S"]) for f in (.382, .5, .618)} if push else None
        x["pat"] = x["candle"] = None
    else:
        opp = [l["price"] for l in kept if (l["price"] - x["entry"]) * d > x["tol"] and (x["target"] is None or (x["target"] - l["price"]) * d > 0) and abs(l["price"] - x["L"]) > x["tol"]]
        x["opp"] = (min(opp) if d == 1 else max(opp)) if opp else None
    x["round"] = sorted({np.floor(x["c"] * 2) / 2, np.ceil(x["c"] * 2) / 2, round(x.get("L", x["c"]) * 2) / 2})
    c = wb["c"][:t+1]
    x["ma"] = {n: pd.Series(c).rolling(n).mean().values for n in (20, 75)}
    lows = [v[1] for v in W.big if v[0] == "L"]
    x["cycle"] = None
    if len(lows) >= 4:
        q1, med, q3 = np.percentile(np.diff(lows), [25, 50, 75])
        x["cycle"] = dict(n=len(lows) - 1, med=med, q1=q1, q3=q3, last=lows[-1], since=t - lows[-1])
    return x


def pips(a, b):
    return f"{abs(a - b) / .01:.0f} pips"


def pat_name(k, d):
    return dict(DB=("二番底", "二番天井"), IHS=("逆三尊", "三尊"), FLAG=("旗", "旗(下向き)"), TRI=("三角(上が平ら)", "三角(下が平ら)"))[k][0 if d == 1 else 1]


def mark(ax, texts, n, text, xy, dy, color="black", dx=0):
    t = ax.annotate(f"{CIRC[n-1]} {text}".strip(), xy, xytext=(dx, dy), textcoords="offset points", ha="center", va="center", fontsize=28,
                    color=color, zorder=9, bbox=dict(fc="white", ec=color, lw=1.8, alpha=.93),
                    arrowprops=dict(arrowstyle="-", color=color, lw=1.3))
    texts.append((t, 1 if dy >= 0 else -1))


def wave_panel(ax, x, texts):
    wtf, t, W = x["wtf"], x["t"], x["W"]; wb = B[wtf]; m = x["m"]; n = t + 1
    a = max(0, t - 150)
    if x["s"]["dir"] in (1, -1) and len(W.big) >= 3: a = max(0, min(a, W.big[-3][1] - 10), t - 280)
    cyc = x["cycle"]; right = n + max(8, int((n - a) * .05))
    band = None
    if cyc:
        lo, hi = cyc["last"] + cyc["q1"], cyc["last"] + cyc["q3"]
        right = max(right, int(min(hi + 3, t + (t - a) * .35)))
        if hi >= a: band = (max(lo, a), min(hi, right))
    cut = {k: v[:n] for k, v in wb.items()}
    candles(ax, cut, a, n, .8)
    lo_, hi_ = wb["l"][a:n].min(), wb["h"][a:n].max()
    for v in ([x[k] for k in ("stop", "target") if x.get(k) is not None] + ([x["L"]] if x["q"] is not None else [])):
        lo_, hi_ = min(lo_, v), max(hi_, v)
    r = hi_ - lo_
    ax.set_ylim(lo_ - r * .14, hi_ + r * .14); ax.set_xlim(a - 1, right)
    if band:
        ax.axvspan(band[0], band[1], color="#b58ad6", alpha=.22, zorder=0)
        mark(ax, texts, 10, "次の谷?", ((band[0] + band[1]) / 2, lo_ - r * .08), 0, "#6b2c99")
    shown = draw_waves(ax, cut, W, x["boxes"], a, n)
    k = W.big[-1][1]
    q_ = next((v for v in reversed(W.big) if v[1] <= max(a, k)), W.big[-1])
    if len(W.big) >= 2:
        p0, p1 = W.big[-2], W.big[-1]
        xm = max(a + 5, (max(p0[1], a) + p1[1]) / 2)
        ym = p0[2] + (p1[2] - p0[2]) * (xm - p0[1]) / max(p1[1] - p0[1], 1)
        mark(ax, texts, 1, "波", (xm, min(max(ym, lo_), hi_)), 70)
    dd = x["dirs"]
    ax.text(.008, .975, "② 向き  日足=" + WORD[dd["D"]] + "  4時間足=" + WORD[dd["H4"]] + (f"  {TF[wtf]}={WORD[dd[wtf]]}" if wtf not in ("D", "H4") else ""),
            transform=ax.transAxes, va="top", fontsize=28, bbox=dict(fc="#eef4ff", ec="black"), zorder=9)
    # lines
    others = []
    if x["q"] is not None and x["opp"] is not None: others = [l for l in x["lines"] if l["price"] == x["opp"]]
    if x["q"] is None:
        others = [l for l in (max((l for l in x["lines"] if l["price"] < x["c"]), key=lambda l: l["price"], default=None),
                              min((l for l in x["lines"] if l["price"] > x["c"]), key=lambda l: l["price"], default=None)) if l]
    for l in others:
        ax.axhline(l["price"], color="#1f5fd0", lw=2.2, zorder=3.6)
        history_marks(ax, l["ev"], lambda j, p=l["price"]: p, "#1f5fd0", a)
        mark(ax, texts, 3, f"{l['price']:.2f} ●{l['bounce']}×{l['pass']}◇{l['flip']}", (a + (t - a) * .2, l["price"]), 30, "#1f5fd0")
    if x["q"] is not None:
        q, h, L = x["q"], x["hist"], x["L"]
        if q["kind"] == "flat":
            ax.axhline(L, color="#1f5fd0", lw=4, zorder=3.8)
            history_marks(ax, h["ev"], lambda j: L, "#1f5fd0", a)
            mark(ax, texts, 3, f"線{L:.2f} ●{h['bounce']}×{h['pass']}◇{h['flip']}", (a + (t - a) * .42, L), -40 * x["d"], "#1f5fd0")
    for sl in x["slants"]:
        x0 = max(sl["s"], a); col = "#0b7a53" if sl["slope"] > 0 else "#a0103c"
        xs = np.array([x0, t]); ys = price_at(sl, xs)
        ax.plot(xs, ys, "--", color=col, lw=3, zorder=3.7)
        history_marks(ax, sl["ev"], lambda j, sl=sl: price_at(sl, j), col, a)
        y0, y1 = ax.get_ylim()
        for f in (.7, .55, .85, .4, .2, .95):
            xx = x0 + (t - x0) * f
            if y0 < price_at(sl, xx) < y1:
                mark(ax, texts, 4, f"●{sl['bounce']}×{sl['pass']}◇{sl['flip']}", (xx, price_at(sl, xx)), 40, col); break
    if x["fib"]:
        names = {.382: "38.2%", .5: "50%", .618: "61.8%"}
        for f, v in x["fib"].items():
            ax.hlines(v, a + (t - a) * .55, right, color="#8a6d00", lw=2, linestyles=(0, (6, 3)), zorder=3.4)
            ax.text(right - .5, v, names[f], color="#8a6d00", fontsize=21, ha="right", va="bottom", zorder=8)
        mark(ax, texts, 6, "", (a + (t - a) * .57, x["fib"][.5]), 0, "#8a6d00")
    for v in x["round"]:
        if ax.get_ylim()[0] < v < ax.get_ylim()[1]:
            ax.axhline(v, color="#666", lw=1.3, ls=":", zorder=3.2)
    near_r = round(x.get("L", x["c"]) * 2) / 2
    mark(ax, texts, 7, f"{near_r:.2f}", (a + (t - a) * .08, near_r), -30, "#444")
    for nn, col in ((20, "#d98c00"), (75, "#8a2bb0")):
        v = x["ma"][nn]; ax.plot(np.arange(a, n), v[a:n], color=col, lw=2, alpha=.85, zorder=3)
    if np.isfinite(x["ma"][20][t]):
        i = int(a + (t - a) * .72)
        mark(ax, texts, 9, "", (i, x["ma"][20][i]), -75, "#a56a00")
    if x["q"] is not None:
        for v, nm, col in ((x["stop"], "損切り", "#c00000"), (x["entry"], "入る", "#000000"), (x["target"], "利確", "#007a33")):
            if v is None: continue
            ax.hlines(v, t - 3, right, color=col, lw=3.5, zorder=5)
    dates(ax, cut, a, n, daily=(wtf == "D"))
    ax.set_title(f"上の絵:{TF[wtf]}(大きい波)", loc="left", fontsize=29)


def low_panel(ax, x, texts):
    rtf, e = x["rtf"], x["e"]; rb = B[rtf]; tol = x["tol"]
    a = max(0, e - 90); n = min(len(rb["c"]), e + 1)
    pat = x["pat"]
    if pat: a = max(0, min(a, int(min(pat["pts"].values())) + pat["shift"] - 8))
    candles(ax, rb, a, n)
    lo, hi = rb["l"][a:n].min(), rb["h"][a:n].max()
    if x["q"] is not None:
        lo, hi = min(lo, x["L"], x["stop"], x["entry"]), max(hi, x["L"], x["stop"], x["entry"])
        r = hi - lo
        if x["target"] is not None and lo - .6 * r <= x["target"] <= hi + .6 * r: lo, hi = min(lo, x["target"]), max(hi, x["target"])
    r = hi - lo; right = n + int((n - a) * .3)
    ax.set_ylim(lo - r * .2, hi + r * .2); ax.set_xlim(a - 1, right)
    inside = lambda v: ax.get_ylim()[0] < v < ax.get_ylim()[1]
    if x["q"] is not None:
        q, L, d = x["q"], x["L"], x["d"]
        ax.axhspan(L - tol, L + tol, color="#1f5fd0", alpha=.18, zorder=0)
        ax.axhline(L, color="#1f5fd0", lw=4, zorder=3)
        mark(ax, texts, 4 if q["kind"] == "slant" else 3, f"線 {L:.2f}", (a + (n - a) * .12, L), -45 * d, "#1f5fd0")
        if x["fib"]:
            for f, v in x["fib"].items():
                if inside(v):
                    ax.axhline(v, color="#8a6d00", lw=1.8, ls=(0, (6, 3)), zorder=2.5)
                    ax.text(a, v, f"⑥{f*100:g}%", color="#8a6d00", fontsize=24, va="bottom")
        if inside(round(L * 2) / 2): ax.axhline(round(L * 2) / 2, color="#666", lw=1.6, ls=":", zorder=2.5)
        entry, stop, tg = x["entry"], x["stop"], x["target"]
        for v, txt, col, dy in ((entry, f"入る {entry:.2f}", "#000000", 26 * d), (stop, f"損切り {stop:.2f}", "#c00000", -10 * d),
                                (tg, None if tg is None else f"利確 {tg:.2f}", "#007a33", 10 * d)):
            if v is None: continue
            if inside(v):
                ax.hlines(v, e, right, color=col, lw=4, zorder=5)
                mark(ax, texts, 12, txt, (e + (right - e) * .6, v), dy, col)
            else:
                ax.text(.99, .985 if d == 1 else .015, f"⑫ {txt} は{'上' if d == 1 else '下'}の外", transform=ax.transAxes, ha="right", va="top" if d == 1 else "bottom",
                        color=col, fontsize=26, bbox=dict(fc="white", ec=col), zorder=9)
        if x["opp"] is not None and inside(x["opp"]):
            ax.hlines(x["opp"], e, right, color="#1f5fd0", lw=2.5, linestyles="--", zorder=4)
            mark(ax, texts, 3, f"反対 {x['opp']:.2f}", (e + (right - e) * .2, x["opp"]), 20 * d, "#1f5fd0")
        tip = rb["l"][e] if d == 1 else rb["h"][e]
        ax.annotate("", (e, tip - d * r * .02), (e, tip - d * r * .11), arrowprops=dict(arrowstyle="-|>", lw=3, color="black"), zorder=9)
        mark(ax, texts, 8, x["candle"] or "形の名は無し", (e, tip - d * r * .11), -28 * d, "#000000", dx=-110)
        ax.axvline(e, color="black", lw=1, alpha=.4)
        # timing candidates (owner has not chosen): only those inside the bounce window and already drawn
        stack = {}
        for k, col in (("A", "#d9342b"), ("B", "#7a2bb0"), ("C", "#0b7a53")):
            sig = SIG[rtf][k, d]
            for i in sig[(sig >= x["touch"]) & (sig < n) & (sig <= x["touch"] + NR)]:
                stack[int(i)] = stack.get(int(i), 0) + 1
                y = (rb["l"][i] if d == 1 else rb["h"][i]) - d * r * (.11 + .065 * stack[int(i)])
                ax.text(i, y, k, color="white", fontsize=22, ha="center", va="center", zorder=10, bbox=dict(boxstyle="circle,pad=.15", fc=col, ec="none"))
        if pat:
            sh, pts = pat["shift"], pat["pts"]; det = shapes(x["wtf"], rtf, d).L
            zig = [(int(j) + sh, d * (det.h[int(j)] if k.startswith("N") else det.l[int(j)])) for k, j in sorted(pts.items(), key=lambda kv: kv[1])]
            ax.plot(*zip(*zig), "o-", color="#b0007a", lw=3, ms=11, zorder=6)
            xs = np.arange(zig[0][0], pat["t"] + sh + 2); neck = d * np.array([pat["line"](j - sh) for j in xs])
            ax.plot(xs, neck, color="#b0007a", lw=4, zorder=6)
            mark(ax, texts, 5, pat_name(pat["pattern"], d), (xs[len(xs) // 2], neck[len(xs) // 2]), 60 * d, "#b0007a")
    else:
        for l in x["lines"]:
            if inside(l["price"]):
                ax.axhspan(l["price"] - tol, l["price"] + tol, color="#1f5fd0", alpha=.12)
                ax.axhline(l["price"], color="#1f5fd0", lw=3, zorder=3)
                mark(ax, texts, 3, f"線 {l['price']:.2f}", (a + (n - a) * .15, l["price"]), 26, "#1f5fd0")
        for v in x["round"]:
            if inside(v): ax.axhline(v, color="#666", lw=1.6, ls=":")
        ax.plot(e + .8, x["c"], "<", ms=20, color="black", zorder=7)
    dates(ax, {k: v[:n] for k, v in rb.items()}, a, n)
    ax.set_title(f"下の絵:{TF[rtf]}(線での反応)" + ("。右はし=入る足(その後は描かない)" if x["q"] is not None else "。右はしが「今」"), loc="left", fontsize=33)


def waveline(x):
    s = x["s"]; t = x["t"]; out = f"{TF[x['wtf']]}の波は{WORD[s['dir']]}。"
    if s["box"]:
        bx = [b for b in x["boxes"] if b["start"] <= t and (b["end"] is None or b["end"] > t)][-1]
        return out + f"箱 {bx['bot']:.2f}〜{bx['top']:.2f}円の中。"
    if s["dir"] in (1, -1) and np.isfinite(s["S"]) and s["E"] != s["S"]:
        dp = (s["E"] - x["c"]) / (s["E"] - s["S"])
        out += f"{s['S']:.2f}→{s['E']:.2f}" + (f"の{'押し' if s['dir'] == 1 else '戻り'} 深さ{dp*100:.0f}%。" if 0 <= dp <= 1.2 else "の端より先。")
    return out


def common(x, L):
    """lines ⑨⑩ shared by both kinds of card."""
    wtf, t = x["wtf"], x["t"]; ma = x["ma"][20]
    nine = f"移動平均20本:{'上向き' if ma[t] > ma[t-5] else '下向き'}。値段はその{'上' if x['c'] > ma[t] else '下'}(補助)。"
    cy = x["cycle"]
    if cy:
        lo, hi = cy["last"] + cy["q1"] - t, cy["last"] + cy["q3"] - t
        ten = f"周期(意味は未確認):前の谷から{cy['since']}本。" + (f"次の谷は あと{max(0, lo):.0f}〜{hi:.0f}本?" if hi > 0 else "いつもの長さは過ぎた。")
    else:
        ten = "周期:数えるだけの谷が無い。"
    return nine, ten


def readout(x):
    s, t, m, d = x["s"], x["t"], x["m"], x["d"]; o = []
    o.append("① " + waveline(x))
    o.append(f"② 日足 {WORD[x['dirs']['D']]} / 4時間足 {WORD[x['dirs']['H4']]}" + (f" / {TF[x['wtf']]} {WORD[x['dirs'][x['wtf']]]}" if x['wtf'] not in ("D", "H4") else ""))
    if x["q"] is None:
        parts = []
        for nm, ls, f in (("上", [l for l in x["lines"] if l["price"] > x["c"]], min), ("下", [l for l in x["lines"] if l["price"] < x["c"]], max)):
            if ls:
                l = f(ls, key=lambda l: l["price"]); parts.append(f"{nm} {l['price']:.2f}円({pips(l['price'], x['c'])}) ●{l['bounce']}×{l['pass']}◇{l['flip']}")
            else: parts.append(f"{nm}の近くは無い")
        o.append("③ 横の線:" + " / ".join(parts))
    else:
        h = x["hist"]
        o.append(f"③ 入る線 {x['L']:.2f}円({'斜め' if x['q']['kind'] == 'slant' else '横'})●{h['bounce']} ×{h['pass']} ◇{h['flip']}" + (f"。先に反対の線 {x['opp']:.2f}円" if x["opp"] is not None else ""))
    o.append("④ 斜めの線:" + (" / ".join(f"{'安値' if sl['slope'] > 0 else '高値'}の線 今{price_at(sl, t):.2f}" + ("(遠い)" if abs(price_at(sl, t) - x["c"]) > NEAR * x["a"] else "") for sl in x["slants"]) if x["slants"] else "無い"))
    o.append("⑤ 形:" + (f"{pat_name(x['pat']['pattern'], d)}。首の線を抜けた" if x["pat"] else "無い" if x["q"] is not None else "入る所が無いので調べない"))
    if x["fib"]:
        ov = [f"{f*100:g}%" for f, v in x["fib"].items() if x.get("L") is not None and abs(x["L"] - v) <= m]
        o.append("⑥ フィボ:" + " / ".join(f"{v:.2f}" for v in x["fib"].values()) + (f"。線と重なる {'・'.join(ov)}" if ov else "。線と重ならない" if x["q"] is not None else ""))
    else:
        o.append("⑥ フィボ:無い(波がレンジ、または入る向きと違う)")
    L = x.get("L", x["c"]); r = round(L * 2) / 2
    o.append(f"⑦ キリ番 {r:.2f}円:{pips(L, r)}" + ("(重なる)" if abs(L - r) <= .10 else "(重ならない)"))
    nine, ten = common(x, L)
    if x["q"] is not None:
        rb = B[x["rtf"]]; e = x["e"]
        o.append(f"⑧ 足:{x['candle'] or '形の名は無し'}。線まで " + ("届いた" if x["short"] < .005 else f"あと{x['short']*100:.0f} pips(青い帯の中)"))
    else:
        o.append("⑧ 足:線で反応した足は無い")
    o += ["⑨ " + nine, "⑩ " + ten]
    if x["q"] is not None:
        g = x["g3"]
        o.append(f"⑪ 三つの根拠 {x['n3']}/3:フィボ{yn(g['fib'])} 形{yn(g['pat'])} 入れ替わった線{yn(g['flip'])}")
        txt = f"⑫ 入る {x['entry']:.2f} / 損切り {x['stop']:.2f}({pips(x['entry'], x['stop'])})"
        txt += f" / 利確 {x['target']:.2f}({pips(x['target'], x['entry'])})" if x["target"] is not None else " / 利確 無い(前の端を超えた)"
        o.append(txt)
        o.append("　 利確÷損切り = " + (f"{x['rr']:.1f}倍" + (" ○" if x["rr"] >= 2 else " ×(2倍に足りない)") if x["target"] is not None else "出せない ×"))
        o.append("　 日足の大きい山谷:" + (f"{x['wall'][1]:.2f}円が{x['wall'][0]*100:.0f} pips先" + ("。近すぎる ×" if x["wall_near"] else "。離れている ○") if x["wall"] else "無い ○"))
        o.append("6つの確認:" + "  ".join(f"{i+1}{yn(v)}" for i, v in enumerate(x["k50"])))
        o.append("　 (" + " / ".join(f"{i+1}{q}" for i, q in enumerate(Q[:3])) + ")")
        o.append("　 (" + " / ".join(f"{i+4}{q}" for i, q in enumerate(Q[3:])) + ")")
        sig = []
        for k in "ABC":
            i = x["msa_" + k]
            sig.append(f"{k}:" + ("入る足までには出ていない" if i is None or i > x["e"] else "入る足と同じ" if i == x["e"] else f"{x['e'] - i}本前"))
        o.append("入るタイミングの合図 A/B/C(未確定) " + "  ".join(sig))
        fail = [n for n, v in (("流れ", x["cls"] == "x"), ("6つの確認", not x["k50_ok"]), ("根拠2つ未満", x["n3"] < 2), ("利確2倍未満", not x["rr"] >= 2), ("上の壁", x["wall_near"])) if v]
        o.append("全部の条件:" + ("通る" if not fail else "通らない(" + "・".join(fail) + ")"))
    else:
        o.append("⑪ 三つの根拠:入る所が無いので数えない")
        o.append("⑫ 入る・損切り・利確:無い")
        hit = []
        for k in "ABC":
            for dd, nm in ((1, "買い"), (-1, "売り")):
                sig = SIG[x["rtf"]][k, dd]
                n_ = sig[(sig <= x["e"]) & (sig >= x["e"] - NR)]
                if len(n_): hit.append(f"{k}{nm}({x['e'] - int(n_[-1])}本前)")
        o.append("入るタイミングの合図 A/B/C(未確定) 直前16本:" + (" ".join(hit) or "無い"))
    return o


KEYS = ["① 太黒=大きい波", "　 細青=小さい波", "　 灰の箱=横ばい", "② 上の足の向き", "③ 青線=横の線", "　 ●跳ね返り", "　 ×突き抜け", "　 ◇逆から", "　 青い帯=線の近く",
        "④ 緑/赤点線=斜め", "⑤ 桃色=形", "⑥ 茶点線=フィボ", "⑦ 灰点=キリ番", "⑧ 矢印=反応の足", "⑨ 橙=平均20本", "　 紫=平均75本", "⑩ 紫の帯=周期",
        "⑪ 根拠の数(下)", "⑫ 黒=入る", "　 赤=損切り", "　 緑=利確", "A B C=入る合図", "　 (未確定)"]


def card(x, name, title, lead):
    lines = []
    for s in readout(x):
        for k, w_ in enumerate(textwrap.wrap(s, 62, drop_whitespace=False)):
            lines.append(("　 " if k else "") + w_)
    lead_w = textwrap.wrap(lead, 50)
    top, h_w, h_l = 3.0, 13.0, 12.0
    h = top + h_w + h_l + 2.4 + .8 * len(lead_w) + .66 * len(lines) + 1.0
    w = 30
    fig = plt.figure(figsize=(w, h))
    Y = lambda inch: 1 - inch / h
    fig.text(.5, Y(.2), BANNER, ha="center", va="top", fontsize=36, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, Y(1.15), title, va="top", fontsize=40)
    fig.text(.02, Y(2.05), "①〜⑫は絵と下の文で同じ。時刻は日本時間。", va="top", fontsize=30)
    ax1 = fig.add_axes([.05, Y(top + h_w), .755, h_w / h])
    ax2 = fig.add_axes([.05, Y(top + h_w + 1.4 + h_l), .755, h_l / h])
    for i, k in enumerate(KEYS):
        fig.text(.815, Y(top + i * .78), k, va="top", fontsize=30)
    texts = []
    wave_panel(ax1, x, texts); low_panel(ax2, x, texts)
    y = top + h_w + 1.4 + h_l + 1.0
    for s in lead_w:
        fig.text(.025, Y(y), s, va="top", fontsize=40, color="#00306e"); y += .8
    y += .25
    for s in lines:
        fig.text(.025, Y(y), s, va="top", fontsize=34); y += .66
    nudge(fig, texts, 24)
    fig.savefig(OUT / name, dpi=60); plt.close(fig)
    return lines


def lead_of(x):
    d = x["d"]; word = "買い" if d == 1 else "売り"
    how = "割れた線に戻って、また離れた" if x["broken"] else "線の所で止まって、戻り始めた"
    return f"{CLS[x['cls']]}。{how} → {word}の候補。"


if __name__ == "__main__":
    log = []
    E = pd.read_csv(HERE / "tables/entries_new.csv")
    ENT = {w: pickle.load(open(SCRATCH / f"s4_new_{w}.pkl", "rb"))[1] for w in ("D", "H4", "H1", "M15")}
    rb = B["M15"]; now = len(rb["c"]) - 1
    x = info("H4", None, now=now); s = x["s"]; why = []
    D_, H_ = x["dirs"]["D"], x["dirs"]["H4"]
    recent = E[(E.wtf == "H4") & (E.entry_bar >= now - NR)]
    if D_ != H_: why.append(f"日足は{WORD[D_]}、4時間足は{WORD[H_]}で、そろっていない")
    near = min(x["lines"], key=lambda l: abs(l["price"] - x["c"]), default=None)
    if near is not None:
        dist = abs(x["c"] - near["price"])
        why.append(f"近い線 {near['price']:.2f}円まで{pips(x['c'], near['price'])}" + ("(青い帯の外)" if dist > x["tol"] else "。反発の足がまだ無い"))
    why.append("入る所は直前16本に" + (f"{len(recent)}回出た({'・'.join('区分' + c if c != 'x' else '区分なし' for c in recent.cls)})が、今の足では出ていない" if len(recent) else "出ていない"))
    when = clock(rb)[now]
    lead = "今は入る所ではない。" + "。".join(why) + "。"
    lines = card(x, "card_00_now.png", f"今の読み:{when.year}年{when.month}月{when.day}日 {when.hour}:{when.minute:02d}(データの最後の足 {x['c']:.2f}円)", lead)
    log += ["card_00_now.png", lead] + lines
    rng = np.random.default_rng(101)
    big, small = E.wtf.isin(["D", "H4"]), E.wtf.isin(["H1", "M15"])
    rows = []; n = 0
    for mask, k in (((E.cls == "a") & big, 4), ((E.cls == "a") & small, 4), (E.cls == "b", 2), (E.cls == "c", 2)):
        pool = E[mask].sort_values(["time", "wtf"]).reset_index(drop=True)
        for i in sorted(rng.choice(len(pool), k, replace=False)):
            r = pool.iloc[int(i)]; n += 1
            p = [p for p in ENT[r.wtf] if p["entry"] == r.entry_bar and p["edir"] == r.d and p["r"] == r.touch_bar][0]
            x = info(r.wtf, p)
            assert x["cls"] == r.cls
            dt = clock(B[x["rtf"]])[x["e"]]
            title = f"場面{n} 区分{x['cls']}({'大きい' if r.wtf in ('D', 'H4') else '小さい'}):{dt.year}年{dt.month}月{dt.day}日 {TF[r.wtf]}の波 → {TF[x['rtf']]}で{'買い' if x['d'] == 1 else '売り'}"
            lead = lead_of(x); name = f"card_{n:02d}.png"
            lines = card(x, name, title, lead)
            log += [name, title, lead] + lines
            rows.append(dict(card=n, cls=x["cls"], wave=r.wtf, time_jst=str(dt), dir=x["d"], mirror=x["mirror"], out=x["out"], line=round(x["L"], 3), line_type=x["q"]["kind"],
                             short_pips=round(x["short"] * 100, 1), entry=x["entry"], stop=round(x["stop"], 3), target=x["target"], rr=round(x["rr"], 2), grounds=x["n3"], k50_ok=x["k50_ok"],
                             wall_near=x["wall_near"], turn=x["turn"], turn_age=x["turn_age"], candle=x["candle"], pattern=x["pat"]["pattern"] if x["pat"] else ""))
            print(name, flush=True)
    pd.DataFrame(rows).to_csv(HERE / "tables/cards.csv", index=False)
    (SCRATCH / "s4_cards_text.txt").write_text("\n".join(log))
    print(pd.DataFrame(rows).T.to_string())
