"""python -B cards.py : 6 cards (seed 87, 3 buys 3 sells) of P2 x Q3 (stop beyond the wave start; half at the nearer
swing, half at the previous high). Style of exit_design_pics/cards79.py. Data < 2024-02-01 (own.load)."""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research_pdca/exit_design_pics"))
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import run, own
from own import PIP
import cards79 as C

OUT = ROOT / "docs/research/round81"
SEED = 87
_spread = C.spread
C.spread = lambda ys, gap: _spread(ys, gap * 1.4)   # three-line labels need more room
matplotlib.rcParams["font.family"] = "IPAGothic"


def panel(ax, X, v, b, p, i, legs, after):
    s = v["s"]; M = X.D.B["M15"]; u = b["u"]; up = s > 0
    peak = "山" if up else "谷"; prev = "前の高値" if up else "前の安値"
    iz = p["ia"] + int(np.argmax(X.SIDE[s]["M15"]["h"][p["ia"]:u+1]))
    first = max(0, min(p["ia"] - 8, u - 95))
    last = u
    if after:
        ke = max(k for _, k, _ in legs)
        e = int(np.searchsorted(M["start"], X.D.t[ke], side="right")) - 1
        last = min(e + max(3, (e - first) // 30), len(M["c"]) - 1)
    o, h, l, c = (M[k][first:last+1] for k in "ohlc")
    n = len(c)
    C.candles(ax, o, h, l, c)
    stop, z, q2 = s * p["hard"]["P2"], s * p["z"], s * p["q2"]
    entry = s * p["C"]
    d = lambda v_: f"{abs(v_ - entry) / PIP:.0f}"
    items = [(stop, f"損切り\n波の始まりの少し外\n{d(stop)} pips先", C.RED, (0, (5, 2))),
             (entry, "入る値段", "black", (0, (5, 2)))]
    if p["q2"] < p["z"]:
        items += [(q2, f"利確①（半分）\n手前の{peak}\n{d(q2)} pips先", C.GREEN, (0, (5, 2))),
                  (z, f"利確②（残り）\n{prev}\n{d(z)} pips先", C.GREEN, "-")]
    else:
        items += [(z, f"利確（全部）\n{prev}\n{d(z)} pips先", C.GREEN, "-")]
    ys = [x[0] for x in items]
    C.labelled(ax, n, items, min(l.min(), *ys), max(h.max(), *ys), u - first, room=0.34, size=15,
               height_in=5.6 if not after else 6.0)
    x = u - first
    ax.plot([x], [entry], "o", color="black", ms=10, zorder=7)
    ax.axvline(x, color="black", lw=0.8, alpha=0.4, zorder=1)
    box = dict(fc="white", ec="none", alpha=0.85, pad=1)
    for xi, val, text, above in ((p["ia"] - first, s * p["a"], "波の始まり", not up), (iz - first, z, prev, up)):
        ax.plot([xi], [val], "o", color=C.BLUE, ms=10, zorder=7)
        ax.annotate(text, (xi, val), xytext=(0, 12 if above else -12), textcoords="offset points", ha="center",
                    va="bottom" if above else "top", fontsize=16, color=C.BLUE, bbox=box, zorder=8)
    ax.annotate("入る", (x, entry), xytext=(-80, -40 if up else 40), textcoords="offset points", fontsize=17,
                ha="center", va="center", weight="bold", zorder=8, bbox=dict(fc="white", ec="black", pad=3),
                arrowprops=dict(arrowstyle="-|>", color="black", lw=2))
    if after:
        for price, k, how in legs:
            e = int(np.searchsorted(M["start"], X.D.t[k], side="right")) - 1
            ax.plot([e - first], [price], "*", color=C.GREEN if how == "target" else C.RED, ms=22, mec="black", zorder=9)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    X = run.Ctx()
    rows = own.rows_for(X.vis, "E2").sort_values("time").reset_index(drop=True)
    trades = []
    for r in rows.itertuples():
        v = X.byid[r.visit]; b = next(x for x in v["bars"] if x["u"] == r.u)
        x = X.cells_at(v, b).get(("P2", "Q3"))
        if x: trades.append((r, v, b, x))
    rng = np.random.default_rng(SEED)
    pick = []
    for s in (1, -1):
        pool = [j for j, t in enumerate(trades) if t[0].s == s]
        pick += list(rng.choice(pool, 3, replace=False))
    for n, j in enumerate(sorted(pick), 1):
        r, v, b, res = trades[j]; s = r.s
        p = X.places(v, b); i = X.minute(p["sig"]); px = X.SIDE[s]["fill"][i]
        legs = []
        for tg in (p["q2"], p["z"]) if p["q2"] < p["z"] else (p["z"],):
            ex, k, how = X.walk(s, i, p["hard"]["P2"], X.N, tg)
            legs.append((s * ex, k, how))
        pips = float(np.mean([(s * e - px) / PIP for e, _, _ in legs])) - run.EXTRA
        assert abs(pips - res["pips"]) < 1e-6
        jst = pd.Timestamp(r.time) + pd.Timedelta("9h")
        act = "買い" if s > 0 else "売り"
        frame = "4時間足の波" if r.htf == "H4" else "1時間足の波"
        for after in (False, True):
            fig = plt.figure(figsize=(C.W + 1.3, 9.6), dpi=C.DPI)
            fig.text(0.04, 0.962, f"{n}番　{act}　{'そのあと' if after else '入る時'}", fontsize=26, weight="bold", va="center")
            fig.text(0.04, 0.920, f"ドル円　{jst.year}年{jst.month}月{jst.day}日 {jst:%H:%M}（日本時間）", fontsize=16, va="center")
            fig.text(0.04, 0.888, f"15分足の絵（波は{frame}）", fontsize=15, va="center")
            ax = fig.add_axes([0.04, 0.165, 0.92, 0.695])
            panel(ax, X, v, b, p, i, legs, after)
            if after:
                names = {"target": "利確", "stop": "損切り", "end": "期間の終わり"}
                how = "、".join(f"{'①' if m == 0 else '②'}{names[h]}" for m, (_, _, h) in enumerate(legs)) if len(legs) > 1 else names[legs[0][2]]
                word = f"勝ち +{pips:.0f} pips" if pips > 0 else f"負け −{-pips:.0f} pips"
                fig.text(0.5, 0.125, word, fontsize=30, weight="bold", ha="center", color=C.GREEN if pips > 0 else C.RED)
                h = res["hours"]
                dur = f"{h*60:.0f}分" if h < 1 else f"約{h:.0f}時間" if h < 48 else f"約{h/24:.0f}日（休みの日も含む）"
                fig.text(0.5, 0.075, f"{how}　／　終わるまで {dur}", fontsize=15, ha="center")
                fig.text(0.5, 0.043, "★＝終わった所。1分遅れで入り、0.5pipsを引いた数字", fontsize=13, ha="center")
            C.footer(fig)
            fig.savefig(OUT / f"card_{n:02d}{'_after' if after else ''}.png", dpi=C.DPI)
            plt.close(fig)
        print(n, jst, act, r.htf, "pips %.1f" % pips, [(h, round(e, 3)) for e, _, h in legs], "stop %.3f" % (s * p["hard"]["P2"]),
              "a %.3f z %.3f q2 %.3f" % (s * p["a"], s * p["z"], s * p["q2"]))
    for suf in ("", "_after"):
        C.sheet([OUT / f"card_{n:02d}{suf}.png" for n in range(1, 7)], OUT / f"cards{suf}.png")


if __name__ == "__main__":
    main()
