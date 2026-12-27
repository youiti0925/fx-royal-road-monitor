"""python -B cards.py : full-reading cards (10 drawn at random, seed 99) and the card for the last bar. No outcomes."""
from draw import *
import pickle, os, textwrap
sys.path.insert(0, str(HERE / "code/dw"))
import data as DW, scan as SC, filters as FL

B = all_bars()
m1 = own.load(); m1 = m1[m1.t >= T0].reset_index(drop=True)
assert m1.t.max() < T1
m1 = m1.rename(columns=dict(BidOpen="o", BidHigh="h", BidLow="l", BidClose="c", AskClose="ac"))[["t", "o", "h", "l", "c", "ac"]]
MK = DW.Market(m1=m1)
TF = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足", M5="5分足")
RT = dict(D="M15", H4="M15", H1="M5", M15="M5")
ST = {(tf, v): wave_states(B[tf], v) for tf in ("D", "H4", "H1", "M15") for v in ("V2",)}
ENT = {v: pickle.load(open(SCRATCH / f"entries_{v}.pkl", "rb")) for v in ("V1", "V2")}
SHAPES = {}
import draw
draw.clock = lambda b: pd.DatetimeIndex(b["start"]) + pd.Timedelta("9h")   # cards use Japan time
clock = draw.clock
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"


class NoNews:
    def near(self, *a): return False
    def untimed_day(self, *a): return False


def shapes(wtf, rtf, d):
    if (wtf, rtf, d) not in SHAPES:
        SHAPES[wtf, rtf, d] = SC.Shapes(MK, wtf, rtf, d, dict(SC.P), NoNews())
    return SHAPES[wtf, rtf, d]


def closed_index(wtf, when):
    """last bar of wtf closed at or before `when`."""
    return int(np.searchsorted(B[wtf]["end"], when, side="right") - 1)


def pattern(wtf, rtf, d, e, push_end):
    """reversal / continuation shape whose neckline was broken by a body close shortly before bar e (ltf)."""
    sh = shapes(wtf, rtf, d); L = sh.L; rb = B[rtf]
    j = int(np.searchsorted(L.t, rb["start"][e]))            # same bar in the detector's frame
    a0 = max(0, j - 1500)
    if np.isfinite(push_end):
        hit = np.flatnonzero((L.h[a0:j] >= d * push_end - 1e-9))
        top = a0 + int(hit[-1]) if len(hit) else a0 + int(np.argmax(L.h[a0:j]))
    else:
        top = max(0, j - 200) + int(np.argmax(L.h[max(0, j - 200):j]))
    if j - top < 8: return None
    low = top + 1 + int(np.argmin(L.l[top + 1:j + 1]))
    for t in range(j - 1, max(low + 1, j - NR) - 1, -1):
        if not sh.cont(t): continue                          # K28: next bar continues (t+1 <= entry bar)
        for f in (sh.inverse_hs, sh.double_bottoms, sh.continuation):
            h = f(t, top, low)
            if h: return dict(h, t=t, shift=e - j)
    return None


def pat_name(k, d):
    return dict(DB=("二番底", "二番天井"), IHS=("逆三尊", "三尊"), FLAG=("旗", "旗(下向き)"), TRI=("三角(上が平ら)", "三角(下が平ら)"))[k][0 if d == 1 else 1]


def candle_name(wtf, rtf, d, e):
    sh = shapes(wtf, rtf, d); L = sh.L
    j = int(np.searchsorted(L.t, B[rtf]["start"][e]))
    n = FL.candle(L, j)
    if d == -1: n = {"大陽線": "大陰線"}.get(n, n)
    body = abs(L.c[j] - L.o[j]) / L.a[j-1]
    return n, float(body)


def info(wtf, p, variant="V2", now=None):
    """everything known at the entry bar (or at bar `now` of the lower frame)."""
    wb, rtf = B[wtf], RT[wtf]; rb = B[rtf]
    st, boxes = ST[wtf, "V2"]
    e = p["entry"] if now is None else now
    t = closed_index(wtf, rb["start"][e])
    W = Waves(wb)
    for i in range(t + 1): W.step(i)
    a = wb["a"][t]; m = MARGIN * a; s = st[t]
    x = dict(wtf=wtf, rtf=rtf, e=e, t=t, W=W, a=a, m=m, s=s, boxes=boxes, c=rb["c"][e])
    x["dirs"] = {}
    for tf in ("D", "H4", wtf):
        x["dirs"][tf] = ST[tf, "V2"][0][closed_index(tf, rb["start"][e])]["dir"]
    cache = {}
    if p is not None:
        q = p["q"]; d = p["edir"]; L = price_at(q, t)
        x.update(d=d, q=q, L=L, hist=history(wb, q, t, cache), entry=rb["c"][e], stop=L - d * m, mirror=p["mirror"], out=p["out"], touch=p["r"], short=p["short"])
    else:
        d = s["dir"] if s["dir"] in (1, -1) else 0
        x.update(d=d, q=None)
    # horizontal lines with history around the current price
    a0 = max(0, t - LOOK)
    lines = []
    for price in sorted({v[2] for v in W.big + W.raw if v[1] >= a0 and v[3] <= t and abs(v[2] - x["c"]) <= NEAR * a}):
        h = history(wb, dict(kind="flat", price=price), t, cache)
        if any(ev[3] != "none" for ev in h["ev"]):
            lines.append(dict(price=price, **h))
    kept = []
    for l in sorted(lines, key=lambda l: -l["strength"]):
        if all(abs(l["price"] - k["price"]) > 2 * m for k in kept): kept.append(l)
    x["lines"] = kept
    x["slants"] = [dict(sl, **history(wb, sl, t, cache)) for sl in slant_defs(wb, W, t)]
    push = np.isfinite(s["S"]) and (s["E"] - s["S"]) * s["dir"] > 0 and s["dir"] in (1, -1)
    x["fib"] = {f: s["E"] - f * (s["E"] - s["S"]) for f in (.382, .5, .618)} if push and (d == s["dir"] or d == 0) else None
    px = x.get("L", x["c"])
    x["round"] = sorted({np.floor(x["c"] * 2) / 2, np.ceil(x["c"] * 2) / 2, round(px * 2) / 2})
    c = wb["c"][:t+1]
    x["ma"] = {n: pd.Series(c).rolling(n).mean().values for n in (20, 75)}
    lows = [v[1] for v in W.big if v[0] == "L"]
    iv = np.diff(lows)
    x["cycle"] = None
    if len(iv) >= 3:
        q1, med, q3 = np.percentile(iv, [25, 50, 75])
        x["cycle"] = dict(n=len(iv), med=med, q1=q1, q3=q3, last=lows[-1], since=t - lows[-1])
    x["pat"] = x["candle"] = None
    if p is not None:
        push_end = s["E"] if push and s["dir"] == d else np.nan
        x["pat"] = pattern(wtf, rtf, d, e, push_end)
        x["candle"] = candle_name(wtf, rtf, d, e)
        # target: previous extreme of the push; else the latest extreme in the trade direction
        ext = s["E"] if push and s["dir"] == d else (rb["h"] if d == 1 else rb["l"])[max(0, e - 200):e].__getattribute__("max" if d == 1 else "min")()
        x["target"] = ext if (ext - x["entry"]) * d > 0 else None
        opp = [l["price"] for l in kept if (l["price"] - x["entry"]) * d > m and (x["target"] is None or (x["target"] - l["price"]) * d > m)]
        x["opp"] = (min(opp) if d == 1 else max(opp)) if opp else None
        # K10: a daily swing level within ATR x3 ahead
        dt = closed_index("D", rb["start"][e]); Wd = Waves(B["D"])
        for i in range(dt + 1): Wd.step(i)
        wall = [v[2] for v in Wd.big + Wd.raw if v[3] <= dt and 0 < (v[2] - x["entry"]) * d <= 3 * a]
        x["wall"] = (min(wall) if d == 1 else max(wall)) if wall else None
        g = []
        h = x["hist"]
        g.append(("大きい波の向き", s["dir"] == d))
        g.append(("日足と4時間足も同じ向き", x["dirs"]["D"] == d and x["dirs"]["H4"] == d))
        g.append(("過去に跳ね返った線", h["bounce"] + h["flip"] >= 1))
        g.append(("斜めの線がここ", q["kind"] == "slant" or any(abs(price_at(sl, t) - L) <= 2 * m for sl in x["slants"])))
        g.append(("フィボが線に重なる", bool(x["fib"]) and any(abs(L - v) <= m for v in x["fib"].values())))
        g.append(("キリのいい値段", abs(L - round(L * 2) / 2) <= min(m, .10)))
        g.append(("形(首を抜けた)", x["pat"] is not None))
        g.append(("ろうそくの形", bool(x["candle"][0])))
        ma = x["ma"][20]
        g.append(("移動平均の傾き", bool(np.isfinite(ma[t]) and (ma[t] - ma[t-5]) * d > 0)))
        x["grounds"] = g
        inzone = bool(x["fib"]) and min(x["fib"][.5], x["fib"][.618]) - m <= L <= max(x["fib"][.5], x["fib"][.618]) + m
        x["triple"] = [("フィボ50〜61.8%", inzone), ("反転の形", x["pat"] is not None and x["pat"]["pattern"] in ("DB", "IHS")),
                       ("役割が入れ替わった線", h["flip"] >= 1)]
    return x


def pips(a, b):
    return f"{abs(a - b) / .01:.0f} pips"


def readout(x):
    wtf, s, t, m = x["wtf"], x["s"], x["t"], x["m"]
    d = x["d"]; W = x["W"]; out = []
    big = WORD[s["dir"]]
    one = f"大きい波({TF[wtf]})は{big}。"
    if s["box"]:
        bx = [b for b in x["boxes"] if b["start"] <= t and (b["end"] is None or b["end"] > t)][-1]
        one += f"横ばいの箱 {bx['bot']:.2f}〜{bx['top']:.2f}円の中。"
    elif s["dir"] in (1, -1) and np.isfinite(s["S"]) and s["E"] != s["S"]:
        dp = (s["E"] - x["c"]) / (s["E"] - s["S"])
        if 0 <= dp <= 1.2: one += f"大きい波 {s['S']:.2f}→{s['E']:.2f} の{'押し' if s['dir'] == 1 else '戻り'}で、深さ {dp*100:.0f}%。"
        else: one += f"大きい波 {s['S']:.2f}→{s['E']:.2f} の端より先へ出ている。"
    k = W.big[-1][1]
    n_small = len([v for v in W.raw if v[1] > k])
    out.append(one + f"今の大きい波の中の小さい山と谷は {n_small} 個。")
    dd = x["dirs"]
    agree = len({dd["D"], dd["H4"], dd[wtf]}) == 1 and dd[wtf] in (1, -1)
    out.append(f"向き:日足 {WORD[dd['D']]} / 4時間足 {WORD[dd['H4']]}" + (f" / {TF[wtf]} {WORD[dd[wtf]]}" if wtf not in ("D", "H4") else "") +
               (" → そろっている。" if agree else " → そろっていない。"))
    if x["q"] is not None:
        h = x["hist"]; kind = "斜めの線" if x["q"]["kind"] == "slant" else "横の線"
        under = "下" if d == 1 else "上"
        out.append(f"{under}の{kind} {x['L']:.2f}円:過去に跳ね返り {h['bounce']}回・突き抜け {h['pass']}回・逆から跳ね返り {h['flip']}回。")
    else:
        below = [l for l in x["lines"] if l["price"] < x["c"]]; above = [l for l in x["lines"] if l["price"] > x["c"]]
        txt = []
        for nm, ls, f in (("上", above, min), ("下", below, max)):
            if ls:
                l = f(ls, key=lambda l: l["price"])
                txt.append(f"{nm}は {l['price']:.2f}円({pips(l['price'], x['c'])}先。●{l['bounce']} ×{l['pass']} ◇{l['flip']})")
            else: txt.append(f"{nm}の近くに線はない")
        out.append("近い横の線:" + " / ".join(txt) + "。")
    if x["slants"]:
        out.append("斜めの線:" + " / ".join(f"{'安値' if sl['slope'] > 0 else '高値'}を結ぶ線は今 {price_at(sl, t):.2f}円(●{sl['bounce']} ×{sl['pass']} ◇{sl['flip']}" + (")" if abs(price_at(sl, t) - x["c"]) <= NEAR * x["a"] else "。今の値段から遠く、この場面では使えない)") for sl in x["slants"]) + "。チャネル(平行な2本)は作っていない。")
    else:
        out.append("斜めの線:この場面には無い(条件に合う線が引けない)。")
    if x["pat"]:
        out.append(f"形:{TF[x['rtf']]}で{pat_name(x['pat']['pattern'], d)}。首の線を終値で抜けた。")
    elif x["q"] is not None:
        out.append("形:この場面には無い(二番底/天井・三尊/逆三尊・旗・三角を探した。ウェッジと左右対称の三角は探していない)。")
    else:
        out.append("形:入る所が無いので調べていない。")
    if x["fib"]:
        L = x.get("L")
        ov = [f"{f*100:.1f}%" for f, v in x["fib"].items() if L is not None and abs(L - v) <= m]
        out.append("フィボ:38.2%={:.2f} / 50%={:.2f} / 61.8%={:.2f}円。".format(*x["fib"].values()) +
                   (f"線と重なるのは {'・'.join(ov)}。" if ov else ("線とは重ならない。" if L is not None else "")))
    else:
        out.append("フィボ:この場面では引かない(大きい波の向きが、入る向きと合っていないか、向きが無い)。")
    L = x.get("L", x["c"]); r = round(L * 2) / 2
    out.append(f"キリのいい値段:近いのは {r:.2f}円({'線' if x['q'] is not None else '今'}から {pips(L, r)})。" + ("重なっている(10 pips 以内)。" if abs(L - r) <= min(m, .10) else "重なっていない。"))
    if x["q"] is not None:
        n, body = x["candle"]
        out.append(f"ろうそく:" + (f"{n}。" if n else "名前の付く形は無い(向きの色で線の外へ戻っただけ)。") + f"実体はいつもの値幅の {body:.1f} 倍。")
    else:
        out.append("ろうそく:線で反応した足は無い。")
    ma20, ma75 = x["ma"][20], x["ma"][75]
    sl = "上向き" if ma20[t] > ma20[t-5] else "下向き"
    side = "上" if x["c"] > ma20[t] else "下"
    txt = f"移動平均({TF[wtf]}の20本):{sl}で、今の値段はその{side}。"
    if np.isfinite(ma75[t]): txt += f"75本は{'上向き' if ma75[t] > ma75[t-5] else '下向き'}。"
    out.append(txt + "本数は AI の仮定。向きを決めるのには使わない。")
    cy = x["cycle"]
    if cy:
        unit = TF[wtf]
        lo, hi = cy["last"] + cy["q1"] - t, cy["last"] + cy["q3"] - t
        nxt = f"あと {max(0, lo):.0f}〜{hi:.0f} 本の間" if hi > 0 else "その時期はもう過ぎている"
        out.append(f"周期(意味は未確認):大きい谷から谷は真ん中で {cy['med']:.0f} 本({unit}、{cy['n']}回分)。今は前の谷から {cy['since']} 本。同じ長さなら次の谷は{nxt}。")
    else:
        out.append("周期(意味は未確認):大きい谷が少なくて数えられない。")
    if x["q"] is not None:
        yes = [n for n, v in x["grounds"] if v]; no = [n for n, v in x["grounds"] if not v]
        tri = sum(v for _, v in x["triple"])
        out.append(f"重なった根拠は {len(yes)} 個:{'、'.join(yes)}。\n　　無い物:{'、'.join(no) or 'なし'}。資料の「トリプル根拠」(フィボ・形・入れ替わった線)は 3 つ中 {tri} つ。")
        e, sp, tg = x["entry"], x["stop"], x["target"]
        txt = f"入る {e:.2f}円 / 損切り {sp:.2f}円(線の外 {pips(x['L'], sp)}、入る所から {pips(e, sp)}) / "
        if tg is not None:
            rr = abs(tg - e) / max(abs(e - sp), 1e-9)
            txt += f"利確 {tg:.2f}円(前の{'高値' if d == 1 else '安値'}、{pips(tg, e)}) = 損切りの {rr:.1f} 倍" + ("(資料の2倍に足りない)" if rr < 2 else "") + "。"
        else:
            txt += "利確:前の高値(安値)はもう超えていて、置けない。"
        if x["opp"] is not None: txt += f"\n　　途中に反対の線 {x['opp']:.2f}円({pips(x['opp'], e)}先)。"
        if x["wall"] is not None: txt += f"\n　　日足の山谷 {x['wall']:.2f}円が {pips(x['wall'], e)}先にある(資料では、近すぎる時は見送り)。"
        if (x["c"] - sp) * d <= 0: txt += "\n　　注意:損切りの場所が入る値段の内側にある。"
        txt += "\n　　資料の見送り条件(利確が損切りの2倍未満、すぐ先の日足の壁)は、まだ入る所の選び方に入れていない。"
        out.append(txt)
    else:
        out.append("")
        out.append("")
    return out


def sentence(x):
    d, s, t = x["d"], x["s"], x["t"]
    e, sp, tg = x["entry"], x["stop"], x["target"]
    under = "下" if d == 1 else "上"; h = x["hist"]
    cn = x["candle"][0] or ("陽線" if d == 1 else "陰線")
    if x["mirror"]:
        head = f"前の向きと逆に{under if False else ('上' if d == 1 else '下')}へ割れた線まで値段が戻り、そこで{cn}が出て離れた → {'上' if d == 1 else '下'}の根拠。"
    else:
        dp = (s["E"] - x["L"]) / (s["E"] - s["S"]) * 100
        head = f"大きい波は{WORD[d]}。今は{'押し' if d == 1 else '戻り'}で、線のある場所は深さ {dp:.0f}% の所。{under}に、過去 {h['bounce'] + h['flip']} 回跳ね返った線(うち逆から {h['flip']} 回)。"
        head += "一度抜けた後、戻って触れて離れた。" if x["out"] == "flip" else f"そこで{cn}が出て戻った。"
    tail = f"損切りは線の外 {pips(x['L'], sp)}、" + (f"利確は前の{'高値' if d == 1 else '安値'} {pips(tg, e)}。" if tg is not None else "利確は置けない。")
    if x["short"] > 0: tail += f"注意:値段は線そのものには届いていない({x['short']/.01:.0f} pips 手前。線の幅の端に触れただけ)。"
    return head + tail


def mark(ax, texts, n, text, xy, dy, color="black", dx=0):
    t = ax.annotate(f"{CIRC[n-1]} {text}", xy, xytext=(dx, dy), textcoords="offset points", ha="center", va="center", fontsize=23,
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
        mark(ax, texts, 10, "次の谷の時期(周期は未確認)", ((band[0] + band[1]) / 2, lo_ - r * .08), 0, "#6b2c99")
    shown = draw_waves(ax, cut, W, x["boxes"], a, n)
    k = W.big[-1][1]
    q_ = next((v for v in reversed(W.big) if v[1] <= max(a, k)), W.big[-1])
    if len(W.big) >= 2:
        p0, p1 = W.big[-2], W.big[-1]
        xm = max(a + 5, (max(p0[1], a) + p1[1]) / 2)
        ym = p0[2] + (p1[2] - p0[2]) * (xm - p0[1]) / max(p1[1] - p0[1], 1)
        mark(ax, texts, 1, "大きい波(太)・小さい波(細)" + ("・箱" if shown else ""), (xm, min(max(ym, lo_), hi_)), 70)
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
        mark(ax, texts, 3, f"線 {l['price']:.2f}  ●{l['bounce']} ×{l['pass']} ◇{l['flip']}", (a + (t - a) * .2, l["price"]), 30, "#1f5fd0")
    if x["q"] is not None:
        q, h, L = x["q"], x["hist"], x["L"]
        if q["kind"] == "flat":
            ax.axhline(L, color="#1f5fd0", lw=4, zorder=3.8)
            history_marks(ax, h["ev"], lambda j: L, "#1f5fd0", a)
            mark(ax, texts, 3, f"入る線 {L:.2f}  ●{h['bounce']} ×{h['pass']} ◇{h['flip']}", (a + (t - a) * .42, L), -40 * x["d"], "#1f5fd0")
    for sl in x["slants"]:
        x0 = max(sl["s"], a); col = "#0b7a53" if sl["slope"] > 0 else "#a0103c"
        xs = np.array([x0, t]); ys = price_at(sl, xs)
        ax.plot(xs, ys, "--", color=col, lw=3, zorder=3.7)
        history_marks(ax, sl["ev"], lambda j, sl=sl: price_at(sl, j), col, a)
        y0, y1 = ax.get_ylim()
        for f in (.7, .55, .85, .4, .2, .95):
            xx = x0 + (t - x0) * f
            if y0 < price_at(sl, xx) < y1:
                mark(ax, texts, 4, f"斜めの線 ●{sl['bounce']} ×{sl['pass']} ◇{sl['flip']}", (xx, price_at(sl, xx)), 40, col); break
    if x["fib"]:
        names = {.382: "38.2%", .5: "50%", .618: "61.8%"}
        for f, v in x["fib"].items():
            ax.hlines(v, a + (t - a) * .55, right, color="#8a6d00", lw=2, linestyles=(0, (6, 3)), zorder=3.4)
            ax.text(right - .5, v, names[f], color="#8a6d00", fontsize=21, ha="right", va="bottom", zorder=8)
        mark(ax, texts, 6, "フィボ", (a + (t - a) * .57, x["fib"][.5]), 0, "#8a6d00")
    for v in x["round"]:
        if ax.get_ylim()[0] < v < ax.get_ylim()[1]:
            ax.axhline(v, color="#666", lw=1.3, ls=":", zorder=3.2)
    near_r = round(x.get("L", x["c"]) * 2) / 2
    mark(ax, texts, 7, f"キリ番 {near_r:.2f}", (a + (t - a) * .08, near_r), -30, "#444")
    for nn, col in ((20, "#d98c00"), (75, "#8a2bb0")):
        v = x["ma"][nn]; ax.plot(np.arange(a, n), v[a:n], color=col, lw=2, alpha=.85, zorder=3)
    if np.isfinite(x["ma"][20][t]):
        i = int(a + (t - a) * .72)
        mark(ax, texts, 9, "移動平均 20(橙)・75(紫)", (i, x["ma"][20][i]), -75, "#a56a00")
    if x["q"] is not None:
        for v, nm, col in ((x["stop"], "損切り", "#c00000"), (x["entry"], "入る", "#000000"), (x["target"], "利確", "#007a33")):
            if v is None: continue
            ax.hlines(v, t - 3, right, color=col, lw=3.5, zorder=5)
    dates(ax, cut, a, n, daily=(wtf == "D"))
    ax.set_title(f"上の絵:{TF[wtf]}(大きい波を見る。右はしは、入る時までに閉じた足)", loc="left", fontsize=29)


def low_panel(ax, x, texts):
    rtf, e, m = x["rtf"], x["e"], x["m"]; rb = B[rtf]
    a = max(0, e - 110); n = min(len(rb["c"]), e + (4 if x["q"] is not None else 1))
    pat = x["pat"]
    if pat:
        a = max(0, min(a, int(min(pat["pts"].values())) + pat["shift"] - 8))
    candles(ax, rb, a, n)
    lo, hi = rb["l"][a:n].min(), rb["h"][a:n].max()
    vals = [v for v in (x.get("L"), x.get("stop"), x.get("entry")) if v is not None]
    if x.get("target") is not None: vals.append(x["target"])
    lo, hi = min([lo] + vals), max([hi] + vals); r = hi - lo
    right = n + int((n - a) * .22)
    ax.set_ylim(lo - r * .1, hi + r * .1); ax.set_xlim(a - 1, right)
    t_of = np.searchsorted(B[x["wtf"]]["end"], rb["start"][a:n], side="right") - 1
    if x["q"] is not None:
        q, L, d = x["q"], x["L"], x["d"]
        ax.axhspan(L - m, L + m, color="#1f5fd0", alpha=.10, zorder=0)
        ax.axhline(L, color="#1f5fd0", lw=4, zorder=3)
        mark(ax, texts, 4 if q["kind"] == "slant" else 3, f"{'斜めの' if q['kind'] == 'slant' else ''}線 {L:.2f}(帯は線の幅)", (a + (n - a) * .12, L), -45 * d, "#1f5fd0")
        if x["fib"]:
            for f, v in x["fib"].items():
                if ax.get_ylim()[0] < v < ax.get_ylim()[1]:
                    ax.axhline(v, color="#8a6d00", lw=1.8, ls=(0, (6, 3)), zorder=2.5)
                    ax.text(a, v, f"⑥{f*100:g}%", color="#8a6d00", fontsize=20, va="bottom")
        if ax.get_ylim()[0] < round(L * 2) / 2 < ax.get_ylim()[1]:
            ax.axhline(round(L * 2) / 2, color="#666", lw=1.6, ls=":", zorder=2.5)
        entry, stop, tg = x["entry"], x["stop"], x["target"]
        for v, txt, col in ((entry, f"入る {entry:.2f}", "#000000"), (stop, f"損切り {stop:.2f}({pips(entry, stop)})", "#c00000"),
                            (tg, None if tg is None else f"利確 {tg:.2f}({pips(tg, entry)})", "#007a33")):
            if v is None: continue
            ax.hlines(v, e, right, color=col, lw=4, zorder=5)
            mark(ax, texts, 12, txt, (e + (right - e) * .55, v), 0 if v != entry else 22 * d, col)
        if x["opp"] is not None and ax.get_ylim()[0] < x["opp"] < ax.get_ylim()[1]:
            ax.hlines(x["opp"], e, right, color="#1f5fd0", lw=2.5, linestyles="--", zorder=4)
            mark(ax, texts, 3, f"反対の線 {x['opp']:.2f}", (e + (right - e) * .25, x["opp"]), 30 * d, "#1f5fd0")
        k = x["touch"]
        tip = rb["l"][e] if d == 1 else rb["h"][e]
        mark(ax, texts, 8, x["candle"][0] or "向きの色の足(形の名は無し)", (e, tip), -80 * d, "#000000", dx=-90)
        ax.annotate("", (e, tip - d * r * .01), (e, tip - d * r * .08), arrowprops=dict(arrowstyle="-|>", lw=3, color="black"), zorder=9)
        ax.axvline(e, color="black", lw=1, alpha=.4)
        if pat:
            sh, pts = pat["shift"], pat["pts"]
            sgn = d
            names = dict(A="1", N="首", N2="首", Hd="頭", R="2", B1="")
            bars = sorted(int(v) for v in pts.values())
            det = shapes(x["wtf"], rtf, d).L
            zig = []
            for key, j in sorted(pts.items(), key=lambda kv: kv[1]):
                y = sgn * (det.h[int(j)] if key.startswith("N") else det.l[int(j)])
                zig.append((int(j) + sh, y))
            ax.plot(*zip(*zig), "o-", color="#b0007a", lw=3, ms=11, zorder=6)
            i0 = zig[0][0]; xs = np.arange(i0, pat["t"] + sh + 2)
            neck = sgn * np.array([pat["line"](j - sh) for j in xs])
            ax.plot(xs, neck, color="#b0007a", lw=4, zorder=6)
            mark(ax, texts, 5, f"{pat_name(pat['pattern'], d)}と首の線", (xs[len(xs) // 2], neck[len(xs) // 2]), 60 * d, "#b0007a")
    else:
        for l in x["lines"]:
            if ax.get_ylim()[0] < l["price"] < ax.get_ylim()[1]:
                ax.axhline(l["price"], color="#1f5fd0", lw=3, zorder=3)
                mark(ax, texts, 3, f"線 {l['price']:.2f}", (a + (n - a) * .15, l["price"]), 26, "#1f5fd0")
        for v in x["round"]:
            if ax.get_ylim()[0] < v < ax.get_ylim()[1]: ax.axhline(v, color="#666", lw=1.6, ls=":")
        ax.plot(e, x["c"], "<", ms=20, color="black", zorder=7)
    cut = {k: v[:n] for k, v in rb.items()}
    dates(ax, cut, a, n)
    ax.set_title(f"下の絵:{TF[rtf]}(線での反応を見る)" + (" 入る足の 3 本先で切ってある。結果は出さない" if x["q"] is not None else "。右はしが「今」"), loc="left", fontsize=29)


KEYS = ["① 太い黒=大きい波", "　 細い青=小さい波", "　 灰の箱=横ばい", "② 向き(上の絵の左上)", "③ 青い線=横の線", "　 ●跳ね返り ×突き抜け", "　 ◇抜けた後、逆から",
        "④ 緑/赤の点線=斜め", "⑤ 桃色=形と首の線", "⑥ 茶の点線=フィボ", "⑦ 灰の点々=キリ番", "⑧ 矢印=反応した足", "⑨ 橙/紫=移動平均", "⑩ 紫の帯=周期", "⑪ 重なった数(下の文)",
        "⑫ 黒=入る 赤=損切り", "　 緑=利確"]


def card(x, name, title, lead):
    lines = []
    for i, s in enumerate(readout(x)):
        if not s: continue
        head = CIRC[i] + " "
        for j, part in enumerate(s.split("\n")):
            for k, w in enumerate(textwrap.wrap(part.strip("　"), 76)):
                lines.append((head if j == 0 and k == 0 else "　 ") + w)
    lead_w = textwrap.wrap(lead, 58)
    top, h_w, h_l = 3.3, 13.5, 10.5
    h = top + h_w + h_l + 2.6 + .66 * len(lead_w) + .5 * len(lines) + .6
    w = 30
    fig = plt.figure(figsize=(w, h))
    Y = lambda inch: 1 - inch / h
    fig.text(.5, Y(.2), BANNER, ha="center", va="top", fontsize=32, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, Y(1.0), title, va="top", fontsize=40)
    fig.text(.02, Y(1.85), "王道の根拠を 1 枚に。①〜⑫ の番号は、絵と下の文で同じ。無い物は「無い」と書く。時刻は日本時間。", va="top", fontsize=28)
    ax1 = fig.add_axes([.045, Y(top + h_w), .765, h_w / h])
    ax2 = fig.add_axes([.045, Y(top + h_w + 1.3 + h_l), .765, h_l / h])
    for i, k in enumerate(KEYS):
        fig.text(.822, Y(top + i * .62), k, va="top", fontsize=25)
    texts = []
    wave_panel(ax1, x, texts); low_panel(ax2, x, texts)
    y = top + h_w + 1.3 + h_l + 1.0
    for s in lead_w:
        fig.text(.025, Y(y), s, va="top", fontsize=36, color="#00306e"); y += .66
    y += .3
    for s in lines:
        fig.text(.025, Y(y), s, va="top", fontsize=27); y += .5
    nudge(fig, texts, 24)
    fig.savefig(OUT / name, dpi=62); plt.close(fig)
    return lines


def same_in_v1(wtf, p):
    return any(abs(q["entry"] - p["entry"]) <= NR and q["edir"] == p["edir"] for q in ENT["V1"][wtf])


if __name__ == "__main__":
    log = []
    # ---- the last bar of the development period
    rb = B["M15"]; now = len(rb["c"]) - 1
    x = info("H4", None, now=now)
    s = x["s"]
    recent = [p for p in ENT["V2"]["H4"] if now - p["entry"] <= NR]
    why = []
    if recent: why.append("入る所は直前の4時間のうちに一度出ていて、今の足では新しく出ていない")
    if s["dir"] not in (1, -1):
        why.append("大きい波(4時間足)がレンジで、向きが無い")
    else:
        d = s["dir"]
        cand = [l for l in x["lines"] if np.isfinite(s["S"]) and ZLO <= (s["E"] - l["price"]) / (s["E"] - s["S"]) <= ZHI and (x["c"] - l["price"]) * d > -x["m"]]
        if not cand:
            why.append(f"大きい波は{WORD[d]}だが、{'押し' if d == 1 else '戻り'}の範囲(20〜100%)に、まだ触れていない線が無い")
        else:
            l = (max if d == 1 else min)(cand, key=lambda l: l["price"])
            dist = abs(x["c"] - l["price"])
            if dist > x["m"]:
                why.append(f"大きい波は{WORD[d]}。待つ線は {l['price']:.2f}円だが、今の値段は {pips(x['c'], l['price'])}離れていて、まだ来ていない")
            else:
                why.append(f"線 {l['price']:.2f}円の所にいるが、向きの色で線の外へ戻る足がまだ出ていない")
    d_ = ST["D", "V2"][0][closed_index("D", rb["start"][now])]["dir"]
    if x["dirs"]["D"] != x["dirs"]["H4"]:
        why.append(f"日足は{WORD[x['dirs']['D']]}、4時間足は{WORD[x['dirs']['H4']]}で、そろっていない")
    lead = "今は入る所ではない。理由:" + "。".join(why) + "。"
    when = clock(rb)[now]
    lines = card(x, "card_00_now.png", f"今の読み:ドル円 {when.year}年{when.month}月{when.day}日 {when.hour}時{when.minute:02d}分(日本時間。データの最後の足、今 {x['c']:.2f}円)", lead)
    log += ["card_00_now.png", lead] + lines
    # ---- 10 cards at random
    rng = np.random.default_rng(99)
    picks = []
    for size, tfs in (("大きい", ("D", "H4")), ("小さい", ("H1", "M15"))):
        pool = [(wtf, p) for wtf in tfs for p in ENT["V2"][wtf]]
        pool.sort(key=lambda z: (B[RT[z[0]]]["start"][z[1]["entry"]], z[0]))
        for i in rng.choice(len(pool), 5, replace=False):
            picks.append((size, *pool[int(i)]))
    rows = []
    for n, (size, wtf, p) in enumerate(picks, 1):
        x = info(wtf, p)
        dt = clock(B[x["rtf"]])[x["e"]]
        v1 = same_in_v1(wtf, p)
        title = f"場面 {n}({size}):{dt.year}年{dt.month}月{dt.day}日 {TF[wtf]}の波 → {TF[x['rtf']]}で{'買い' if x['d'] == 1 else '売り'}" + ("" if v1 else "(直す前の形 V1 では出ない)")
        lead = "「ここで跳ね返った → 入る所」:" + sentence(x)
        name = f"card_{n:02d}.png"
        lines = card(x, name, title, lead)
        log += [name, title, lead] + lines
        rows.append(dict(card=n, size=size, wave=wtf, reaction=x["rtf"], time=str(dt), dir=x["d"], mirror=x["mirror"], kind=x["out"],
                         line=round(x["L"], 3), line_type=x["q"]["kind"], bounce=x["hist"]["bounce"], passes=x["hist"]["pass"], flip=x["hist"]["flip"],
                         entry=x["entry"], stop=round(x["stop"], 3), target=x["target"], grounds=sum(v for _, v in x["grounds"]),
                         triple=sum(v for _, v in x["triple"]), pattern=x["pat"]["pattern"] if x["pat"] else "", candle=x["candle"][0], same_in_v1=v1))
    pd.DataFrame(rows).to_csv(HERE / "tables/cards.csv", index=False)
    (SCRATCH / "cards_text.txt").write_text("\n".join(log))
    print(pd.DataFrame(rows).T.to_string())
