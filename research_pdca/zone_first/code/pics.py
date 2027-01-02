"""python -B pics.py : R3x E2a first-arrival trades, two sheets (../PREREG.md). EXPERIMENT."""
from zf import *
from pics12 import plt, candles                        # drawing helper only
from matplotlib.patches import Rectangle

OUT = ROOT / "docs/research/round146"


def sheet(X, L, nos, total, path):
    h1, t = X.B["H1"], X.t
    fig = plt.figure(figsize=(24, 33), dpi=100)
    fig.text(.5, .997, "観測専用 / READY通知不可 / 売買未使用", ha="center", va="top", fontsize=34, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .977, "【実験】波のあと、はじめて半分〜6割まで戻した所で入った取引", ha="center", va="top", fontsize=42, weight="bold")
    fig.text(.5, .958, f"1時間足。青い太い矢印＝大きい波、オレンジの帯＝波を半分〜6割戻した所、赤い三角＝入った所（全{total}回）", ha="center", va="top", fontsize=28)
    for q, (u, no) in enumerate(zip(L, nos)):
        w, sg = u["wave"], u["side"]; up = sg > 0
        T = X.m["end"][u["sig"]["i"]]
        end1 = int(np.searchsorted(h1["end"], T, side="right"))
        x0 = int(np.searchsorted(h1["start"], w["s_time"]))
        xe = int(np.searchsorted(h1["start"], X.m["start"][u["e"]], side="right")) - 1
        a = max(x0 - max(8, (end1 - x0) // 8), 0); n = end1 - a
        ax = fig.add_axes([.05 + .49 * (q % 2), .655 - .305 * (q // 2), .43, .235])
        o, h, l, c = (h1[z][a:end1] for z in "ohlc")
        j0 = int(np.searchsorted(X.m["start"], h1["end"][end1 - 1])); j1 = u["sig"]["i"] + 1    # unfinished hour, M5 up to the signal bar
        if j1 > j0:
            o, h, l, c = np.r_[o, X.m["o"][j0]], np.r_[h, X.m["h"][j0:j1].max()], np.r_[l, X.m["l"][j0:j1].min()], np.r_[c, X.m["c"][j1 - 1]]
            n += 1
        candles(ax, o, h, l, c)
        xS = x0 - a + int(np.argmin(sg * h1["l" if up else "h"][x0:x0 + 4]))
        xE = xe - a
        y50, y618 = w["E"] - sg * .5 * w["size"], w["E"] - sg * .618 * w["size"]
        ax.add_patch(Rectangle((xE, min(y50, y618)), n + n * .06 - xE, abs(y50 - y618), fc="#ffb000", alpha=.38, zorder=0))
        ax.annotate("", xy=(xE, w["E"]), xytext=(xS, w["S"]), arrowprops=dict(arrowstyle="-|>", color="#0044dd", lw=9, mutation_scale=55, alpha=.8), zorder=8)
        ax.plot(n - .5, u["entry"], "^" if up else "v", ms=30, color="#d00000", mec="white", mew=3, zorder=12)
        ax.annotate("入る", (n - .5, u["entry"]), xytext=(0, -62 if up else 62), textcoords="offset points", ha="center", va="center", fontsize=30, weight="bold", color="#d00000",
                    bbox=dict(fc="white", ec="#d00000"), zorder=13)
        lo, hi = min(l.min(), w["S"], w["E"], u["entry"]), max(h.max(), w["S"], w["E"], u["entry"]); R = hi - lo
        ax.set_ylim(lo - .2 * R, hi + .1 * R); ax.set_xlim(-1, n + n * .06)
        D = pd.DatetimeIndex(np.r_[h1["start"][a:end1], h1["end"][end1 - 1:end1]][:n]) + JST
        ticks = np.linspace(0, n - 1, 4).astype(int)
        ax.set_xticks(ticks, [f"{D[i].month}/{D[i].day}" for i in ticks]); ax.tick_params(labelsize=24); ax.grid(alpha=.22)
        d = pd.Timestamp(t[u["i"]]) + JST
        res = f"取れた ＋{u['pips']:.1f}" if u["pips"] > 0 else f"負け −{-u['pips']:.1f}"
        hrs = (t[u["i"]] - X.m["start"][u["e"]]) / np.timedelta64(1, "h")
        ax.set_title(f"{no}番　{d:%Y/%m/%d %H:%M}　{'上げ波の押し目で買い' if up else '下げ波の戻りで売り'}\n結果：{res} pips\n"
                     f"波の{u['pct']:.0f}%戻り　波の先から{hrs:.0f}時間後（週末も数える）", fontsize=27, color="#0a6a24" if u["pips"] > 0 else "#900000")
        print(path.name, no, f"{d:%Y-%m-%d %H:%M}", up, round(float(u["pips"]), 1), round(float(u["pct"]), 1), round(float(hrs)), "wave", round(w["S"], 2), round(w["E"], 2), "pips size", round(w["size"] * 100))
    fig.text(.05, .008, "半分〜6割は資料。波の選び方・「はじめて」の決め方・降り方は AI の仮の決め方。所有者は未確認。王道の検証ではない。", fontsize=28)
    fig.savefig(path); plt.close(fig)


def main():
    X = Env()
    C = candidates(X, "R3x", sorted(detect(X.m, "E2a"), key=lambda s: s["end"]))
    L = sorted(build(X, C, "E2a", "F", "R3x"), key=lambda u: u["i"])
    n = len(L); N = n // 12
    idx = list(range(n)) if n <= 12 else [k * N for k in range(12)]
    for s, name in enumerate(("first_1.png", "first_2.png")):
        part = idx[6 * s:6 * s + 6]
        if part: sheet(X, [L[k] for k in part], [k + 1 for k in part], n, OUT / name)
    for u in L:   # ADDED AFTER results, description only
        print("extra: hours wave end -> first M5 touch of 50%", end=" ")
        sg = u["side"]; low = X.m["l" if sg > 0 else "h"][u["e"] + 1:]
        j = u["e"] + 1 + int(np.argmax(sg * (u["wave"]["E"] - low) >= .5 * u["wave"]["size"] - 1e-9))
        print(round(float((X.m["start"][j] - X.m["start"][u["e"]]) / np.timedelta64(1, "h"))), "; touch -> entry", round(float((X.t[u["i"]] - X.m["start"][j]) / np.timedelta64(1, "h")), 1))
    for rule in RULES:
        H = Hold(X, rule); A, _ = H.arrivals(50)
        v = [(X.m["start"][a["n"]] - X.m["start"][a["e"]]) / np.timedelta64(1, "h") for a in A]
        print("extra:", rule, "all arrivals at 50, median hours from wave end", round(float(np.median(v))))


if __name__ == "__main__":
    main()
