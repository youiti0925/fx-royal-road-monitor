"""python -B cards.py : 8 + 8 scene cards (P2 x T1, P2 x T2, seed 105). Cut at the entry bar. NO outcomes."""
from common import *
import draw
from draw import plt, candles, draw_waves, history_marks, dates, nudge
from matplotlib.patches import Ellipse
from PIL import Image

draw.clock = lambda b: pd.DatetimeIndex(b["start"]) + pd.Timedelta("9h")
OUT = ROOT / "docs/research/round105"
BANNER = "観測専用 / READY通知不可 / 売買未使用"
JP = dict(D="日足", H4="4時間足", H1="1時間足", M15="15分足")
WORD = {1: "上", -1: "下", 0: "横ばい", 9: "不明"}
CLS = dict(a="日足も4時間足も同じ向き", b="日足は横ばい、4時間足の向き", c="流れの変わり目(割れた線に戻った)")
M1 = own.load(); MT = M1.t.values.astype("datetime64[ns]")


def fill_price(q):
    k = int(np.searchsorted(MT, q["tau"]))
    bid, ask = M1.BidOpen.values[k], M1.AskOpen.values[k]
    return max(ask, bid + .004) if q["s"] > 0 else bid


def wave_panel(ax, tf, q, texts, mark_line):
    b = B[tf]; t = idx(tf, q["tau"]); a = max(0, t - (110 if tf == "D" else 130)); x = q["line"]
    W = Waves(b)
    for i in range(t + 1): W.step(i)
    cut = {k: v[:t+1] for k, v in b.items()}
    candles(ax, cut, a, t + 1)
    lv = price_at(x["q"], x["t"])
    lo, hi = min(b["l"][a:t+1].min(), lv, q["px"]), max(b["h"][a:t+1].max(), lv, q["px"]); r = hi - lo
    ax.set_ylim(lo - r * .12, hi + r * .16); ax.set_xlim(a - 1, t + 1 + (t - a) * .12)
    draw_waves(ax, cut, W, STB[tf][1], a, t + 1)
    if mark_line and x["q"]["kind"] == "slant":
        x0 = max(a, x["q"]["s"]); ax.plot([x0, t], [price_at(x["q"], x0), price_at(x["q"], t)], color="#1f5fd0", lw=4, zorder=5)
        history_marks(ax, x["hist"]["ev"], lambda j: price_at(x["q"], j), "#1f5fd0", a)
    else:
        ax.axhline(q["L_line"], color="#1f5fd0", lw=4, zorder=3.8)
        if mark_line: history_marks(ax, x["hist"]["ev"], lambda j: q["L_line"], "#1f5fd0", a)
    ax.plot(t + 1, q["px"], "<", ms=18, color="black", zorder=8)
    name = f"線 {q['L_line']:.2f}" + (f"  ●跳ね返り {x['hist']['bounce']}回" if mark_line else "")
    n = ax.annotate(name, (a + (t - a) * .2, q["L_line"]), xytext=(0, -40 * q["s"]), textcoords="offset points", ha="center", fontsize=26, color="#1f5fd0",
                    bbox=dict(fc="white", ec="#1f5fd0"), arrowprops=dict(arrowstyle="-", color="#1f5fd0"), zorder=9)
    texts.append((n, -q["s"]))
    dates(ax, cut, a, t + 1, daily=(tf == "D"))


def low_panel(ax, q, texts):
    tf = q["tf"]; b = TF[tf]; i = q["i"]; e = q["e"]; s = q["s"]; a = max(0, min(i - 70, e - 25)); n = i + 1
    candles(ax, b, a, n)
    ax.plot(np.arange(a, n), b["s20"][a:n], color="#1f6fe0", lw=4, zorder=3)
    ax.plot(np.arange(a, n), b["s75"][a:n], color="#d01c24", lw=4, zorder=3)
    lo, hi = min(b["l"][a:n].min(), q["stop"], q["px"]), max(b["h"][a:n].max(), q["stop"], q["px"])
    r = hi - lo
    tg = [(k, q[k]) for k in ("x1", "x2", "x3")]
    for _, v in tg:
        if v is not None and lo - .9 * r <= v <= hi + .9 * r: lo, hi = min(lo, v), max(hi, v)
    r = hi - lo; right = n + (n - a) * .42
    ax.set_ylim(lo - r * .14, hi + r * .14); ax.set_xlim(a - 1, right)
    x = q["line"]
    ax.axhline(q["L_line"], color="#1f5fd0", lw=2.5, ls=(0, (8, 4)), zorder=2.5)
    ax.text(a, q["L_line"], "線(上の絵と同じ)", color="#1f5fd0", fontsize=23, va="top" if s > 0 else "bottom")
    ax.axvspan(e + .5, i - .5, color="#f2c200", alpha=.16, zorder=0)
    ax.text((e + i) / 2, lo - r * .11, "押し" if s > 0 else "戻り", ha="center", fontsize=28, color="#7a5c00")
    mid = (b["h"][i] + b["l"][i]) / 2; yl = ax.get_ylim()
    ax.add_patch(Ellipse((i, mid), (right - a) * .022, max(b["h"][i] - b["l"][i], r * .03) * 1.5, fill=False, ec="black", lw=3, zorder=6))
    n_ = ax.annotate("反発の" + ("陽線" if s > 0 else "陰線"), (i, b["h"][i] if s > 0 else b["l"][i]), xytext=(-170, 70 * s), textcoords="offset points",
                     fontsize=28, bbox=dict(fc="white", ec="black"), arrowprops=dict(arrowstyle="->", lw=2), zorder=9)
    texts.append((n_, s))
    ax.axvline(i + .5, color="black", lw=1, alpha=.35)
    items = [("入る", q["px"], "#000000"), ("損切り", q["stop"], "#c00000"), ("利確X1(1:1)", q["x1"], "#007a33"),
             ("利確X2(次の線)", q["x2"], "#6b2c99"), ("利確X3(前の端)", q["x3"], "#b35c00")]
    off = []
    for name, v, col in items:
        if v is None: off.append((f"{name}:無い", col)); continue
        if not yl[0] < v < yl[1]: off.append((f"{name} {v:.2f}:絵の{'上' if v > yl[1] else '下'}の外", col)); continue
        ax.hlines(v, i, i + (n - a) * .1, color=col, lw=4, zorder=5)
        t_ = ax.annotate(f"{name} {v:.2f}", (i + (n - a) * .1, v), xytext=(30, 0), textcoords="offset points", va="center", fontsize=26, color=col,
                         bbox=dict(fc="white", ec=col, lw=2), arrowprops=dict(arrowstyle="-", color=col), zorder=9)
        texts.append((t_, 1 if v >= q["px"] else -1))
    for k, (txt, col) in enumerate(off):
        ax.text(.01, .96 - .075 * k, txt, transform=ax.transAxes, ha="left", va="top", fontsize=24, color=col, bbox=dict(fc="white", ec=col), zorder=9)
    dates(ax, {k: b[k][:n] for k in ("start", "o", "h", "l", "c")}, a, n, nmax=6)


def card(q, name, title):
    x = q["line"]; q["L_line"] = price_at(x["q"], x["t"]); q["px"] = fill_price(q); q["stop"] = stop_s1(q)
    q["x1"] = q["px"] + (q["px"] - q["stop"]); q["x2"], q["x3"] = chart_targets(q["wtf"], q["tau"], q["s"], q["close"])
    wtf = q["wtf"]; small = wtf in ("H1", "M15")
    top, mid = ("H4", wtf) if small else ("D", "H4")
    fig = plt.figure(figsize=(22, 30))
    fig.text(.5, .992, BANNER, ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.02, .968, title, fontsize=36, va="top")
    d = dirs(q["tau"])
    fig.text(.02, .949, f"向き:日足={WORD[d['D']]} 4時間足={WORD[d['H4']]} → {'買い' if q['s'] > 0 else '売り'}だけ(区分{q['cls']}:{CLS[q['cls']]})",
             fontsize=30, va="top", color="#00306e")
    fig.text(.02, .932, f"場所:{JP[wtf]}の波の線 {q['L_line']:.2f}  / タイミング:{JP[q['tf']]}の20本平均(青)で反発。赤=75本平均。", fontsize=30, va="top", color="#00306e")
    texts = []
    for k, (tf, y, h) in enumerate(((top, .712, .185), (mid, .478, .195), (q["tf"], .045, .39))):
        ax = fig.add_axes([.055, y, .925, h])
        if k < 2:
            wave_panel(ax, tf, q, texts, mark_line=(tf == wtf))
            ax.set_title(("①" if k == 0 else "②") + f"{JP[tf]}" + ("(線を引いた波:黒太=大きい波、青細=小さい波)" if tf == wtf else "(大きい向き)"), loc="left", fontsize=30)
        else:
            low_panel(ax, q, texts)
            ax.set_title(f"③{JP[tf]}(入る所。右はし=反発の足。その先は描かない)", loc="left", fontsize=30)
        ax.tick_params(labelsize=22)
    fig.text(.02, .012, "日本時間。損切り=押し(戻り)の端の少し外。利確は3通りを並べただけで、まだ決めていない。結果は描いていない・見ていない。", fontsize=24)
    nudge(fig, texts, 30)
    fig.savefig(OUT / name, dpi=55); plt.close(fig)


if __name__ == "__main__":
    S, _ = pickle.load(open(SCRATCH / "rs_sigs.pkl", "rb"))
    rows = []
    for tf, tag in (("H1", "T1"), ("M15", "T2")):
        rng = np.random.default_rng(105)
        big, small = S["big", "P2", tf], S["small", "P2", tf]
        nb = min(4, len(big))
        pick = [("大きい波", big[i]) for i in sorted(rng.choice(len(big), nb, replace=False))]
        pick += [("小さい波", small[i]) for i in sorted(rng.choice(len(small), 8 - nb, replace=False))]
        names = []
        for n, (size, q) in enumerate(pick, 1):
            q = dict(q); jst = pd.Timestamp(q["tau"]) + pd.Timedelta("9h")
            name = f"{tag}_scene{n}.png"
            card(q, name, f"{tag}-{n}({size}) {jst:%Y年%m月%d日 %H:%M} に{'買い' if q['s'] > 0 else '売り'}  {JP[tf]}で入る")
            names.append(name)
            rows.append(dict(card=name, size=size, cls=q["cls"], line_frame=q["wtf"], side=q["s"], entry_time_utc=pd.Timestamp(q["tau"]), line=round(q["L_line"], 3),
                             line_type=q["line"]["q"]["kind"], bounce=q["line"]["hist"]["bounce"], entry=round(q["px"], 3), stop=round(q["stop"], 3),
                             x1=round(q["x1"], 3), x2=q["x2"], x3=q["x3"]))
            print(name, flush=True)
        for p in range(2):
            ims = [Image.open(OUT / m) for m in names[4*p:4*p+4]]
            w, h = ims[0].size
            sheet = Image.new("RGB", (w * 2, h * 2), "white")
            for k, im in enumerate(ims): sheet.paste(im.convert("RGB"), ((k % 2) * w, (k // 2) * h))
            sheet.resize((w * 3 // 2, h * 3 // 2), Image.LANCZOS).save(OUT / f"{tag}_sheet{p+1}.png")
    pd.DataFrame(rows).to_csv(ME / "tables/picture_scenes.csv", index=False)
