"""python -B pics.py : 6 shapes of the small size (fixed every-N-th rule in ../PREREG.md), all entries on one picture. EXPERIMENT."""
from e3 import *
sys.path.insert(0, str(ROOT / "research_pdca/line_turn/code"))
import pics as P0                                             # noqa: E402  (drawing helpers only)
import matplotlib.pyplot as plt

OUT = ROOT / "docs/research/round127"
JST, BC = P0.JST, P0.BC
ENT = [("E1", "①", "2つ目の{w}で{d}始めたら（資料にない入り方・AIの仮定）", "#7b1fa2"),
       ("E2a", "②", "首の線を抜けたらすぐ（確かめなし・比べる用）", "#8a6d00"),
       ("E2", "②'", "首の線を抜けたのを確かめてから（今までの形）", "#111111"),
       ("E3", "③", "抜けた後、首の線まで戻って跳ね返ったら", "#00695c")]
HOW = {"stop": "損切り", "tp": "利確", "k14": "1時間足の崩れで終了", "end": "期間の終わり"}


def picture(W, no, nth, total, key, sig, path):
    b, t = W.B["M15"], W.t
    sg, i1 = key; up = sg > 0; word = "底" if up else "天井"; verb = "買い" if up else "売り"
    res = {}
    for e, s in sig.items():
        i = int(np.searchsorted(t, b["end"][s["i"]]))
        entry = W.ao[i] if up else W.bo[i]
        if i >= len(t) or sg * (entry - s["stop"]) <= 0: continue
        hi = [h for lo, h in ends(t) if lo <= i < h][0]
        res[e] = {m: W.ltrade(dict(s, mode=m), "tp", hi) for m in (("n", "mm", "q7") if e == "E1" else ("mm", "q7"))}
    bar = lambda mi: int(np.searchsorted(b["start"], t[mi], side="right") - 1)
    ref = sig.get("E1") or next(iter(sig.values()))
    neck, iN, p1 = ref["neck"], ref["iN"], ref["p1"]
    last_entry = max(bar(r["mm"]["i"]) for r in res.values())
    last_exit = max(bar(u["j"]) for r in res.values() for u in r.values())
    w = max(last_entry - i1, 24)
    a = max(i1 - max(w // 2, 30), 0)
    e = min(len(b["c"]), max(last_entry + max(w, 40), min(last_exit + 8, last_entry + 2 * max(w, 40))))
    n = e - a
    o, h, l, c = (b[k][a:e] for k in "ohlc")
    fig = plt.figure(figsize=(24, 28), dpi=100)
    ax = fig.add_axes([.075, .36, .745, .565])
    P0.candles(ax, o, h, l, c, lw=1.8 if n < 200 else 1.2)
    anchor = res.get("E1") or next(iter(res.values()))
    any_r = anchor["mm"]
    mm = ref["meas"]
    line_all = W.candidates(ref, any_r["entry"], W.S4, int(np.searchsorted(W.B["H4"]["end"], t[any_r["i"]], side="right")))[1]
    stops = [r["mm"]["stop"] for r in res.values()]
    lo_, hi_ = min([l.min(), *stops, mm]), max([h.max(), *stops, mm])
    R = hi_ - lo_
    near = line_all is not None and lo_ - .5 * R <= line_all <= hi_ + .5 * R
    if near: lo_, hi_ = min(lo_, line_all), max(hi_, line_all)
    R = hi_ - lo_; ylo, yhi = lo_ - .14 * R, hi_ + .14 * R
    ax.set_ylim(ylo, yhi); ax.set_xlim(-2, n + 2)
    A, blo, bhi = ref["A"], ref["lo"], ref["hi"]
    ax.fill_between([-2, n + 2], blo - .25 * A, bhi + .25 * A, color=BC[sg], alpha=.1, lw=0, zorder=1)
    for y in {blo, bhi}: ax.axhline(y, color=BC[sg], lw=5, zorder=1.5)

    labels = []

    def right(y, text, col):
        labels.append([y, text, col])
    ax.plot([i1 - a, n + 2], [neck, neck], color="black", lw=4, zorder=6)
    right(neck, f"首の線 {neck:.3f}\n＝利確ア", "black")
    ax.plot([last_entry - a if "E1" not in res else bar(res["E1"]["mm"]["i"]) - a, n + 2], [mm, mm], color="#00796b", lw=4, ls="-.", zorder=6)
    right(mm, f"利確イ {mm:.3f}\n型の高さぶん", "#00796b")
    if near:
        ax.plot([any_r["i"] and bar(any_r["i"]) - a, n + 2], [line_all] * 2, color="#0a9a3c", lw=5, ls=":", zorder=6)
        right(line_all, f"利確ウ {line_all:.3f}\n先の横線", "#0a9a3c")
    drawn = []
    for name, num, _, col in ENT:
        if name not in res: continue
        u = res[name]["mm"]
        if any(abs(u["stop"] - y) < 1e-6 for y, _ in drawn): continue
        same = "".join(m for nm, m, _, _ in ENT if nm in res and abs(res[nm]["mm"]["stop"] - u["stop"]) < 1e-6)
        x0 = bar(u["i"]) - a
        ax.plot([x0, n + 2], [u["stop"]] * 2, color="#d00000", lw=4, ls="--", zorder=6)
        right(u["stop"], f"損切り {u['stop']:.3f}\n（{same}）", "#d00000")
        drawn.append((u["stop"], same))
    # right-side labels, pushed apart
    labels.sort(); gap = .052 * (yhi - ylo); pos = []
    for y, _, _ in labels: pos.append(max(y, pos[-1] + gap) if pos else y)
    over = pos[-1] - (yhi - gap / 2)
    if over > 0: pos = [p - over for p in pos]
    for (y, text, col), py in zip(labels, pos):
        ax.annotate(text, xy=(n + 2, y), xytext=(n + 2 + .025 * n, py), fontsize=28, weight="bold", color=col, va="center", ha="left",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=col, lw=2), bbox=dict(fc="white", ec=col))
    for x, y, lab in ((i1 - a, p1, f"1つ目の{word}"), (ref["i2"] - a, ref["p2"], f"2つ目の{word}")):
        ax.plot(x, y, "o", ms=32, mfc="none", mec="#7b1fa2", mew=5, zorder=9)
        ax.annotate(lab, xy=(x, y), xytext=((-70 if lab.startswith("1") else 70), -62 if up else 62), textcoords="offset points", fontsize=28, weight="bold", ha="center", va="center", color="#7b1fa2", zorder=15)
    ax.plot(iN - a, neck, "s", ms=18, color="black", zorder=8)
    # entry marks: numbers above (buy) in separate heights, with an arrow to the entry point
    k = 0
    for name, num, _, col in ENT:
        if name not in res: continue
        u = res[name]["mm"]; x = bar(u["i"]) - a
        ax.plot(x, u["entry"], "^" if up else "v", ms=26, color=col, mec="white", mew=2, zorder=12)
        fy = (.95 - .075 * k) if up else (.05 + .075 * k)
        ax.annotate(num, xy=(x, u["entry"]), xytext=(x, ylo + fy * (yhi - ylo)), fontsize=52, weight="bold", color=col, ha="center", va="center",
                    bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=col, lw=4), arrowprops=dict(arrowstyle="->", color=col, lw=3), zorder=20)
        k += 1
    tt = pd.DatetimeIndex(b["start"][a:e]) + JST
    ticks = np.linspace(0, n - 1, 6).astype(int)
    ax.set_xticks(ticks, [f"{tt[i].month}/{tt[i].day} {tt[i]:%H:%M}" for i in ticks]); ax.tick_params(labelsize=26); ax.grid(alpha=.22)
    P0.heads(fig, f"どこで入るか　比べる絵 {nth}/6　（全{total}個の型のうち{no}番目）　{verb}　5分足　{tt[i1 - a]:%Y年%m月%d日}【実験】")
    y = .322
    fig.text(.02, y, "同じ型を4つの入り方で（時刻は日本時間。数字は pips。かっこ内は終わり方）", fontsize=30, weight="bold"); y -= .025
    for name, num, label, col in ENT:
        head = f"{num} " + label.format(w=word, d="上げ" if up else "下げ")
        fig.text(.02, y, head, va="top", fontsize=30, weight="bold", color=col); y -= .0195
        if name not in res:
            line2 = "この型では入らない（合図が出なかった）" if name not in sig else "この型では入れない（合図の時には損切りの値を過ぎていた）"
        else:
            r = res[name]; u = r["mm"]
            parts = []
            for m, lab in (("n", "ア"), ("mm", "イ"), ("q7", "ウ")):
                if m not in r: continue
                v = r[m]
                none = "（目標は通過済み）" if (m == "mm" and np.isnan(v["target"])) or (m == "n" and np.isnan(v["target"])) else ""
                parts.append(f"利確{lab} {v['pips']:+.0f}（{HOW[v['how']]}）{none}")
            line2 = f"{pd.Timestamp(t[u['i']]) + JST:%m/%d %H:%M} に {u['entry']:.3f} で{verb}・損切りまで{u['stopd']:.0f}\n→　" + "　".join(parts)
        fig.text(.045, y, line2, fontsize=26, color=col, va="top", linespacing=1.25); y -= .034 if "\n" in line2 else .022
    q = "" if near else ("　利確ウの横線は先に無い" if line_all is None else f"　利確ウの横線 {line_all:.3f} は画面の外")
    fig.text(.02, .012, f"{'青' if up else '橙'}の太線と薄い帯＝1時間足・4時間足で決めた横線と「線の近く」の範囲。利確アは①だけ。\n{q.strip()}", fontsize=24)
    fig.savefig(path); plt.close(fig)
    print(path.name, no, str(tt[i1 - a]), sg, {e: {m: round(u["pips"]) for m, u in r.items()} for e, r in res.items()})


def main():
    W, S = load("small")
    shapes = {}
    for e, *_ in ENT:
        for s in S[e]:
            if np.searchsorted(W.t, W.B["M15"]["end"][s["i"]]) >= len(W.t): continue
            shapes.setdefault((s["side"], s["i1"]), {}).setdefault(e, s)
    order = sorted(shapes, key=lambda k: min(s["end"] for s in shapes[k].values()))
    n = len(order); N = n // 6
    print("shapes", n, "N", N, {e: sum(e in shapes[k] for k in order) for e, *_ in ENT})
    for q, idx in enumerate(range(0, 6 * N, N), 1):
        picture(W, idx + 1, q, n, order[idx], shapes[order[idx]], OUT / f"shape_{q}.png")


if __name__ == "__main__":
    main()
