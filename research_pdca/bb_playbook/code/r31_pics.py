"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 31 回の絵 24 枚。入り直し(leg 2)がある回を合図の時刻順に並べ、同じ間隔で取る(結果では選ばない)。
上は 60 分足、下は 5 分足(Bid)。灰の三角=1 回目、赤い x=1 回目の損切り、黒い三角=入り直し、黒い x=最後の出た所。
  python -B r31_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
import r30_fills as F                                                        # noqa: E402
from r29_pics import xpos                                                    # noqa: E402
from r30_pics import bars                                                    # noqa: E402

plt, Image, np, pd = D.plt, D.Image, F.np, F.pd
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r31"
H, JST = pd.Timedelta(hours=1), D.JST


def panel(ax, f, a, b, minutes, title, mid):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    if mid:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    levels = [b.entry_price, a.stop, b.stop, b.target]
    lo, hi = min([f.bl.min()] + levels), max([f.bh.max()] + levels)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.14)
    for val, color, style, text in ((b.entry_price, "#888888", "-", "entry"),
                                    (a.stop, "#e08080", ":", f"stop1 {a.stop_pips:.0f} p"),
                                    (b.stop, "#d00000", "--", f"stop {b.stop_pips:.0f} p"),
                                    (b.target, "#0a8a2a", "--", f"target {b.target_pips:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=4)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    end = f.index[-1] + pd.Timedelta(minutes=minutes)

    def mark(t, price, **kw):
        t = pd.Timestamp(t)
        if f.index[0] <= t < end:
            ax.plot(xpos(f, minutes, t), price, ls="none", zorder=8, **kw)

    mark(a.entry_utc, a.entry_price, marker="^", color="#888888", ms=12)
    mark(a.out_utc, a.out_price, marker="x", color="#d00000", ms=12, mew=3)
    mark(b.entry_utc, b.entry_price, marker="^", color="black", ms=11)
    mark(b.out_utc, b.out_price, marker="x", color="black", ms=13, mew=3)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{f.index[t] + JST:%m/%d %H:%M}" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.rename(columns=dict(DateTime="t", BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc")).set_index("t")
    hours = bars(m1, 60)
    hours["mid"] = hours.bc.rolling(20).mean()
    t = pd.read_csv(F.TABLES / "r31_reentry.csv", comment="#")
    two = t[t.leg == 2].assign(s=lambda z: pd.to_datetime(z.signal_utc)).sort_values(["s", "row"])
    one = t[t.leg == 1].set_index("row")
    p = two.iloc[::len(two) // 24].head(24)
    index = []
    for n, b in enumerate(p.itertuples(), 1):
        name, sg, a = f"G{n:02d}", 1 if b.side == "buy" else -1, one.loc[b.row]
        cut = lambda f, x, z: f[(f.index >= x) & (f.index < z)]
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .98, f"{name}  {b.side.upper()}  signal {b.s + JST:%Y-%m-%d %H:%M} JST  leg2 out: {b.out_reason}",
                 fontsize=15, va="center")
        ok = picture_gate.check(sg, b.entry_price, b.stop, b.target)[0]
        fig.text(.95, .98, picture_gate.headline(sg, b.entry_price, b.stop, b.target), fontsize=11, ha="right",
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .40]) for y in (.53, .05)]
        panel(axes[0], cut(hours, b.s - 48 * H, min(pd.Timestamp(b.out_utc) + 24 * H, b.s + F.LIFE)), a, b, 60,
              "60-min Bid   pink = 20-bar mid   (times JST)", True)
        panel(axes[1], bars(cut(m1, pd.Timestamp(a.out_utc) - 3 * H, pd.Timestamp(b.entry_utc) + 6 * H), 5), a, b, 5,
              "5-min Bid", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        index.append(dict(picture=name, row=b.row))
        print(name, b.row, b.side, "1:", a.entry_utc, a.entry_price, a.stop, a.out_utc, "2:", b.entry_utc, b.stop,
              b.stop_pips, b.target, b.out_utc, b.out_price, b.out_reason)
    pd.DataFrame(index).to_csv(F.TABLES / "r31_pics.csv", index=False)
    got = list(OUT.glob("G*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
