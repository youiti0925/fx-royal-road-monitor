"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 26 回の絵:入る分の 1 分前までの 5 分足 12 時間分と 1 分足 120 本。損切り・利確の線と入る値段。日付と回の番号は描かない。
  python -B r26_pics.py 開始 終了"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import draw as D                                                             # noqa: E402
import r21_follow_daily as r21                                              # noqa: E402
import r26_micro as micro                                                    # noqa: E402
from signals import JST, PIP, np                                             # noqa: E402

plt, Image = D.plt, D.Image
OUT = r21.DOCS / "r26"


def panel(ax, f, q, sg, title, step):
    n = len(f)
    xs = np.arange(n)
    D.candles(ax, xs, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    lo, hi = min(f.bl.min(), q.entry, q.s4), max(f.bh.max(), q.entry, q.s4)
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.18)
    stop = sg * (q.entry - q.s4) / PIP
    gain = sg * (q.target_b - q.entry) / PIP
    for val, color, style, text in ((q.entry, "black", "-", "entry"), (q.s4, "#d00000", "--", f"stop {stop:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.4, zorder=4)
        ax.text(n * 1.01, val, text, color=color, fontsize=11, va="bottom", zorder=7)
    text = f"target {gain:.0f} p"
    if lo <= q.target_b <= hi:
        ax.axhline(q.target_b, color="#0077aa", ls=":", lw=1.8, zorder=4)
        ax.text(n * 1.01, q.target_b, text, color="#0077aa", fontsize=11, va="bottom", zorder=7)
    else:
        tip, tail = (.97, .80) if sg > 0 else (.03, .20)
        ax.annotate("", xy=(.95, tip), xytext=(.95, tail), xycoords="axes fraction",
                    arrowprops=dict(arrowstyle="->", color="#0077aa", lw=2.5))
        used = [(v - lo) / (hi - lo) for v in (q.entry, q.s4)]           # 値段の線の名前と重ねない
        at_y = next(y for y in (tail, tail - .09, tail + .09) if all(abs(y - u) >= .06 for u in used))
        ax.text(.94, at_y, text, transform=ax.transAxes, color="#0077aa", fontsize=11, ha="right", va="center")
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [f"{f.index[i] + JST:%H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def draw(lo_, hi_):
    OUT.mkdir(parents=True, exist_ok=True)
    m1, e = micro.load()
    for q in e.iloc[lo_:hi_].itertuples():
        sg = 1 if q.side == "buy" else -1
        assert r21.picture_gate.check(sg, q.entry, q.s4, q.target_b)[0], q.micro   # 損切りの 2 倍に足りない回は無いはず
        b = m1.iloc[:m1.index.searchsorted(q.t)]                             # 入る分より前だけ
        b = b[b.index >= q.t - micro.pd.Timedelta(days=5)]
        five = micro.bars(b, 5)
        five["mid"] = five.bc.rolling(21).mean()
        five = five.iloc[-144:]
        one = b.iloc[-120:]
        assert one.index[-1] < q.t and five.index[-1] < q.t
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .975, f"{q.micro}  {q.side.upper()}", fontsize=15, va="center")
        top = fig.add_axes([.06, .54, .92, .38])
        low = fig.add_axes([.06, .05, .92, .42])
        panel(top, five, q, sg, "5-min Bid, last 12 hours   pink = 21-bar mid   (times JST)", 12)
        top.plot(np.arange(len(five)), five["mid"].values, color=D.PINK, lw=1.6, zorder=2)
        panel(low, one, q, sg, "1-min Bid, last 120 bars (ends the minute before entry)", 10)
        path = OUT / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    got = list(OUT.glob("M*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    draw(*map(int, sys.argv[1:]))
