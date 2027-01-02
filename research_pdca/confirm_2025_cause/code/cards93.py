"""python -B cards93.py : drawing only. Cards of the registered run A X2 (2025-07..), trade list used as is
(confirm_2025/tables/trades_A_X2.csv). The 12 largest losses and the 6 largest wins, by pips. study_gate.py not passed.
Wave / stop / target are re-derived with the same code (confirm.py wrapper, World.entries); each exit is walked again
only to place the end mark and is asserted equal to the listed pips. No other rule or variant is computed."""
import sys, tempfile
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
RP = HERE.parent
sys.path.insert(0, str(RP / "confirm_2025/code"))
sys.argv = [sys.argv[0], "confirm"]
import confirm as K          # noqa: E402  (loads data and the in-memory date patches; main() is not run)
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
from own import PIP

matplotlib.rcParams["font.family"] = "IPAGothic"
OUT = RP.parent / "docs/research/round93"
GREEN, RED, BLUE, ORANGE = "#1b7f37", "#c62828", "#1457c8", "#c77700"
FOOT = "観測専用 / READY通知不可 / 売買未使用"
JST = pd.Timedelta("9h")
W, H, DPI = 10.0, 15.0, 100


def candles(ax, o, h, l, c, body):
    x = np.arange(len(c))
    ax.vlines(x, l, h, color="#999999", lw=min(1.0, body * 0.4), zorder=2)
    top = np.maximum(np.maximum(o, c), np.minimum(o, c) + 0.004)
    ax.vlines(x, np.minimum(o, c), top, color="#555555", lw=body, zorder=3)
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#bbbbbb")


def date_ticks(ax, start, count=4):
    n = len(start)
    ix = [int(round(v)) for v in np.linspace(0, n - 1, count)]
    ax.set_xticks(ix, [f"{(pd.Timestamp(start[i]) + JST):%-m/%-d}" for i in ix], fontsize=15)


def holes(ax, start, y=0.03):
    """mark places where 4 or more days have no bars."""
    for i in np.flatnonzero(np.diff(start) > np.timedelta64(5, "D")):
        ax.axvline(i + 0.5, color="#8a2be2", lw=2, ls=":", zorder=1)
        ax.text(i + 0.5, y, "欠け", transform=ax.get_xaxis_transform(), color="#8a2be2",
                fontsize=15, ha="center", va="bottom", bbox=dict(fc="white", ec="none", pad=1), zorder=8)


def spread(ys, gap):
    order = np.argsort(ys, kind="stable")
    v = np.array(ys, float)[order]
    for _ in range(300):
        for i in range(1, len(v)):
            d = gap - (v[i] - v[i-1])
            if d > 1e-9:
                v[i-1] -= d / 2; v[i] += d / 2
    out = np.empty_like(v); out[order] = v
    return out


def daily(ax, D, M, s, u):
    """about 4 months of daily bars; the entry day is built from 15m bars only up to the entry."""
    now = M["end"][u]
    j = int(np.searchsorted(D["end"], now, side="right")) - 1          # last finished day
    k0 = int(np.searchsorted(M["start"], D["end"][j]))
    first = max(0, j - 84)
    o, h, l, c = (list(D[k][first:j+1]) for k in "ohlc")
    start = list(D["start"][first:j+1])
    if k0 <= u:
        o.append(M["o"][k0]); h.append(M["h"][k0:u+1].max()); l.append(M["l"][k0:u+1].min()); c.append(M["c"][u])
        start.append(M["start"][k0])
    o, h, l, c, start = map(np.array, (o, h, l, c, start))
    n = len(c)
    candles(ax, o, h, l, c, 4.5)
    lo, hi = l.min(), h.max()
    ax.set_ylim(lo - 0.10 * (hi - lo), hi + 0.20 * (hi - lo))
    ax.set_xlim(-1, n + 9)
    date_ticks(ax, start)
    holes(ax, start)
    ax.axvline(n - 1, color=ORANGE, lw=10, alpha=0.35, zorder=1)
    ax.annotate("入った日", (n - 1, h[-1]), xytext=(n + 4.5, hi + 0.11 * (hi - lo)), fontsize=17, ha="center", va="center",
                weight="bold", bbox=dict(fc="white", ec=ORANGE, lw=2, pad=3), zorder=8,
                arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2))
    # one comment, only when all three hold (mirror for buys): the lowest daily low of the picture is 15+ days old,
    # the price is above the close 20 days before, and it is 3+ average daily ranges above that low
    y = -s                                   # +1: daily going up against a sell
    ext = l if y > 0 else h
    ie = int(np.argmin(y * ext))
    rng = float(np.mean(h - l))
    turned = (n - 1 - ie >= 15) and y * (c[-1] - c[-21]) > 0 and y * (c[-1] - ext[ie]) >= 3 * rng
    if turned:
        word = "日足はもう上がり始めている" if y > 0 else "日足はもう下がり始めている"
        ax.text(0.015, 0.965, word, transform=ax.transAxes, fontsize=21, weight="bold", color=RED, va="top",
                bbox=dict(fc="white", ec=RED, lw=2, pad=4), zorder=9)
    return turned


def card(Wf, t, v, x, num, kind, path):
    X = Wf.X; s = v["s"]; M = X.D.B["M15"]; u = x["u"]; up = s > 0
    p = X.places(v, x); i = X.minute(p["sig"]); px = X.SIDE[s]["fill"][i]
    hard, z, a = p["hard"]["P2"], p["z"], p["a"]
    ex, k, how = X.walk(s, i, hard, X.N, z)
    pips = (ex - px) / PIP - K.v2.EXTRA
    assert abs(pips - t.pips) < 0.01 and abs(s * px - t.fill) < 0.002 and abs(s * hard - t.stop) < 0.002, (t.time, pips, t.pips)
    ia = p["ia"]
    iz = ia + int(np.argmax(X.SIDE[s]["M15"]["h"][ia:u+1]))
    e = int(np.searchsorted(M["start"], X.D.t[k], side="right")) - 1
    first = max(0, ia - 8)
    last = min(e + max(3, (e - first) // 40), len(M["c"]) - 1)
    o, h, l, c = (M[q][first:last+1] for q in "ohlc")
    start = M["start"][first:last+1]
    n = len(c)
    A, Z, E, S = s * a, s * z, s * px, s * hard
    half = Z - 0.5 * (Z - A)

    fig = plt.figure(figsize=(W, H), dpi=DPI)
    jst = pd.Timestamp(t.time) + JST
    act = "買い" if up else "売り"
    yen = int(round(t.pips)) * 100
    money = f"{'＋' if t.pips > 0 else '−'}{abs(t.pips):.0f} pips　＝　{'＋' if t.pips > 0 else '−'}{abs(yen):,}円"
    col = GREEN if t.pips > 0 else RED
    fig.text(0.035, 0.975, f"{kind}{num}番　{act}", fontsize=34, weight="bold", va="center")
    fig.text(0.035, 0.946, f"ドル円　{jst.year}年{jst.month}月{jst.day}日 {jst:%H:%M}（日本時間）", fontsize=21, va="center")
    fig.text(0.035, 0.915, money, fontsize=32, weight="bold", color=col, va="center")
    fig.text(0.965, 0.915, "（1万通貨）", fontsize=18, va="center", ha="right")

    fig.text(0.035, 0.884, "① 日足（前の約4か月）", fontsize=20, weight="bold", va="center")
    ax1 = fig.add_axes([0.035, 0.655, 0.93, 0.212])
    turned = daily(ax1, Wf.B[True]["D"], M, s, u)

    fig.text(0.035, 0.615, "② 15分足（波の始まりから、終わりまで）", fontsize=20, weight="bold", va="center")
    ax = fig.add_axes([0.035, 0.145, 0.93, 0.453])
    candles(ax, o, h, l, c, max(0.8, min(5.0, 420 / n)))
    date_ticks(ax, start)
    holes(ax, start, 0.22)
    goal = "前の高値" if up else "前の安値"
    items = [(Z, f"利確＝{goal}", GREEN, "-", 2.5),
             (half, "半分", ORANGE, "-", 2),
             (E, "入る値段", "black", (0, (5, 2)), 2),
             (A, "波の始まり", BLUE, "-", 2),
             (S, "損切り", RED, (0, (5, 2)), 2.5)]
    ys = [q[0] for q in items] + [s * ex]
    lo, hi = min(l.min(), *ys), max(h.max(), *ys)
    pad = 0.07 * (hi - lo)
    ax.set_ylim(lo - pad, hi + pad)
    R = n * 1.42
    ax.set_xlim(-1, R)
    gap = (hi - lo + 2 * pad) * 0.34 / (0.453 * H)
    lab = spread([q[0] for q in items], gap)
    for (val, text, colr, ls, lw), y in zip(items, lab):
        ax.plot([-1, n], [val, val], color=colr, ls=ls, lw=lw, zorder=4)
        ax.plot([n, n * 1.06], [val, y], color=colr, lw=1, zorder=4)
        ax.text(n * 1.07, y, text, color=colr, fontsize=20, va="center", ha="left", zorder=6)
    box = dict(fc="white", ec="none", alpha=0.85, pad=1)
    for xi, val, text, above in ((ia - first, A, "始まり", not up), (iz - first, Z, goal, up)):
        ax.plot([xi], [val], "o", color=BLUE, ms=11, zorder=7)
        ax.annotate(text, (xi, val), xytext=(0, 9 if above else -9), textcoords="offset points",
                    ha="center" if xi > n * 0.07 else "left", va="bottom" if above else "top", fontsize=17, color=BLUE,
                    bbox=box, zorder=8)
    xe = u - first
    ax.axvline(xe, color="black", lw=1, alpha=0.4, zorder=1)
    ax.plot([xe], [E], "o", color="black", ms=12, zorder=9)
    # "入る" goes on the side of the entry away from the stop, shifted left
    ax.annotate("入る", (xe, E), xytext=(-70 if xe > n * 0.25 else 70, 62 if up else -62), textcoords="offset points", fontsize=22, weight="bold",
                ha="center", va="center", zorder=10, bbox=dict(fc="white", ec="black", pad=4),
                arrowprops=dict(arrowstyle="-|>", color="black", lw=2.5))
    ax.plot([e - first], [s * ex], "*", color=col, ms=28, mec="black", zorder=11)
    word = {"stop": "損切りで終わり", "target": "利確で終わり", "end": "期間の終わりで終了"}[how]
    fig.text(0.5, 0.090, f"{word}　{'＋' if t.pips > 0 else '−'}{abs(t.pips):.0f} pips", fontsize=34, weight="bold",
             ha="center", color=col)
    mins = (X.D.t[k] - X.D.t[i]) / np.timedelta64(1, "m")
    dur = f"{mins:.0f}分" if mins < 60 else f"約{mins/60:.0f}時間" if mins < 48 * 60 else f"約{mins/1440:.0f}日（休みの日も含む）"
    over = (px - ex) / PIP - (px - hard) / PIP if how == "stop" else 0
    note = f"★＝終わった所　／　終わるまで {dur}"
    fig.text(0.5, 0.060, note, fontsize=18, ha="center")
    big = np.timedelta64(5, "D")
    after = np.diff(M["start"][u:e+1]) > big
    wave = np.diff(M["start"][ia:u+1]) > big
    warn = None
    if after.any():
        warn = "途中のデータが約3か月ない。欠けた後の最初の値段で終わった扱い"
    elif wave.any():
        warn = "この波は、データが約3か月欠けた所をまたいでいる"
    elif over > 5:
        warn = f"値段が飛んで、損切りの線より {over:.0f} pips 悪い所で終わった"
    if warn:
        fig.text(0.5, 0.032, warn, fontsize=18, ha="center", color=RED)
    fig.text(0.5, 0.009, FOOT, fontsize=14, ha="center", color="#555555")
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    print(kind, num, jst, act, t.htf, "pips", t.pips, how, "start %.3f end %.3f half %.3f entry %.3f stop %.3f exit %.3f"
          % (A, Z, half, E, S, s * ex), "over %.0f" % over, "daily-comment", turned, "n15", n)


def sheet(paths, out):
    ims = [Image.open(p).convert("RGB") for p in paths]
    w, h = ims[0].size
    g = 30
    can = Image.new("RGB", (3 * w + 2 * g, 2 * h + g), "#bbbbbb")
    for i, im in enumerate(ims):
        can.paste(im, ((i % 3) * (w + g), (i // 3) * (h + g)))
    can.quantize(64, dither=Image.Dither.NONE).save(out, optimize=True)
    print(out, can.size, out.stat().st_size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T = pd.read_csv(RP / "confirm_2025/tables/trades_A_X2.csv", parse_dates=["time"])
    loss = T[T.pips <= 0].sort_values("pips", kind="stable")
    win = T[T.pips > 0].sort_values("pips", ascending=False, kind="stable")
    assert len(loss) == 39 and len(win) == 21
    Wf = K.v2.World()
    E = Wf.entries(K.v2.V2)
    by = {(r.s, r.u): (r.vis, r.bar) for r in E.itertuples()}
    with tempfile.TemporaryDirectory() as tmp:
        for kind, rows, names in (("負け", loss.head(12), ("losses_01-06", "losses_07-12")), ("勝ち", win.head(6), ("wins_01-06",))):
            paths = []
            for num, t in enumerate(rows.itertuples(), 1):
                v, x = by[t.s, t.u]
                assert v["htf"] == t.htf
                paths.append(Path(tmp) / f"{num:02d}_{len(paths)}_{kind}.png")
                card(Wf, t, v, x, num, kind, paths[-1])
            for m, name in enumerate(names):
                sheet(paths[6*m:6*m+6], OUT / f"{name}.png")


if __name__ == "__main__":
    main()
