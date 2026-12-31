"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
目隠しの絵 24 枚:120 分以内に損切りに触れていない回を時間順に同じ間隔で取る。60 分足(3 日前から)と 1 分足
(60 分前から)。どちらも入って 120 分後まで。日付と回の番号は描かない。対応は tables/dride8_key.csv。
損切りと利確の倍率は scripts/picture_gate.py で確かめる。
  python -B dride8_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

import dride8_early as early  # noqa: E402  (ma_ride が scripts/ を sys.path に入れる)
import picture_gate  # noqa: E402
from dride8_early import R, np, pd  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride8"
AFTER = pd.Timedelta("120min")


def choose(e, n=24):
    t = pd.read_csv(R.OUT / "dride8_early.csv", comment="#", usecols=["row", "stopped_by_120"])
    z = e[e.row.isin(t.row[t.stopped_by_120 == 0])].sort_values(["time_utc", "row"])
    p = z.iloc[[int((i + .5) * len(z) / n) for i in range(n)]]
    assert p.row.is_unique
    p = p.iloc[np.random.RandomState(8).permutation(n)].reset_index(drop=True)
    p.insert(0, "micro", [f"M{i + 1:02d}" for i in range(n)])
    return p


def panel(ax, f, q, t0, title, ticks):
    """f = 足(index = 開始時刻)。縦線は入る時刻を含む足の左端。"""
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
    ax.set_xlim(-1, n * 1.1)
    ax.axvline(f.index.searchsorted(t0) - .5, color="#555555", lw=1.2, ls=":", zorder=2)
    sg = 1 if q.side == "BUY" else -1
    risk = picture_gate.check(sg, q.entry, q.p4, q.g1)[1]
    used = []
    for val, color, style, text in ((q.entry, "black", "-", "entry"), (q.p4, "#d00000", "--", f"stop {risk:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.5, zorder=4)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .06 for u in used):  # 名前を重ねない
            y -= sg * .02
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = ticks(f)
    ax.set_xticks([i for i, _ in at], [s for _, s in at], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    p = choose(early.entries())
    for q in p.itertuples():
        t0 = q.time_utc
        end = t0 + AFTER
        b = m1.iloc[m1.index.searchsorted(t0 - pd.Timedelta("21D")):m1.index.searchsorted(end)]
        hour = R.bars(b, "60min")
        hour["s20"], hour["s75"] = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        hour = hour[hour.index >= t0 - pd.Timedelta("3D")]
        one = b[b.index >= t0 - pd.Timedelta("60min")]
        assert max(hour.index[-1], one.index[-1]) < end

        def hour_ticks(f, t0=t0):
            k = f.index.searchsorted(t0)
            return [(i, f"{i - k:+d}" if i != k else "0") for i in range(k % 6, len(f), 6)]

        def min_ticks(f, t0=t0):
            return [(f.index.searchsorted(t0 + pd.Timedelta(minutes=m)) - (m == 120), f"{m:+d}" if m else "0")
                    for m in range(-60, 121, 30) if f.index[0] <= t0 + pd.Timedelta(minutes=m)]

        fig = plt.figure(figsize=(14, 11), dpi=100)
        fig.text(.05, .975, f"{q.micro}  {q.side}", fontsize=15, va="center")
        axes = [fig.add_axes([.06, y, .92, .39]) for y in (.53, .06)]
        panel(axes[0], hour, q, t0, "60-min Bid, 3 days before entry to entry + 2 h   orange = SMA20, blue = SMA75"
              "   (x: bars from entry)", hour_ticks)
        for k, color in (("s20", "orange"), ("s75", "blue")):
            axes[0].plot(np.arange(len(hour)), hour[k].to_numpy(), color=color, lw=1.5, zorder=2, scaley=False)
        panel(axes[1], one, q, t0, "1-min Bid, 60 min before to 120 min after entry   (x: minutes from entry)",
              min_ticks)
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride8_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv). not stopped within 120 min\n")
        p[["micro", "row"]].to_csv(f, index=False)
    got = list(DOC.glob("M*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
