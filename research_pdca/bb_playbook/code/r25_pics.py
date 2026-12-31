"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない。
第 25 回の絵(12 回、決まり A だけ)。入る所・損切り・利確・区間を描く。
  python -B r25_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import r25_legs as L                                                         # noqa: E402
import draw as D                                                             # noqa: E402
import r17_follow as r17                                                     # noqa: E402
from signals import TABLES, JST, np, pd                                      # noqa: E402

PICS = "F01 F04 F07 F10 F13 F16 F19 F22 F25 F28 F31 F34".split()


def main():
    plt, Image = D.plt, D.Image
    out = r17.DOCS / "r25"
    out.mkdir(parents=True, exist_ok=True)
    m1, b = L.data()
    legs = pd.read_csv(TABLES / "r25_legs.csv", comment="#", parse_dates=["in_utc", "out_utc", "life_end_utc"])
    T = b.t.values
    for q in L.trades().itertuples():
        if q.picture not in PICS:
            continue
        sg = 1 if q.side == "buy" else -1
        ok = r17.picture_gate.check(sg, q.entry, q.s4, q.target_b)[0]     # 利確が損切りの 2 倍に足りなければ赤で見送り
        g = legs[(legs.picture == q.picture) & (legs.rule == "A")]
        end = g.life_end_utc.iat[0]
        first = q.t - pd.Timedelta(days=2)
        last = min(end + pd.Timedelta(days=1), first + pd.Timedelta(days=12))
        s, z = np.searchsorted(T, np.datetime64(first)), np.searchsorted(T, np.datetime64(last))
        w = b.iloc[s:z]
        xs = np.arange(len(w))
        at = lambda t: np.searchsorted(T, np.datetime64(t)) - s - .5            # t = 足の境目
        fig, ax = plt.subplots(figsize=(16, 8), dpi=100)
        ax.plot(xs, w["mid"].values, color=D.PINK, lw=1.6, zorder=2)
        D.candles(ax, xs, w.o.values, w.h.values, w.l.values, w.c.values, "#1a9850", "#d73027")
        for val, color, name in ((q.entry, "black", "entry"), (q.s4, "#d00000", "stop s4 (損切り)"), (q.target_b, "#1a7f37", "target b (利確)")):
            ax.axhline(val, color=color, lw=1.4, zorder=4, label=f"{name} {val:.3f}")
        for r in g.itertuples():
            xi = at(r.in_utc)
            xo = at(r.out_utc) if r.out_reason in ("rule", "time") else at(r.out_utc.floor("60min")) + .5
            ax.axvspan(xi, xo, color="#ffd54f", alpha=.22, lw=0, zorder=0)
            if xi < len(w):
                ax.plot(xi, r.in_price, "^" if sg > 0 else "v", ms=12, color="gold", mec="black", zorder=8)
                ax.annotate(str(r.leg_no), (xi, r.in_price), xytext=(0, -18 if sg > 0 else 12), textcoords="offset points",
                            ha="center", fontsize=11, zorder=9)
            if xo < len(w):
                ax.plot(xo, r.out_price, "X", ms=11, color="#3949ab", mec="white", zorder=8)
                ax.annotate(str(r.leg_no), (xo, r.out_price), xytext=(0, 10 if sg > 0 else -18), textcoords="offset points",
                            ha="center", fontsize=11, color="#3949ab", zorder=9)
        ticks = list(range(0, len(w), max(1, len(w) // 10)))
        ax.set_xticks(ticks, [f"{w.t.iat[n] + JST:%m/%d %H:%M}" for n in ticks], fontsize=9)
        ax.set_xlim(-1, len(w))
        ax.legend(loc="best", fontsize=9)
        ax.set_title(f"{q.picture}  {q.side.upper()}  entry {q.t + JST:%Y/%m/%d %H:%M} JST  legs {len(g)} (rule A)\n"
                     "experiment only / no trading.  H1 Bid candles, pink = mid(21), triangle = in, X = out, shaded = holding", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, .96))
        if not ok:
            fig.text(.5, .98, "見送り", color="red", fontsize=18, ha="center", va="center")
        path = out / f"{q.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.picture, path.stat().st_size)
        print(q.picture, q.side, len(g), path.stat().st_size, "cut" if end + pd.Timedelta(days=1) > last else "")


if __name__ == "__main__":
    main()
