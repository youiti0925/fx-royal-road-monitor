"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 44 回:遅れて入った後に何が起きたかの絵(負けの見直し用)。r44_rows.csv の行だけ(r33_late / r35_late の損切り A)。
1 枚に 60 分足・5 分足・1 分足(Bid)。合計・勝率は計算しない。
  python -B r44_pics.py"""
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
OUT = CODE.parents[2] / "docs" / "research" / "bb_playbook" / "r44"
H, MIN = pd.Timedelta(hours=1), pd.Timedelta(minutes=1)


def panel(ax, f, q, minutes, title, bands):
    n, sg = len(f), 1 if q.side == "buy" else -1
    i = np.arange(n)
    D.candles(ax, i, f.bo.values, f.bh.values, f.bl.values, f.bc.values, "#1a9850", "#d73027")
    risk = q.stop_pips_A / 100
    half, one = q.late_price + sg * .5 * risk, q.late_price + sg * risk
    # (値段, 色, 線, 太さ, 名前)
    items = [(q.late_price, "black", "-", 1.3, picture_gate.entry_label(sg, q.late_price, q.stop_A, q.target)),
             (q.stop_A, "#d00000", "--", 1.4, f"損切り {q.stop_pips_A:.1f} p"),
             (q.target, "#0a8a2a", "--", 1.4, f"利確 {sg * (q.target - q.late_price) * 100:.1f} p"),
             (half, "#777777", ":", 1.1, "+0.5R"), (one, "#777777", ":", 1.1, "+1R")]
    lows, highs = [f.bl.min()] + [v[0] for v in items], [f.bh.max()] + [v[0] for v in items]
    if bands:
        ax.plot(i, f["mid"].values, color=D.PINK, lw=1.4, zorder=2)
        for c in ("u2", "l2"):
            ax.plot(i, f[c].values, color="#999999", lw=.8, zorder=2)
        lows.append(f["l2"].min())
        highs.append(f["u2"].max())
    lo, hi = np.nanmin(lows), np.nanmax(highs)
    pad = (hi - lo) * .08
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, n * 1.2)
    # 線の名前は右の余白に。近い線は縦にずらす
    gap, y = (hi - lo + 2 * pad) * .075, None
    for val, color, style, width, text in sorted(items, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=4)
        y = val if y is None else max(val, y + gap)
        ax.annotate(f"{text} {val:.3f}", xy=(n * 1.005, val), xytext=(n * 1.04, y), color=color, fontsize=9,
                    va="center", zorder=7, arrowprops=dict(arrowstyle="-", color=color, lw=.6),
                    bbox=dict(fc="white", ec="none", pad=1))
    end = f.index[-1] + minutes * MIN
    outside = []
    for t, text, color in ((q.t, "合図", "#1f4fa8"), (q.late, "入る時刻", "black"), (q.out, "出た時刻", "#6a00a8")):
        if f.index[0] <= t < end:
            x = xpos(f, minutes, t)
            ax.axvline(x, color=color, ls="-.", lw=1, zorder=2)
            ax.text(x, .01 if text != "入る時刻" else .07, text, color=color, fontsize=9, ha="center", va="bottom",
                    transform=ax.get_xaxis_transform(), zorder=9, bbox=dict(fc="white", ec="none", pad=1, alpha=.8))
        else:
            outside.append(f"{text} {t:%m-%d %H:%M}")
    if f.index[0] <= q.out < end:
        x = xpos(f, minutes, q.out)
        ax.plot([x], [q.out_price_A], marker="X", ms=12, color="#6a00a8", mec="white", ls="none", zorder=8)
    if outside:
        title += "   [この図の外: " + " / ".join(outside) + " UTC]"
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{f.index[t]:%m-%d %H:%M}" for t in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    m1 = F.load_m1()
    assert m1.DateTime.max() < F.CUT
    m1 = m1.set_index("DateTime")
    want = pd.read_csv(F.TABLES / "r44_rows.csv", comment="#")
    t = pd.concat([pd.read_csv(F.TABLES / f, comment="#") for f in ("r33_late.csv", "r35_late.csv")])
    p = want[["row", "N"]].merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert (p.alive == 1).all() and (p.valid_A == 1).all()
    p = p.assign(t=pd.to_datetime(p.signal_utc), late=pd.to_datetime(p.late_utc), out=pd.to_datetime(p.out_utc_A))
    p = p.sort_values(["late", "row", "N"]).reset_index(drop=True)
    bid = m1.rename(columns=dict(BidOpen="bo", BidHigh="bh", BidLow="bl", BidClose="bc"))[["bo", "bh", "bl", "bc"]]
    hours = bars(bid, 60)
    roll = hours.bc.rolling(20)
    hours["mid"], sd = roll.mean(), roll.std(ddof=0)
    hours["u2"], hours["l2"] = hours["mid"] + 2 * sd, hours["mid"] - 2 * sd
    fives = bars(bid, 5)
    table = []
    for n, q in enumerate(p.itertuples(), 1):
        name, sg = f"A{n:02d}", 1 if q.side == "buy" else -1
        pips = sg * (q.out_price_A - q.late_price) * 100 - .5
        # 入ってから出るまで。出た分の足は順番が分からないので出た値段だけ使う(life_end は足全体)
        col = "BidHigh" if sg > 0 else "AskLow"
        s = m1[(m1.index >= q.late) & (m1.index <= q.out)]
        if q.out_reason_A != "life_end":
            s = s.iloc[:-1]
        best = pd.concat([s[col], pd.Series([q.out_price_A], index=[q.out])])
        fav = sg * (best - q.late_price) * 100
        table.append(dict(name=name, row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, out_utc_A=q.out_utc_A,
                          stop_pips_A=q.stop_pips_A, result_pips=round(pips, 2),
                          max_fav_R=round(fav.max() / q.stop_pips_A, 3),
                          hours_to_max_fav=round((fav.idxmax() - q.late) / H, 2),
                          hours_held=round((q.out - q.late) / H, 2)))

        fig = plt.figure(figsize=(14, 15), dpi=100)
        tgt = sg * (q.target - q.late_price) * 100
        fig.text(.05, .986, f"{name}  {q.side.upper()}  {q.N} 時間後   損切り {q.stop_pips_A:.1f} / 利確 {tgt:.1f} pips "
                            f"= {tgt / q.stop_pips_A:.2f} 倍   出た理由 {q.out_reason_A}  結果 {pips:+.1f} pips",
                 fontsize=14, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_A, q.target)[0]
        fig.text(.05, .968, picture_gate.headline(sg, q.late_price, q.stop_A, q.target)
                 + f"   row {q.row}  実験 / 売買未使用  時刻は UTC", fontsize=11, va="center",
                 color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, y, .92, .272]) for y in (.67, .35, .03)]
        z = min(q.out + 12 * H, q.t + F.LIFE)
        panel(axes[0], hours[(hours.index >= (q.t - 48 * H).floor("h")) & (hours.index <= z)], q, 60,
              "60分足 Bid   ピンク=20本平均、灰=±2σ", True)
        long = q.out + 2 * H - (q.late - 3 * H) > 48 * H
        z5 = q.late + 36 * H if long else q.out + 2 * H
        panel(axes[1], fives[(fives.index >= (q.late - 3 * H).floor("5min")) & (fives.index <= z5)], q, 5,
              "5分足 Bid" + ("   長いので入ってから最初の 36 時間だけ" if long else ""), False)
        panel(axes[2], bid[(bid.index >= q.late - H) & (bid.index <= q.late + 3 * H)], q, 1,
              "1分足 Bid   入る 60 分前から 180 分後", False)
        path = OUT / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(F.TABLES / "r44_pics.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. result_pips includes -0.5 cost. max_fav_R: best price "
                 "from late entry to exit on Bid (SELL Ask low), in stop_pips_A; exit bar counts only the exit price "
                 "unless life_end\n")
        pd.DataFrame(table).to_csv(fh, index=False)
    got = list(OUT.glob("A*.png"))
    print("pictures", len(got), "rows", len(table), "max bytes", max(f.stat().st_size for f in got))
    print(pd.DataFrame(table).to_string(index=False))


if __name__ == "__main__":
    main()
