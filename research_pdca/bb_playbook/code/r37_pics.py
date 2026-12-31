"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 37 回:遅れて入った後に何が起きたかの絵(負けの見直し用)。r37_rows.csv の行だけ(r35_late.csv の損切り A)。
上 60 分足、下 5 分足(Bid)。損切りの回を先に、次に他。合計・勝率は計算しない。
  python -B r37_pics.py"""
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
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r37"
H, MIN = pd.Timedelta(hours=1), pd.Timedelta(minutes=1)


def panel(ax, f, q, minutes, title, bands):
    n = len(f)
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
    levels = [q.signal_price, q.late_price, q.stop_A, q.target]
    lows, highs = [f.bl.min()] + levels, [f.bh.max()] + levels
    if bands:
        for c in ("u2", "l2"):
            ax.plot(i, f[c].values, color="#999999", lw=.8, zorder=2)
        lows.append(f["l2"].min())
        highs.append(f["u2"].max())
    lo, hi = np.nanmin(lows), np.nanmax(highs)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.34)
    sg = 1 if q.side == "buy" else -1
    # 線の名前は右の余白に。近い線は縦にずらす
    items = [(q.signal_price, "#888888", "-", 1.3, "signal"), (q.late_price, "black", "-", 1.3, "late entry"),
             (q.stop_A, "#d00000", "--", 1.4, f"stop {q.stop_pips_A:.0f} p"),
             (q.target, "#0a8a2a", "--", 1.4, f"target {sg * (q.target - q.late_price) * 100:.0f} p")]
    gap, y = (hi - lo + 2 * pad) * .065, None
    for val, color, style, width, text in sorted(items):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=4)
        y = val if y is None else max(val, y + gap)
        ax.annotate(text, xy=(n * 1.01, val), xytext=(n * 1.07, y), color=color, fontsize=10, va="center", zorder=7,
                    arrowprops=dict(arrowstyle="-", color=color, lw=.6), bbox=dict(fc="white", ec="none", pad=1))
    end = f.index[-1] + minutes * MIN
    for t, text in ((q.t, "signal"), (q.late, "late entry")):
        if f.index[0] <= t < end:
            ax.axvline(xpos(f, minutes, t), color="#666666", ls=":", lw=1.2)
    if q.out < end:
        x = xpos(f, minutes, q.out)
        ax.plot([x], [q.out_price_A], marker="X", ms=13, color="#6a00a8", mec="white", ls="none", zorder=8)
        ax.annotate(f"exit {q.out_reason_A} {q.out_price_A:.3f}\n{q.out:%m-%d %H:%M} UTC", xy=(x, q.out_price_A),
                    xytext=(0, 24 if q.out_price_A >= q.late_price else -34), textcoords="offset points",
                    ha="center", fontsize=10, color="#6a00a8", zorder=9,
                    bbox=dict(fc="white", ec="#6a00a8", pad=2, alpha=.85))
    else:
        ax.text(.5, .98, f"exit is after this chart ({(q.out - q.late) / H:.0f} h after late entry)",
                transform=ax.transAxes, ha="center", va="top", fontsize=10, color="#6a00a8")
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{(f.index[t] - q.t) / H:+.1f}h" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.set_index("DateTime")
    want = pd.read_csv(F.TABLES / "r37_rows.csv", comment="#")
    t = pd.read_csv(F.TABLES / "r35_late.csv", comment="#")
    p = want[["row", "N"]].merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert (p.N == 2).all() and (p.alive == 1).all() and (p.valid_A == 1).all()
    p = p.assign(t=pd.to_datetime(p.signal_utc), late=pd.to_datetime(p.late_utc), out=pd.to_datetime(p.out_utc_A),
                 won=p.out_reason_A != "stop").sort_values(["won", "late", "row"]).reset_index(drop=True)
    bid = m1.rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[["bo", "bh", "bl", "bc"]]
    hours = bars(bid, 60)
    roll = hours.bc.rolling(20)
    hours["mid"], sd = roll.mean(), roll.std(ddof=0)
    hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
    fives = bars(bid, 5)
    fives["mid"] = fives.bc.rolling(20).mean()
    table = []
    for n, q in enumerate(p.itertuples(), 1):
        name, sg = f"M{n:02d}", 1 if q.side == "buy" else -1
        pips = sg * (q.out_price_A - q.late_price) * 100 - .5
        # 入ってから出るまで。出た分の足は、その足の中の順番が分からないので出た値段だけ使う(life_end は足全体)
        hi_c, lo_c = ("BidHigh", "BidLow") if sg > 0 else ("AskHigh", "AskLow")
        s = m1[(m1.index >= q.late) & (m1.index <= q.out)]
        if q.out_reason_A != "life_end":
            s = s.iloc[:-1]
        best = s[hi_c if sg > 0 else lo_c]
        worst = s[lo_c if sg > 0 else hi_c]
        best = pd.concat([best, pd.Series([q.out_price_A], index=[q.out])])
        worst = pd.concat([worst, pd.Series([q.out_price_A], index=[q.out])])
        fav, adv = sg * (best - q.late_price) * 100, sg * (worst - q.late_price) * 100
        mfe, mae = fav.max() / q.stop_pips_A, adv.min() / q.stop_pips_A
        table.append(dict(name=name, row=q.row, N=q.N, side=q.side, result=q.out_reason_A,
                          result_pips=round(pips, 2), hours_to_exit=round((q.out - q.late) / H, 2),
                          mfe_after_R=round(mfe, 3), mae_after_R=round(mae, 3),
                          minutes_to_mfe_after=int((fav.idxmax() - q.late) / MIN)))

        fig = plt.figure(figsize=(14, 11), dpi=100)
        fig.text(.05, .982, f"{name}  {q.side.upper()}   result: {q.out_reason_A} {pips:+.1f} p   stop {q.stop_pips_A:.1f} p   "
                            f"best {mfe:+.1f}R after entry", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
        fig.text(.95, .957, picture_gate.headline(sg, q.late_price, q.stop_A, q.target), fontsize=11,
                 ha="right", va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .41]) for y in (.515, .04)]
        a = q.t - 72 * H
        z = min(q.out + 12 * H, a + 14 * pd.Timedelta(days=1))
        panel(axes[0], hours[(hours.index >= a.floor("h")) & (hours.index <= z)], q, 60,
              "60-min Bid   pink = 20-bar mid, grey = ±2σ   (hours from signal)", True)
        z5 = min(q.out + 3 * H, q.late + 36 * H)
        panel(axes[1], fives[(fives.index >= (q.t - 6 * H).floor("5min")) & (fives.index <= z5)], q, 5,
              "5-min Bid   pink = 20-bar mid", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(F.TABLES / "r37_pics.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. result_pips includes -0.5 cost. mfe/mae_after_R: late "
                 "entry to exit on Bid (SELL Ask), in stop_pips_A; exit bar counts only the exit price unless life_end\n")
        pd.DataFrame(table).to_csv(fh, index=False)
    got = list(OUT.glob("M*.png"))
    print("pictures", len(got), "rows", len(table), "max bytes", max(f.stat().st_size for f in got))
    # 絵を選んで開くための一覧(合計はしない)
    print(pd.DataFrame(table)[["name", "result", "hours_to_exit", "mfe_after_R", "mae_after_R"]].to_string(index=False))


if __name__ == "__main__":
    main()
