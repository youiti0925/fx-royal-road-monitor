"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
2 時間後に入る形(損切り B)の絵 24 枚:pos_120_R >= 0.5 かつ valid_B = 1 の回を時間順に同じ間隔で取る。
  python -B dride9_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

import dride9_late as L  # noqa: E402  (ma_ride が scripts/ を sys.path に入れる)
import picture_gate  # noqa: E402
from dride9_late import R, np, pd  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = R.ROOT / "docs/research/v9_maride/dride9"
H = pd.Timedelta("1h")


def candles(ax, f):
    x = np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(x, l, h, colors=col, lw=1, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .0015), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)


def panel(ax, f, q, sg, title, step, fmt):
    candles(ax, f)
    n = len(f)
    pos = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    levels = [(q.entry, "grey", "-", "元の入り(入らない)"), (q.late_price, "black", "-",
              picture_gate.entry_label(sg, q.late_price, q.stop_B, q.g1)),
              (q.stop_B, "#d00000", "--", f"stop {q.stop_pips_B:.0f} p"),
              (q.g1, "#0077aa", "--", f"target {q.target_pips_B:.0f} p")]
    lo = min([f.BidLow.min()] + [v for v, *_ in levels])
    hi = max([f.BidHigh.max()] + [v for v, *_ in levels])
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.22)
    used = []
    for val, color, style, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .055 for u in used):  # 名前を重ねない
            y += .01
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axvline(pos(q.time_utc), color="grey", ls=":", lw=1.3, zorder=2)
    ax.plot(pos(q.late_utc), q.late_price, "^" if sg > 0 else "v", ms=13, color="black", mfc="yellow", zorder=6)
    if q.out_utc_B <= f.index[-1] + H:
        ax.plot(pos(q.out_utc_B), q.out_price_B, "X", ms=13, color="purple", zorder=6)
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [f"{f.index[i] + pd.Timedelta('9h'):{fmt}}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    hour = R.bars(m1, "60min")
    hour["s20"], hour["s75"] = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
    t = pd.read_csv(R.OUT / "dride9_late.csv", comment="#", parse_dates=["time_utc", "late_utc", "out_utc_B"])
    z = t[(t.pos_120_R >= .5) & (t.valid_B == 1)].sort_values(["time_utc", "row"])
    p = z.iloc[[int((i + .5) * len(z) / 24) for i in range(24)]].copy()
    assert p.row.is_unique
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "picture", [f"N{i + 1:02d}" for i in range(24)])
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        end = min(q.out_utc_B + 12 * H, q.time_utc + pd.Timedelta("10D"))
        h = hour[(hour.index >= q.time_utc - pd.Timedelta("3D")) & (hour.index <= end)]
        if len(h) < 48:  # 週末をまたぐ時は足 48 本まで前を足す
            k = hour.index.searchsorted(end, side="right")
            h = hour.iloc[max(k - 48, 0):k]
        one = m1[(m1.index >= q.time_utc - H) & (m1.index <= q.late_utc + 6 * H)]
        fig = plt.figure(figsize=(14, 11), dpi=100)
        fig.text(.05, .978, f"{q.picture}  {q.side}  B の降り方: {q.out_reason_B}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_B, q.g1)[0]
        fig.text(.05, .948, picture_gate.headline(sg, q.late_price, q.stop_B, q.g1), fontsize=14, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .39]) for y in (.515, .05)]
        panel(axes[0], h, q, sg, "60分足 Bid(橙 = SMA20、青 = SMA75、時刻は JST)", max(len(h) // 10, 1), "%m/%d %H時")
        for k, color in (("s20", "orange"), ("s75", "blue")):
            axes[0].plot(np.arange(len(h)), h[k].to_numpy(), color=color, lw=1.4, zorder=2, scaley=False)
        panel(axes[1], one, q, sg, "1分足 Bid(元の入りの60分前 〜 2時間後の入りの6時間後)", max(len(one) // 10, 1), "%H:%M")
        path = DOC / f"{q.picture}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.picture, path.stat().st_size)
    with open(R.OUT / "dride9_pics.csv", "w") as f:
        f.write("# picture -> row (0-based data row of dride2_entries.csv). 入る = 2 時間後、損切り B、利確 g1\n")
        p[["picture", "row"]].to_csv(f, index=False)
    got = list(DOC.glob("N*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
