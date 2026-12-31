"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
目隠しの絵 24 枚(2 組目):ok2x_p4_g1 = 1 の全部の回のうち dride6 で使っていない回を、時間順に同じ間隔で取る。
描き方は dride6_pics.py と同じ(入る分の 1 分前まで)。日付と回の番号は描かない。対応は tables/dride7_key.csv。
  python -B dride7_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

import dride6_pre as pre  # noqa: E402  (ma_ride が scripts/ を sys.path に入れる)
import picture_gate  # noqa: E402
from dride6_pre import R, np, pd  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride7"


def choose(e, n=24):
    used = pd.read_csv(R.OUT / "dride6_key.csv", comment="#", usecols=["row"]).row
    z = e[~e.row.isin(used)].sort_values(["time_utc", "row"])
    p = z.iloc[[int((i + .5) * len(z) / n) for i in range(n)]]
    assert p.row.is_unique and not p.row.isin(used).any()
    p = p.iloc[np.random.RandomState(7).permutation(n)].reset_index(drop=True)
    p.insert(0, "micro", [f"C{i + 1:02d}" for i in range(n)])
    return p


def panel(ax, f, q, sg, title, step):
    n = len(f)
    x = np.arange(n)
    o, h, l, c = (f[k].to_numpy() for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(x, l, h, colors=col, lw=1, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .0015), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)
    lo, hi = min(l.min(), q.entry, q.p4), max(h.max(), q.entry, q.p4)
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.2)
    _, risk, gain, _ = picture_gate.check(sg, q.entry, q.p4, q.g1)
    used = []
    for val, color, style, text in ((q.entry, "black", "-", "entry"), (q.p4, "#d00000", "--", f"stop {risk:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.5, zorder=4)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .06 for u in used):  # 名前を重ねない
            y -= sg * .02
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    tip, tail = (.97, .80) if sg > 0 else (.03, .20)
    ax.annotate("", xy=(.97, tip), xytext=(.97, tail), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="->", color="#0077aa", lw=2.5))
    ay = next(y for y in (tail - sg * .03 * i for i in range(-4, 24)) if 0 < y < 1 and all(abs(y - u) >= .07 for u in used))
    ax.text(.96, ay, f"target {gain:.0f} p", transform=ax.transAxes, color="#0077aa", fontsize=11, ha="right", va="center")
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [f"{f.index[i] + pd.Timedelta('9h'):%H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    p = choose(pre.entries())
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        b = pre.before(m1, q.time_utc, 21)  # 入る分より前だけ
        hour, five = R.bars(b, "60min"), R.bars(b, "5min")
        hour["s20"], hour["s75"] = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        hour, five, one = hour.iloc[-120:], five.iloc[-144:], b.iloc[-120:]
        assert max(hour.index[-1], five.index[-1], one.index[-1]) < q.time_utc
        fig = plt.figure(figsize=(14, 14), dpi=100)
        fig.text(.05, .982, f"{q.micro}  {q.side}", fontsize=15, va="center")
        axes = [fig.add_axes([.06, y, .92, .27]) for y in (.69, .36, .03)]
        titles = ("60-min Bid, last 5 days (120 bars)   orange = SMA20, blue = SMA75   (times JST)",
                  "5-min Bid, last 12 hours", "1-min Bid, last 120 bars (ends the minute before entry)")
        for ax, f, title, step in zip(axes, (hour, five, one), titles, (12, 12, 10)):
            panel(ax, f, q, sg, title, step)
        for k, color in (("s20", "orange"), ("s75", "blue")):
            axes[0].plot(np.arange(len(hour)), hour[k].to_numpy(), color=color, lw=1.5, zorder=2, scaley=False)
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride7_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv). 損切り p4, 利確 g1\n")
        p[["micro", "row"]].to_csv(f, index=False)
    got = list(DOC.glob("C*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
