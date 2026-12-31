"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 30 回:戻りを指値で待つ形(k=0.5)の絵 24 枚。290 回を合図の時刻順に並べて 12 回ごと(結果では選ばない)。
上は 60 分足、下は 5 分足(Bid)。合図の値段、指値(limit)、損切り(s4、指値から)、利確(target_b)、入った所、出た所。
  python -B r30_pics.py"""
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

plt, Image, np, pd = D.plt, D.Image, F.np, F.pd
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r30"
H, JST = pd.Timedelta(hours=1), D.JST


def bars(f, minutes):
    return f.resample(f"{minutes}min").agg(dict(bo="first", bh="max", bl="min", bc="last")).dropna()


def panel(ax, f, q, minutes, title, mid):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    if mid:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    levels = [q.signal_price, q.limit_price, q.stop, q.target]
    lo, hi = min([f.bl.min()] + levels), max([f.bh.max()] + levels)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.14)
    for val, color, style, text in ((q.signal_price, "#888888", "-", "signal"), (q.limit_price, "black", "-", "limit"),
                                    (q.stop, "#d00000", "--", f"stop {q.stop_pips:.0f} p"),
                                    (q.target, "#0a8a2a", "--", f"target {q.target_pips:.0f} p")):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=4)
        ax.text(n * 1.01, val, text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    end = f.index[-1] + pd.Timedelta(minutes=minutes)

    def mark(t, price, **kw):
        if f.index[0] <= t < end:
            ax.plot(xpos(f, minutes, t), price, ls="none", zorder=8, **kw)

    mark(pd.Timestamp(q.signal_utc), q.signal_price, marker="^", color="#888888", ms=12)
    if q.status == "filled":
        mark(pd.Timestamp(q.fill_utc), q.limit_price, marker="^", color="black", ms=11)
        mark(pd.Timestamp(q.out_utc), float(q.out_price), marker="x", color="black", ms=13, mew=3)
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
    t = pd.read_csv(F.TABLES / "r30_fills.csv", comment="#")
    t = t[t.k == .5].assign(s=lambda z: pd.to_datetime(z.signal_utc)).sort_values(["s", "row"]).reset_index(drop=True)
    assert len(t) == 290
    p = t.iloc[::len(t) // 24].head(24)
    index = []
    for n, q in enumerate(p.itertuples(), 1):
        name, sg = f"F{n:02d}", 1 if q.side == "buy" else -1
        filled = q.status == "filled"
        hz = pd.Timestamp(q.out_utc) + 24 * H if filled else q.s + 72 * H
        cut = lambda f, a, z: f[(f.index >= a) & (f.index < z)]
        fig = plt.figure(figsize=(14, 10), dpi=100)
        fig.text(.05, .98, f"{name}  {q.side.upper()}  signal {q.s + JST:%Y-%m-%d %H:%M} JST  {q.status}"
                           + (f"  out: {q.out_reason}" if filled else ""), fontsize=15, va="center")
        ok = picture_gate.check(sg, q.limit_price, q.stop, q.target)[0]
        fig.text(.95, .98, picture_gate.headline(sg, q.limit_price, q.stop, q.target), fontsize=11, ha="right",
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .40]) for y in (.53, .05)]
        panel(axes[0], cut(hours, q.s - 72 * H, hz), q, 60, "60-min Bid   pink = 20-bar mid   (times JST)", True)
        panel(axes[1], bars(cut(m1, q.s - 6 * H, q.s + 30 * H), 5), q, 5, "5-min Bid", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        index.append(dict(picture=name, row=q.row))
        print(name, q.row, q.side, q.status, q.out_reason if filled else "", q.limit_price,
              q.fill_utc if filled else "", q.out_utc if filled else "", q.out_price if filled else "")
    pd.DataFrame(index).to_csv(F.TABLES / "r30_pics.csv", index=False)
    got = list(OUT.glob("F*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
