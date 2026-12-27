"""python -B cards.py : 6 cards (before / after), base 50% E1 waiting-order trades, seed 91. EXPERIMENT."""
import sys
import numpy as np, pandas as pd
import run, own
from run import PIP
sys.path.insert(0, str(run.HERE.parent / "exit_design_pics"))
import matplotlib.pyplot as plt
import cards79 as C

OUT = run.HERE.parents[1] / "docs/research/round87"


def wave(P, ax, W, r):
    B, M = W.D.bars(r["htf"]), W.D.bars("M15")
    u, s = r["tu"] - 1, r["s"]
    j = int(np.searchsorted(B["end"], M["end"][u], side="right")) - 1
    o, h, l, c = (list(B[k][:j+1]) for k in "ohlc")
    x0 = int(np.searchsorted(M["start"], B["end"][j]))
    if x0 <= u:
        o.append(M["o"][x0]); h.append(M["h"][x0:u+1].max()); l.append(M["l"][x0:u+1].min()); c.append(M["c"][u])
    o, h, l, c = map(np.array, (o, h, l, c))
    ia = r["q"]
    iz = int(np.searchsorted(B["start"], M["start"][r["ti"]], side="right")) - 1
    if M["start"][r["ti"]] >= B["end"][j]: iz = len(c) - 1
    a, z = s * r["a"], s * r["z"]
    lft = max(0, min(min(ia, iz) - 15, len(c) - 80))
    ia, iz = ia - lft, iz - lft
    o, h, l, c = (v[lft:] for v in (o, h, l, c))
    C.candles(ax, o, h, l, c)
    C.labelled(ax, len(c), [(s * r["P"], "半分\n（注文の値段）", C.ORANGE, "-")],
               min(l.min(), a, z), max(h.max(), a, z), min(ia, iz), height_in=4.4, size=15)
    ax.plot([ia, iz], [a, z], color=C.GREEN, lw=6, zorder=5, alpha=0.85)
    ax.plot([ia, iz], [a, z], "o", color=C.GREEN, ms=11, zorder=6)
    box = dict(fc="white", ec="none", alpha=0.85, pad=1)
    for x, v, text, below in ((ia, a, "始まり", s > 0), (iz, z, "終わり", s < 0)):
        ax.annotate(text, (x, v), xytext=(0, -14 if below else 14), textcoords="offset points", ha="center",
                    va="top" if below else "bottom", fontsize=16, color=C.GREEN, bbox=box, zorder=7)
    name = "4時間足" if r["htf"] == "H4" else "1時間足"
    P.head(ax, f"② {name}：波（緑の太い線）", "波の半分の所に、先に注文を置く")


def entry(P, ax, W, r, q, after):
    M = W.D.bars("M15"); s = r["s"]
    u = r["tu"] - 1                                   # last closed bar before price arrives
    pu = r["pu"]                                      # the order was first placed at this close
    a0 = max(0, min(pu - 20, u - 95))
    xe = None
    if after:
        e = int(np.searchsorted(M["start"], np.datetime64(W.t[q["k"]]), side="right")) - 1
        last = min(e + max(4, (e - a0) // 25), len(M["c"]) - 1)
    else:
        last = u
    o, h, l, c = (M[k][a0:last+1] for k in "ohlc")
    n = len(c)
    C.candles(ax, o, h, l, c)
    P_, stop, tg = s * q["px"], s * q["stop"], s * q["target"]
    sd, td = abs(P_ - stop) / PIP, abs(tg - P_) / PIP
    act = "買い" if s > 0 else "売り"
    items = [(tg, f"利確の注文\n{td:.0f} pips先", C.GREEN, (0, (5, 2))),
             (P_, f"待っている\n{act}注文", C.ORANGE, "-"),
             (stop, f"損切り\n{sd:.0f} pips先", C.RED, (0, (5, 2)))]
    x = pu - a0
    C.labelled(ax, n, items, min(l.min(), stop, tg), max(h.max(), stop, tg), max(0, x), room=0.3,
               height_in=4.4 if not after else 6.0)
    ax.axvline(x, color=C.ORANGE, lw=1.5, ls=":", zorder=1)
    ax.text(x, 0.99, "注文を置いた", transform=ax.get_xaxis_transform(), fontsize=13, color=C.ORANGE, ha="center", va="top",
            bbox=dict(fc="white", ec="none", pad=1), zorder=7)
    if not after:
        P.head(ax, "③ 15分足：値段が来る前に置く", "値段が線まで来たら、自動で注文が成立する")
    else:
        xf = int(np.searchsorted(M["start"], np.datetime64(W.t[q["i"]]), side="right")) - 1 - a0
        xe = int(np.searchsorted(M["start"], np.datetime64(W.t[q["k"]]), side="right")) - 1 - a0
        ax.plot([xf], [P_], "o", color="black", ms=11, zorder=8)
        ax.annotate("注文成立", (xf, P_), xytext=(-60, -34 if s > 0 else 34), textcoords="offset points", fontsize=15,
                    ha="center", va="center", weight="bold", zorder=9, bbox=dict(fc="white", ec="black", pad=3),
                    arrowprops=dict(arrowstyle="-|>", color="black", lw=2))
        px = tg if q["how"] == "target" else stop if q["how"] == "stop" else P_ + s * q["pips"] * PIP
        ax.plot([xe], [px], "*", color=C.GREEN if q["pips"] > 0 else C.RED, ms=22, mec="white", zorder=10)
        P.head(ax, "15分足：そのあと", "★の所で終わった")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    W = run.World()
    dirs, waves, etf = run.FRAMES["base"]
    pulls = []
    for htf in waves:
        for s in (1, -1):
            lv, ok = run.levels(W, htf, s, dirs, etf)
            pulls += run.orders(W, lv, ok, htf, s, etf, 0.5)
    for r in pulls: r["vyear"] = run.year_of(r["ttime"]) if r["touched"] else 0
    trades = []
    for y in (1, 2):
        for r in run.once([r for r in pulls if r["vyear"] == y]):
            k = run.fill_minute(W, r["s"], r["P"], r["tk"], r["cancel"], 0.1)
            if k is None: continue
            q = run.trade(W, r["s"], etf, "E1", r["a"], r["z"], r["buf"], r["tu"] - 1, k, r["P"], False, 0.5, 0.1)
            if q is not None: trades.append((r, q))
    trades.sort(key=lambda x: x[0]["ttime"])
    print("trades", len(trades), "total pips", round(sum(q["pips"] for _, q in trades)))
    pick = sorted(np.random.default_rng(91).choice(len(trades), 6, replace=False))
    P = C.Pics.__new__(C.Pics)
    P.D = own.Data.__new__(own.Data); P.D.B = W.D.B; P.D.t = W.t
    W.D.bars("D")
    P.line = C.direction_line(W.D.B["D"])
    before, after = [], []
    for n, ix in enumerate(pick, 1):
        r, q = trades[ix]; s = r["s"]
        rr = pd.Series(dict(s=s, time=pd.Timestamp(W.D.bars("M15")["end"][r["tu"] - 1])))
        fig = plt.figure(figsize=(C.W, C.H), dpi=100)
        C.title(fig, rr, f"実験{n}", 0.978, 0.955)
        a1, a2, a3 = (fig.add_axes(p) for p in ([0.04, 0.705, 0.92, 0.180], [0.04, 0.370, 0.92, 0.260], [0.04, 0.035, 0.92, 0.260]))
        P.daily(a1, rr); wave(P, a2, W, r); entry(P, a3, W, r, q, False)
        C.footer(fig)
        p = OUT / f"card_{n}.png"; fig.savefig(p, dpi=100); plt.close(fig); before.append(p)

        fig = plt.figure(figsize=(C.W, 9.0), dpi=100)
        C.title(fig, rr, f"実験{n}", 0.962, 0.920)
        ax = fig.add_axes([0.04, 0.165, 0.92, 0.590])
        entry(P, ax, W, r, q, True)
        col = C.GREEN if q["pips"] > 0 else C.RED
        word = f"勝ち +{q['pips']:.0f} pips" if q["pips"] > 0 else f"負け −{-q['pips']:.0f} pips"
        fig.text(0.5, 0.120, word, fontsize=32, weight="bold", ha="center", va="center", color=col)
        mins = (W.t[q["k"]] - W.t[q["i"]]) / np.timedelta64(1, "m")
        dur = f"{mins:.0f}分" if mins < 60 else f"約{mins/60:.0f}時間" if mins < 2880 else f"約{mins/1440:.0f}日（休みの日も含む）"
        fig.text(0.5, 0.050, f"注文成立から終わるまで {dur}\n売値・買値の差と、損切りのすべり0.5pipsを入れた数字", fontsize=13,
                 ha="center", va="center", linespacing=1.4)
        C.footer(fig)
        p = OUT / f"card_{n}_after.png"; fig.savefig(p, dpi=100); plt.close(fig); after.append(p)
        print(n, pd.Timestamp(W.t[q["i"]]) + pd.Timedelta("9h"), "buy" if s > 0 else "sell", r["htf"],
              "stop %.1f target %.1f pips %.1f" % (q["risk"], (q["target"] - q["px"]) / PIP, q["pips"]), q["how"])
    C.sheet(before, OUT / "cards.png"); C.sheet(after, OUT / "cards_after.png")


if __name__ == "__main__":
    main()
