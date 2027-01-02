"""python -B pics.py : pictures only (no totals). 実験."""
import importlib.util
from tp import *
_s = importlib.util.spec_from_file_location("dowpics", ROOT / "research_pdca/dow_ride/code/pics.py")
dp = importlib.util.module_from_spec(_s); _s.loader.exec_module(dp)
plt = dp.plt
OUT = ROOT / "docs/research/round117"
JST = pd.Timedelta("9h")


def figure(X, tf, j0, j1, head, path):
    W = X.W; x = W.S[tf]; n = j1 - j0
    H = 17.0
    fig, ax = plt.subplots(figsize=(24, H), dpi=100)
    fig.subplots_adjust(left=.045, right=.992, top=1 - 2.1 / H, bottom=3.4 / H)
    t = dp.panel(ax, W, tf, j0, j1, "DOW", "緑=買い中　赤=売り中　　横の点線=利確の場所（乗った時にはもう分かっていた線）")
    for q in list(ax.texts): q.remove()
    lo, hi = ax.get_ylim(); l, h = W.B[tf]["l"][j0:j1].min(), W.B[tf]["h"][j0:j1].max()
    R = h - l; lo = l - .5 * R; hi = h + .2 * R
    ax.set_ylim(lo, hi)
    pos = lambda i: int(np.searchsorted(x["start"], W.t[i], side="right") - 1 - j0)
    shown = 0; seen = []; hname = "4時間足" if tf == "H1" else "日足"
    for y in (1, 2):
        for r in X.rides[tf, y]:
            p, q = pos(r["i"]), pos(r["j"])
            if q < 0 or p >= n: continue
            side = r["side"]; res = X.results(r)
            a, b = max(p, 0) - .5, min(q, n - 1) + .5
            word = "高値" if side > 0 else "安値"
            for lev, mm, col, start in ((r["L1"], r["m1"], "#0050d0", r["i"]), (r["L2"], r["m2"], "#e07800", r["m1"])):
                if lev is None: continue
                s = max(pos(start), 0) - .5
                e = b if mm is None else min(max(pos(mm), 0), n - 1) + .5
                if mm is not None and pos(mm) < 0: continue
                v = lev["price"]
                if lo < v < hi - .08 * R:
                    ax.plot([s, e], [v, v], "--", color=col, lw=3.5, zorder=8)
                    if not any(abs(v - sv) < .05 * R and abs(s - ss) < .2 * n for sv, ss in seen):
                        seen.append((v, s))
                        ax.text(s, v, f"{hname}の{word} {v:.2f}（{lev['date']:%y/%-m/%-d}）", fontsize=19, color=col, va="bottom", zorder=12,
                            bbox=dict(fc="white", ec="none", alpha=.75, pad=1))
                else:
                    edge = hi - .05 * R if v > l else lo + .38 * R
                    ax.annotate(f"利確の場所は画面の外 {v:.2f}", (s, edge), fontsize=19, color=col, zorder=12)
                if mm is not None and 0 <= pos(mm) < n:
                    ax.plot(pos(mm), v, "*", ms=30, color=col, mec="black", mew=1.5, zorder=13)
            mid = min(max((a + b) / 2, n * .05), n * .95)
            yy = lo + (.01 + .12 * (shown % 3)) * R
            note = f"目標なし" if r["L1"] is None else ("届いた" if r["m1"] is not None else "届かず")
            ax.text(mid, yy, f"今まで{r['pips']:+.0f}\n半分利確{res['P1-half'][0]:+.0f}\n{note}" + ("*" if p < 0 or q >= n else ""),
                    ha="center", va="bottom", fontsize=19, weight="bold", color="#0a6b26" if side > 0 else "#a0141a", zorder=11,
                    linespacing=1.05)
            shown += 1
    fig.text(.5, 1 - .1 / H, dp.BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, 1 - .8 / H, f"【実験】{head}　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　{'1時間足' if tf == 'H1' else '4時間足'}　利確の場所＝{hname}の前の高値・安値",
             ha="center", va="top", fontsize=34)
    fig.text(.01, .1 / H,
             "▲=買いで乗った　▼=売りで乗った　黄色の×=今までのやり方で降りた　太い段々の線=「終値で割ったら降りる」線\n"
             f"青い点線=最初の利確の場所（乗った所より先で一番近い{hname}の高値・安値）　橙の点線=その次の場所　★=そこに届いて利確した\n"
             "数字=1回の損益(pips、費用込み)「今まで」=最後まで持つ　「半分利確」=青い線で半分だけ利確　「目標なし」=先に高値・安値が無い\n"
             "*=画面の外まで続く回", fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    X = TP(); W = X.W; x = W.S["H1"]
    for name, a, b, jp in (("h1_202203", "2022-03-14", "2022-04-04", "3週間（2022年3月）"), ("h1_202309", "2023-08-28", "2023-09-18", "3週間（2023年9月）")):
        J = np.flatnonzero((x["start"] >= np.datetime64(a, "ns")) & (x["start"] < np.datetime64(b, "ns")))
        figure(X, "H1", J[0], J[-1] + 1, jp, OUT / f"{name}.png")
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    for m in (1, 4, 5):
        figure(X, "H4", int(t.searchsorted(edges[m - 1])), int(t.searchsorted(edges[m])), f"ドル円 {m}/10", OUT / f"h4_{m:02d}.png")
