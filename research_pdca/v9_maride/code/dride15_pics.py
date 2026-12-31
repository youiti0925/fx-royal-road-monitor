"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride14 の 34 回(tables/dride14_key.csv、全部)の、遅い入りの後に何が起きたかを見る絵。stop C。合計は出さない。
描き方と表の列は dride13_pics.py と同じ(1分足の段と、入った後に一番有利へ進んだ点を足した)。
  python -B dride15_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride13_pics as P  # noqa: E402
from dride13_pics import H, L, MIN, R, Image, np, pd, picture_gate, plt, after, panel  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride15"


def pick():
    k = pd.read_csv(R.OUT / "dride14_key.csv", comment="#")
    t = pd.read_csv(R.OUT / "dride11_late.csv", comment="#", parse_dates=["time_utc", "late_utc", "out_utc_C"])
    p = k.merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert len(p) == 34 and p.late_utc.notna().all() and p.out_utc_C.notna().all() and (p.valid_C == 1).all()
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p["win"] = (np.where(p.side == "BUY", 1, -1) * (p.out_price_C - p.late_price) > 0).astype(int)
    p = p.sort_values(["win", "late_utc", "row"]).reset_index(drop=True)
    p.insert(0, "name", [f"U{i + 1:02d}" for i in range(len(p))])
    return p


def draw(ax, f, smas, q, sg, title, best, mins):
    shown = panel(ax, f, smas, q, sg, title)
    at_ts = q.late_utc + mins * MIN
    step = f.index[1] - f.index[0]
    if best > 0 and f.index[0] <= at_ts < f.index[-1] + max(step, MIN):
        price = q.late_price + sg * best * q.stop_pips_C / 100
        i = max(f.index.searchsorted(at_ts, side="right") - 1, 0)
        lo, hi = ax.get_ylim()
        ax.set_ylim(min(lo, price - (hi - lo) * .08), max(hi, price + (hi - lo) * .08))
        ax.plot(i, price, marker="*", ms=16, color="#00b050", mec="black", ls="", zorder=8)
        ax.annotate(f"一番有利 +{best * q.stop_pips_C:.1f} p ({best:.1f}R)", (i, price),
                    xytext=(0, 9 if sg > 0 else -18), textcoords="offset points", ha="center", fontsize=10, zorder=9,
                    bbox=dict(facecolor="white", edgecolor="#00b050", pad=1, alpha=.85))
    return shown


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    assert m1.index.max() < R.END
    b60, b5 = R.bars(m1, "60min"), R.bars(m1, "5min")
    s20, s75 = b60.BidClose.rolling(20).mean(), b60.BidClose.rolling(75).mean()
    f20 = b5.BidClose.rolling(20).mean()
    out, hidden60, hidden5 = [], [], []
    for q in pick().itertuples():
        sg = 1 if q.side == "BUY" else -1
        result = q.out_reason_C
        assert result in ("stop", "target", "life_end")
        pips = round(sg * (q.out_price_C - q.late_price) * 100, 1)
        mfe, mae, mins = after(m1, q, sg)
        h = b60[(b60.index >= (q.late_utc - 48 * H).floor("60min")) & (b60.index <= q.out_utc_C + 6 * H)]
        five = b5[(b5.index >= q.late_utc - 3 * H) & (b5.index <= min(q.out_utc_C, q.late_utc + 36 * H))]
        one = m1[(m1.index >= q.late_utc - 30 * MIN) & (m1.index <= q.late_utc + 120 * MIN)]
        fig = plt.figure(figsize=(16, 17), dpi=100)
        target = q.late_price + sg * q.target_pips_C / 100
        fig.text(.05, .984, f"{q.name}  {q.side}  結果 {result} {pips:+.1f} pips  損切り幅 {q.stop_pips_C:.1f} pips  "
                            f"利確幅 {q.target_pips_C:.1f} pips  best +{mfe:.1f}R after entry", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_C, target)[0]
        fig.text(.05, .965, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, target)}", fontsize=12,
                 va="center", color="black" if ok else "#d00000")
        a1, a2, a3 = (fig.add_axes([.055, b, .93, .272]) for b in (.668, .350, .032))
        if not draw(a1, h, ((s20, "orange"), (s75, "blue")), q, sg,
                    "60分足 Bid(橙 = SMA20、青 = SMA75。時刻は UTC)", mfe, mins):
            hidden60.append(q.name)
        if not draw(a2, five, ((f20, "orange"),), q, sg, "5分足 Bid(橙 = 5分終値の SMA20。点線 = 遅い入り)",
                    mfe, mins):
            hidden5.append(q.name)
        draw(a3, one, (), q, sg, "1分足 Bid(遅い入りの 30 分前 〜 120 分後。点線 = 遅い入り)", mfe, mins)
        path = DOC / f"{q.name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        out.append(dict(name=q.name, row=q.row, N=q.N, micro=q.micro, side=q.side, result=result, result_pips=pips,
                        hours_to_exit=round((q.out_utc_C - q.late_utc) / H, 2), mfe_after_R=round(mfe, 2),
                        mae_after_R=round(mae, 2), minutes_to_mfe_after=mins))
    pd.DataFrame(out).to_csv(R.OUT / "dride15_pics.csv", index=False)
    got = list(DOC.glob("U*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "exit_off_60", hidden60,
          "exit_off_5", hidden5)


if __name__ == "__main__":
    main()
