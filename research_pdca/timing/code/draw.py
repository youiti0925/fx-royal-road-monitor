"""python -B draw.py [names...]      one picture per scene -> docs/research/timing/<name>.png
python -B draw.py contact          contact_*.png (6 per page). Pictures only; nothing is counted. 実験."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
import timing as T                                        # noqa: E402
from timing import np, pd, JST, gen, ROOT                 # noqa: E402
import matplotlib; matplotlib.use("Agg")                   # noqa: E402,E702
import matplotlib.pyplot as plt                            # noqa: E402
from matplotlib import font_manager as fm                  # noqa: E402
from matplotlib.collections import LineCollection, PatchCollection   # noqa: E402
from matplotlib.transforms import Bbox                     # noqa: E402
fm.fontManager.addfont("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf")
plt.rcParams.update({"font.family": "IPAGothic", "axes.unicode_minus": False})

OUT = ROOT / "docs/research/timing"
BLUE, RED, GOLD, GREY, PUR, ORG, PINK = "#0044dd", "#c00000", "#9a7800", "#6e6e6e", "#7a00cc", "#ffa000", "#e0008a"
MARU, ABC = "①②③", "abcdefghij"
CAP = 288                                                  # picture ends about 24h (M5 bars) after the old entry


def md(t):
    return f"{t.month}/{t.day} {t.hour:02d}:{t.minute:02d}"


class Placer:
    """callout boxes that do not cover candles, markers or other boxes (pixel space)."""
    def __init__(self, fig, ax):
        self.fig, self.ax = fig, ax
        fig.canvas.draw()
        self.r = fig.canvas.get_renderer()
        self.hard, self.soft = [], []

    def px(self, x, y):
        return self.ax.transData.transform((x, y))

    def box(self, x0, y0, x1, y1, pad=0, soft=False):
        a, b = self.px(x0, y0), self.px(x1, y1)
        bb = (min(a[0], b[0]) - pad, min(a[1], b[1]) - pad, max(a[0], b[0]) + pad, max(a[1], b[1]) + pad)
        (self.soft if soft else self.hard).append(bb)

    def label(self, x, y, text, color, up, fs=17):
        t = self.ax.text(x, y, text, fontsize=fs, color=color, ha="center", va="center", zorder=20,
                         bbox=dict(fc="white", ec=color, lw=1.2, pad=3))
        e = t.get_window_extent(self.r); w, h = e.width + 10, e.height + 10
        A = self.ax.get_window_extent(self.r); p = self.px(x, y)
        base = 90 if up else -90
        angles = [base + d for d in (0, 25, -25, 50, -50, 75, -75, 100, -100, 130, -130, 155, -155, 180)]
        best = None
        for rad in range(34, 900, 14):
            for q, ang in enumerate(angles):
                cx = p[0] + np.cos(np.radians(ang)) * (rad + w / 2 * abs(np.cos(np.radians(ang))))
                cy = p[1] + np.sin(np.radians(ang)) * (rad + h / 2 * abs(np.sin(np.radians(ang))))
                bb = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
                if bb[0] < A.x0 + 2 or bb[2] > A.x1 - 2 or bb[1] < A.y0 + 2 or bb[3] > A.y1 - 2: continue
                over = sum(max(0, min(bb[2], o[2]) - max(bb[0], o[0])) * max(0, min(bb[3], o[3]) - max(bb[1], o[1])) for o in self.hard)
                soft = sum(bb[0] < o[2] and bb[2] > o[0] and bb[1] < o[3] and bb[3] > o[1] for o in self.soft)
                score = (over, rad + 60 * soft + 2 * q)
                if best is None or score < best[0]: best = (score, cx, cy, bb)
            if best is not None and best[0][0] == 0 and rad > best[0][1]: break
        _, cx, cy, bb = best
        inv = self.ax.transData.inverted()
        t.set_position(inv.transform((cx, cy)))
        self.hard.append(bb)
        q = (min(max(p[0], bb[0] + 4), bb[2] - 4), min(max(p[1], bb[1] + 4), bb[3] - 4))
        qd = inv.transform(q)
        self.ax.plot([x, qd[0]], [y, qd[1]], color=color, lw=1.1, zorder=12)
        return best[0][0]


def draw(mk, s, res):
    A, why, skipped, events = res
    sg = 1 if s["side"] == "buy" else -1
    M5 = mk.M5
    brk = int(np.searchsorted(mk.end, np.datetime64(pd.Timestamp(s["break_jst"]) - JST, "ns")))
    oe = int(np.searchsorted(mk.end, np.datetime64(pd.Timestamp(s["time_utc"]), "ns"), "right"))     # old entry bar
    deps = [b for b, kind in events if kind == "離れた"]
    used = sorted({max([d for d in deps if d < r["iL"]]) for r in A})     # departures that led to an attempt
    if not A: used = deps[:4]
    lined = [(b, kind) for b, kind in events if kind != "離れた"]
    a = max(0, min([oe - 73, brk - 6] + [r["iL"] - 6 for r in A]))
    ends = [(r["exit_bar"] if r["status"] == "entry" else r["k"]) + 30 for r in A]
    last = max([oe + (CAP if not A else 96)] + ends + used)
    near = [(b, kind) for b, kind in lined if a <= b <= last + 96]
    spans = [[a, min(oe + (CAP if not A else 96), len(M5))]] + [[r["iL"] - 36, e] for r, e in zip(A, ends)]
    spans += [[b - 12, b + 12] for b in used] + [[b - 12, b + 12] for b, _ in near]
    z = min(len(M5), max(x[1] for x in spans))
    keep = np.arange(a, z)
    cuts, cut_note = [], ""
    if z - a > 384:
        spans.sort()
        merged = [spans[0]]
        for lo_, hi_ in spans[1:]:
            if lo_ - merged[-1][1] > 96: merged.append([lo_, hi_])
            else: merged[-1][1] = max(merged[-1][1], hi_)
        keep = np.concatenate([np.arange(max(lo_, a), min(hi_, z)) for lo_, hi_ in merged])
        cuts = [(int(np.searchsorted(keep, m[0])) - .5, (m[0] - p_[1]) / 12) for p_, m in zip(merged, merged[1:])]
        if cuts: cut_note = "  縦の灰色の帯=そこは省いた"
    if z < min(len(M5), brk + T.WALK) and why.startswith("3営業日"): cut_note += "  右は途中で切った(この先に試みはない)"

    def X(i):
        """bar number -> x position on the (possibly shortened) axis."""
        return int(np.searchsorted(keep, i))
    w = M5.iloc[keep].reset_index(drop=True); n = len(w)
    fig = plt.figure(figsize=(24, 13.5), dpi=80)
    ax = fig.add_axes([.045, .095, .645, .775])
    O, H_, Lw, C = (w[k].values for k in "ohlc")
    col = np.where(C >= O, "#1a9b8a", "#e04848")
    ax.add_collection(LineCollection([[(k, Lw[k]), (k, H_[k])] for k in range(n)], colors=col, linewidths=1))
    body = [plt.Rectangle((k - .36, min(O[k], C[k])), .72, max(abs(C[k] - O[k]), .002)) for k in range(n)]
    ax.add_collection(PatchCollection(body, facecolors=col, edgecolors=col, linewidths=.5))

    line, old, ostop = s["line"], s["entry"], s["stop"]
    taken_ = [r for r in A if r["status"] == "entry"]
    vals = [Lw.min(), H_.max(), line - .03, line + .03, old, ostop] + [r["target"] for r in taken_] + [r["stop"] for r in A] + [r["entry"] for r in A]
    lo, hi = min(vals), max(vals); span = hi - lo
    ylo, yhi = lo - .13 * span, hi + .13 * span
    right = n + max(4, n // 30)
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, right)
    ax.axhspan(line - .03, line + .03, color=BLUE, alpha=.12, lw=0)
    ax.hlines(line, -2, right, color=BLUE, lw=2)
    ax.hlines(ostop, X(oe), min(right, X(oe) + 72), color=GREY, lw=1.8, ls=(0, (6, 4)))
    ax.plot(X(oe), old, "*", ms=24, color="#b0b0b0", mec="#404040", mew=1.2, zorder=9)

    shown_events = []
    for b, kind in near:
        if b in keep:
            x = X(b) - .5
            ax.axvline(x, color=BLUE, lw=1.6, ls=":" if kind == "線が終わった" else "-.")
            shown_events.append((x, kind))

    buy = sg > 0
    tags, na, nb = [], 0, 0
    for r in A:
        if r["status"] == "entry": tag = MARU[r["no"] - 1]
        else: tag = ABC[nb]; nb += 1
        tags.append(tag)
    for r, tag in zip(A, tags):
        taken = r["status"] == "entry"
        iL, k = X(r["iL"]), X(r["k"])
        ax.axvspan(k - .5, k + .5, color=ORG, alpha=.55 if taken else .22, lw=0)
        ax.plot(iL, r["L"], "^" if buy else "v", ms=13 if taken else 9, color="black" if taken else "white", mec="black", zorder=8)
        ax.hlines(r["H"], iL - .5, k + .5, color=PUR, lw=2.6 if taken else 1.4)
        x = k + 1
        if taken:
            xx = X(r["exit_bar"])
            ax.plot(x, r["entry"], "*", ms=24, color="black", mec="white", mew=.8, zorder=11)
            ax.hlines(r["stop"], x - .5, max(xx, x + 8) + .5, color=RED, lw=2.6, ls=(0, (4, 2)))
            ax.hlines(r["target"], x - .5, max(xx, x + 24) + .5, color=GOLD, lw=2.4, ls="-.")
            ax.plot(xx, r["exit_price"], "X", ms=17, color=PINK, mec="black", zorder=10)
        else:
            ax.plot(x, r["entry"], "D", ms=11, color="white", mec="black", mew=2, zorder=9)
            ax.hlines(r["stop"], x - .5, x + 5, color=RED, lw=1.4, ls=(0, (4, 2)))
    for b in used:
        if b in keep:
            ax.plot(X(b), H_[X(b)] if buy else Lw[X(b)], "o", ms=10, mfc="none", mec=BLUE, mew=2.2, zorder=9)

    for x, hours in cuts:
        ax.axvspan(x - 4, x + 4, color="#bbbbbb", zorder=7)
        ax.text(x, .012, f"約{hours:.0f}時間省略", transform=ax.get_xaxis_transform(), fontsize=14, ha="center", va="bottom", zorder=13,
                bbox=dict(fc="white", ec="#777777", pad=2))
    step = max(1, n // 11)
    ax.set_xticks(range(0, n - step // 3, step))
    ax.set_xticklabels([f"{t.month}/{t.day}\n{t.hour:02d}:{t.minute:02d}" for t in w.t.iloc[:n - step // 3:step]], fontsize=15)
    ax.tick_params(axis="y", labelsize=15); ax.grid(alpha=.22)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.2f"))

    # right-hand price labels, pushed apart
    lab = [(line, f"線 {line:.3f}", BLUE), (ostop, f"前の損切り {ostop:.3f}", GREY)]
    for r, tag in zip(A, tags):
        if r["status"] == "entry": lab.append((r["target"], f"{tag}利確 {r['target']:.3f}", GOLD))
    lab.sort()
    gap = .035 * (yhi - ylo)
    pos = [v for v, _, _ in lab]
    for _ in range(300):
        for q in range(1, len(pos)):
            d = gap - (pos[q] - pos[q - 1])
            if d > 1e-9: pos[q - 1] -= d / 2; pos[q] += d / 2
    for (v, text, c), y in zip(lab, pos):
        ax.plot([right, right + .012 * (right + 2)], [v, y], color=c, lw=1, clip_on=False)
        ax.text(right + .015 * (right + 2), y, text, fontsize=15, color=c, va="center", clip_on=False)

    P = Placer(fig, ax)
    for k in range(n): P.box(k - .5, Lw[k], k + .5, H_[k], 1)
    P.box(-2, line, right, line, 3, soft=True)
    for x, _ in shown_events: P.box(x, ylo, x, yhi, 3, soft=True)
    for x, _ in cuts: P.box(x - 4, ylo, x + 4, yhi, 0)
    P.box(X(oe), old, X(oe), old, 13)
    for r in A:
        x0, xk = X(r["iL"]), X(r["k"])
        taken = r["status"] == "entry"
        xe = X(r["exit_bar"]) if taken else xk + 6
        P.box(x0, r["L"], x0, r["L"], 9)
        P.box(x0, r["H"], xk, r["H"], 4)
        P.box(xk + 1, r["entry"], xk + 1, r["entry"], 14)
        P.box(xk + 1, r["stop"], max(xe, xk + 9), r["stop"], 3)
        if taken:
            P.box(xk + 1, r["target"], max(xe, xk + 25), r["target"], 3, soft=True)
            P.box(xe, r["exit_price"], xe, r["exit_price"], 11)
    bad = 0
    bad += P.label(X(oe), old, "前の入り", "#404040", not buy) > 0
    short = {"損切り": "損切り", "利確": "利確", "勢いなしで降りる": "勢いなし", "勢いが止まったので利確": "勢い止まり", "データの終わり": "データ末"}
    for r, tag in zip(A, tags):
        if r["status"] != "entry": continue
        x0, xk, xe = X(r["iL"]), X(r["k"]), X(r["exit_bar"])
        x = xk + 1
        bad += P.label(x, r["entry"], f"{tag}入る", "black", buy) > 0
        bad += P.label(x0, r["L"], f"{tag}止まった所", "black", not buy) > 0
        bad += P.label(xk, H_[xk] if buy else Lw[xk], f"{tag}勢いの足", "#a05a00", buy) > 0
        bad += P.label((x + max(xe, x + 8)) / 2, r["stop"], f"{tag}損切り", RED, not buy) > 0
        bad += P.label(xe, r["exit_price"], f"{tag}出口 {short[r['exit_kind']]}", PINK, buy) > 0
    for r, tag in zip(A, tags):
        if r["status"] == "entry": continue
        bad += P.label(X(r["k"]) + 1, r["entry"], f"{tag}見送り", "#333333", buy, fs=15) > 0
    for b in used:
        if b in keep:
            bad += P.label(X(b), H_[X(b)] if buy else Lw[X(b)], "線から離れた", BLUE, buy, fs=14) > 0
    for q, (x, kind) in enumerate(shown_events):
        bad += P.label(x, ylo + (.5 - .06 * (q % 3)) * (yhi - ylo), kind, BLUE, True, fs=15) > 0

    size = "大きい波" if s["size"] == "BIG" else "小さい波"
    d = pd.Timestamp(s["time_jst"])
    fig.text(.012, .967, f"{s['name']}  {size}・{'買い' if buy else '売り'}  前の入り {d.year}年{d.month}月{d.day}日(日本時間)  新しい入り方の見本", fontsize=28, fontweight="bold", va="center")
    fig.text(.012, .928, "5分足。青=線(帯±3pips) / 灰★=前の入り / 青○=線から離れた / ▲▼=止まった所 / 紫=そこからの高値・安値 / 橙=勢いの足",
             fontsize=15, va="center")
    fig.text(.012, .901, "黒★=入る / 赤点線=損切り / 金=利確 / ×=出口 / 白◇=見送り(a,b…) / 足は売値(Bid)" + cut_note, fontsize=15, va="center")

    # text box
    lines = [("前の入り方", True, "#404040"), (f"{md(d)} 入る値段 {old:.3f}", False, "#404040"),
             (f"損切りまで {100 * sg * (old - ostop):.1f}pips", False, "#404040"), ("新しい入り方", True, "black")]
    for r, tag in zip(A, tags):
        t = pd.Timestamp(mk.t[r["km"]]) + JST
        if r["status"] == "entry":
            lines.append((f"{tag} {md(t)} 入った", True, "black"))
            lines.append((f"  {r['entry']:.3f} 線から{r['line_pips']:+.1f}pips", False, "black"))
            lines.append((f"  損切り {r['stop_pips']}pips(ATR×{r['m5x']})", False, "black"))
            lines.append((f"  利確まで 損切りの{r['rr']}倍", False, "black"))
            lines.append((f"  出口 {r['exit_kind']}", False, "black"))
            lines.append((f"   {r['pips']:+.1f}pips", False, "black"))
            if r["wide"]: lines.append(("  ※損切りが広い(5分足ATRの3倍超)", False, RED))
            if r["spread"] > .03 + 1e-9: lines.append((f"  ※スプレッドが広い {100 * r['spread']:.1f}pips", False, RED))
            if r["line_pips"] < 0: lines.append(("  ※入る値段が線の反対側", False, RED))
        else:
            why_ = {"見送り(RR)": "利確が2倍未満", "見送り(線から遠い)": "線から遠い", "見送り(利確先なし)": "利確の先がない"}[r["status"]]
            lines.append((f"{tag} {md(t)} 見送り:{why_}", False, "black"))
            lines.append((f"  線から{r['line_pips']:+.1f} 損切り{r['stop_pips']} 利確{r['rr']}倍", False, GREY))
        if r["dup"]: lines.append((f"  同じ入り({r['dup']})", False, RED))
    if not A:
        lines.append(("合図なし(入らない)", True, RED))
        if not deps: lines.append(("  線から離れなかった(1時間足ATR分)", False, "black"))
    if skipped:
        lines.append(("ほかに数えなかった合図:", False, GREY))
        nm = {"5分足の終値が線の10pips先(線割れ)": "終値が線の10pips先", "止まった所が線の10pipsより先": "止まった所が10pips超", "次の足がない(週末など)": "次の足がない"}
        lines += [(f"  {nm[k]} {v}回", False, GREY) for k, v in skipped.items()]
    lines.append(("終わり:", False, GREY))
    lines.append((f"  {why}", False, GREY))
    avail = .87 - .055                                     # compact when there are many attempts
    if len(lines) * .0245 > avail:
        lines = [x for x in lines if x[0] != ""]
        merged = []
        for x in lines:
            if x[0].startswith("   ") and x[0].endswith("pips"):
                merged[-1] = (merged[-1][0] + " " + x[0].strip(), merged[-1][1], merged[-1][2])
            else: merged.append(x)
        lines = merged
    step_y = min(.0262, avail / len(lines))
    fs = min(17, step_y * 13.5 * 72 / 1.22)
    for q, (text, bold, c) in enumerate(lines):
        fig.text(.787, .872 - q * step_y, text, fontsize=fs, va="top", color=c, fontweight="bold" if bold else "normal")
    fig.text(.012, .022, T.FOOT + "    (実験の絵。勝ち負けの合計は出していない。数字の決め方は AI の仮定)", fontsize=18, va="center")

    # self check: every text stays inside the picture
    fig.canvas.draw(); rr = fig.canvas.get_renderer(); W, Hh = fig.get_size_inches() * fig.dpi
    clipped = [t.get_text() for t in fig.texts + ax.texts
               if (lambda e: e.x0 < 0 or e.y0 < 0 or e.x1 > W + 1 or e.y1 > Hh + 1)(t.get_window_extent(rr))]
    fig.savefig(OUT / f"{s['name']}.png", dpi=80); plt.close(fig)
    print(s["name"], f"bars={n}", f"overlap={bad}" if bad else "", f"clipped={clipped}" if clipped else "", flush=True)


def contact(names):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", 30)
    for p in range(0, len(names), 6):
        img = Image.new("RGB", (1920, 540 * 3 + 50), "white")
        for q, n in enumerate(names[p:p + 6]):
            x, y = 960 * (q % 2), 540 * (q // 2)
            img.paste(Image.open(OUT / f"{n}.png").convert("RGB").resize((960, 540), Image.LANCZOS), (x, y))
            ImageDraw.Draw(img).rectangle([x, y, x + 959, y + 539], outline="#999999")
        ImageDraw.Draw(img).text((20, 1628), T.FOOT + f"   {names[p]}〜{names[min(p + 5, len(names) - 1)]}", font=font, fill="black")
        img.save(OUT / f"contact_{p // 6 + 1}.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    S = T.scenes().to_dict("records")
    if sys.argv[1:] == ["contact"]:
        contact([s["name"] for s in S])
    else:
        mk = T.Market(gen.load_m1())
        for s, x in T.run_all(mk):
            if not sys.argv[1:] or s["name"] in sys.argv[1:]:
                draw(mk, s, x)
