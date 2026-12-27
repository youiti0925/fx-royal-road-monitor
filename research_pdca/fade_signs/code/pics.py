"""python -B pics.py : pictures only (no totals). 実験."""
import importlib.util
from fade import *
_s = importlib.util.spec_from_file_location("dowpics", ROOT / "research_pdca/dow_ride/code/pics.py")
dp = importlib.util.module_from_spec(_s); _s.loader.exec_module(dp)
plt = dp.plt
OUT = ROOT / "docs/research/round116"
NAMES = {"F1": "F1 高値が下がった", "F2": "F2 高値が出ず足が小さくなる", "F3": "F3 逆向きの大きい足・長いヒゲ",
         "F4": "F4 目立つ高値・切りのいい値で止まる", "F5": "F5 20本平均を逆にまたぐ(資料)",
         "F6": "F6 MACDの勢いが逆行(資料)", "F7": "F7 MACDの2本線が逆に交差(資料)"}
STYLE = {"F1": ("v", "#d32f2f"), "F2": ("s", "#ef6c00"), "F3": ("D", "#6a1b9a"), "F4": ("o", "#1565c0"),
         "F5": ("P", "#00897b"), "F6": ("*", "#c2185b"), "F7": ("X", "#5d4037")}


def figure(X, tf, j0, j1, head, path):
    W = X.W
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(24, 22), dpi=100, gridspec_kw=dict(height_ratios=[1.55, 1]))
    fig.subplots_adjust(left=.25, right=.992, top=.915, bottom=.1, hspace=.16)
    t = dp.panel(ax, W, tf, j0, j1, "DOW", "値動きと乗り降り（波に乗る。緑=買い中、赤=売り中）")
    want, level, P = W.D[tf]
    d, J = W.whole(tf, want)
    n = j1 - j0
    # rides across the whole period (not cut at the year boundary), signs recomputed from the same per-year rides
    seen = set()
    for y in (1, 2):
        for r in X.rides[tf, y]:
            col = "#2eaa4f" if r["side"] > 0 else "#e0403a"
            opn = {q["bar"]: q["open"] for q in r["rows"]}
            for k, i in enumerate(r["bars"]):
                if not j0 <= i < j1 or (i, r["side"]) in seen: continue
                seen.add((i, r["side"]))
                bx.axvspan(i - j0 - .5, i - j0 + .5, color=col, alpha=.10, lw=0)
                for row, s in enumerate(SIGNS):
                    if not r["fire"][s][k]: continue
                    mk, c = STYLE[s]
                    good = opn.get(i, -1) > 0
                    bx.plot(i - j0, row, mk, ms=17, mfc=c if good else "white", mec=c, mew=2.5, zorder=5)
    bx.set_xlim(ax.get_xlim()); bx.set_ylim(len(SIGNS) - .4, -.6)
    bx.set_yticks(range(len(SIGNS)), [NAMES[s] for s in SIGNS], fontsize=23)
    for lab, s in zip(bx.get_yticklabels(), SIGNS): lab.set_color(STYLE[s][1])
    bx.set_xticks(ax.get_xticks(), [q.get_text() for q in ax.get_xticklabels()]); bx.tick_params(axis="x", labelsize=22)
    bx.grid(alpha=.3); bx.set_title("勢いが弱った合図が出た足（乗っている間だけ）", fontsize=30, loc="left", pad=10)
    fig.text(.5, .995, dp.BANNER, ha="center", va="top", fontsize=30, color="#a00000", bbox=dict(fc="#fff2f2", ec="#a00000"))
    fig.text(.5, .962, f"【実験】{head}　{t[0]:%Y/%m/%d}〜{t[-1]:%Y/%m/%d}　{'1時間足' if tf == 'H1' else '4時間足'}", ha="center", va="top", fontsize=34)
    fig.text(.01, .008, "▲=買いで乗った　▼=売りで乗った　黄色の×=降りた　数字=1回の損益(pips)　太い段々の線=「終値で割ったら降りる」線\n"
             "下の段：塗った印=含み益がある時の合図　白抜きの印=含み損・とんとんの時の合図\n"
             "売りの時は上下を逆にして見ている（例：F1は「安値が切り上がった」）", fontsize=24, va="bottom")
    fig.savefig(path); plt.close(fig)


if __name__ == "__main__":
    X = Fade(); W = X.W
    win = dp.p1.windows(W); x = W.S["H1"]
    for kind, jp in (("wave", "波が出ている3週間"), ("box", "行ったり来たりの3週間")):
        J = np.flatnonzero((x["start"] >= win[kind]) & (x["start"] < win[kind] + dp.p1.D21))
        print(kind, x["start"][J[0]], x["start"][J[-1]])
        figure(X, "H1", J[0], J[-1] + 1, jp, OUT / f"h1_{kind}.png")
    t = pd.DatetimeIndex(W.B["H4"]["start"])
    edges = pd.date_range("2022-02-11", "2024-02-01", periods=11)
    for m in (1, 4, 5):
        figure(X, "H4", int(t.searchsorted(edges[m - 1])), int(t.searchsorted(edges[m])), f"ドル円 {m}/10", OUT / f"h4_{m:02d}.png")
