"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
tables/dride21_rows.csv の 27 回の、入った後を見る絵(負けの見直し用)。stop C。合計・勝率は出さない。
  python -B research_pdca/v9_maride/code/dride21_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride13_pics as P  # noqa: E402
from dride13_pics import H, MIN, R, Image, np, pd, picture_gate, plt, after, candles  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride21"


def pick():
    k = pd.read_csv(R.OUT / "dride21_rows.csv", comment="#")
    t = pd.concat([pd.read_csv(R.OUT / f, comment="#", parse_dates=["time_utc", "late_utc", "out_utc_C"])
                   for f in ("dride10_late.csv", "dride11_late.csv")])
    p = k.merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert len(p) == len(k) and p.late_utc.notna().all() and p.out_utc_C.notna().all() and (p.valid_C == 1).all()
    p = p.sort_values(["late_utc", "row"]).reset_index(drop=True)
    p.insert(0, "name", [f"Y{i + 1:02d}" for i in range(len(p))])
    return p


def panel(ax, f, smas, q, sg, title, step, band=None):
    """step = 足の長さ。図の外の時刻は線を引かず、題に書く。"""
    candles(ax, f)
    n = len(f)
    x = np.arange(n)
    risk = q.stop_pips_C / 100
    target = q.late_price + sg * q.target_pips_C / 100
    levels = [(q.late_price, "black", "-", 1.3, picture_gate.entry_label(sg, q.late_price, q.stop_C, target)),
              (q.stop_C, "#d00000", "--", 1.3, f"損切り {q.stop_pips_C:.1f} p"),
              (target, "#008a2e", "--", 1.3, f"利確 {q.target_pips_C:.1f} p"),
              (q.late_price + sg * .5 * risk, "grey", ":", 1.0, "+0.5R"),
              (q.late_price + sg * risk, "grey", ":", 1.0, "+1R")]
    lows, highs = [f.BidLow.min()], [f.BidHigh.max()]
    for s, color, ls, label in smas:
        v = s.loc[f.index].to_numpy()
        ax.plot(x, v, color=color, lw=1.2, ls=ls, zorder=2, label=label)
    if band is not None:
        ax.fill_between(x, band[0].loc[f.index], band[1].loc[f.index], color="orange", alpha=.08, zorder=1)
    lo = min(lows + [q.out_price_C] + [v[0] for v in levels])
    hi = max(highs + [q.out_price_C] + [v[0] for v in levels])
    pad = (hi - lo) * .09
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.14)
    used = []
    for val, color, style, width, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=width, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .065 for u in used):  # 名前を重ねない
            y += .01
        used.append(y)
        ax.text(n * 1.008, lo + y * (hi - lo), text, color=color, fontsize=10, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    inside = lambda ts: f.index[0] <= ts < f.index[-1] + step
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    off = []
    for j, (ts, color, ls, text) in enumerate(((q.time_utc, "#8040c0", "-.", "元の入り"),
                                               (q.late_utc, "black", ":", "遅い入り"),
                                               (q.out_utc_C, "#ff00ff", ":", "出口"))):
        if inside(ts):
            ax.axvline(at(ts), color=color, ls=ls, lw=1.4, zorder=2)
            ax.text(at(ts), .985 - .065 * j, text, color=color, fontsize=9, transform=ax.get_xaxis_transform(),
                    va="top", ha="left", zorder=7, bbox=dict(facecolor="white", edgecolor="none", pad=.5, alpha=.8))
        else:
            off.append(f"{text} {ts:%m-%d %H:%M} は図の{'前' if ts < f.index[0] else '後'}")
    if inside(q.out_utc_C):
        ax.plot(at(q.out_utc_C), q.out_price_C, marker="X", ms=13, color="#ff00ff", mec="black", ls="", zorder=8)
    if off:
        title += "  ※" + "、".join(off)
    if any(s[3] for s in smas):
        ax.legend(loc="lower left", fontsize=9)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    assert m1.index.max() < pd.Timestamp("2024-02-01", tz=m1.index.tz)
    b60, b5 = R.bars(m1, "60min"), R.bars(m1, "5min")
    s20, s75 = b60.BidClose.rolling(20).mean(), b60.BidClose.rolling(75).mean()
    sd = b60.BidClose.rolling(20).std(ddof=0)
    up, dn = s20 + 2 * sd, s20 - 2 * sd
    out = []
    for q in pick().itertuples():
        sg = 1 if q.side == "BUY" else -1
        assert q.out_reason_C in ("stop", "target", "life_end")
        pips = round(sg * (q.out_price_C - q.late_price) * 100, 1)
        mfe, _, mins = after(m1, q, sg)
        target = q.late_price + sg * q.target_pips_C / 100
        h = b60[(b60.index >= (q.late_utc - 72 * H).floor("60min")) & (b60.index <= q.out_utc_C + 12 * H)]
        cut = q.out_utc_C + 2 * H - q.late_utc > 36 * H
        end5 = q.late_utc + 36 * H if cut else q.out_utc_C + 2 * H
        five = b5[(b5.index >= q.late_utc - 3 * H) & (b5.index <= end5)]
        one = m1[(m1.index >= q.late_utc - 60 * MIN) & (m1.index <= q.late_utc + 180 * MIN)]
        fig = plt.figure(figsize=(16, 17), dpi=100)
        fig.text(.05, .984, f"{q.name}  {q.side}  {q.N} 時間後  損切り {q.stop_pips_C:.1f} / 利確 {q.target_pips_C:.1f} pips "
                            f"({q.target_pips_C / q.stop_pips_C:.1f}倍)  出口 {q.out_reason_C}  結果 {pips:+.1f} pips",
                 fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_C, target)[0]
        fig.text(.05, .965, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, target)}   時刻は UTC",
                 fontsize=12, va="center", color="black" if ok else "#d00000")
        a1, a2, a3 = (fig.add_axes([.055, b, .93, .272]) for b in (.668, .350, .032))
        panel(a1, h, ((s20, "orange", "-", "20本平均"), (up, "orange", "--", "±2σ"), (dn, "orange", "--", None),
                      (s75, "blue", "-", "SMA75")), q, sg, "60分足 Bid", H, band=(dn, up))
        panel(a2, five, (), q, sg, "5分足 Bid" + ("(長いので入った後の 36 時間だけ)" if cut else ""), 5 * MIN)
        panel(a3, one, (), q, sg, "1分足 Bid(遅い入りの 60 分前 〜 180 分後)", MIN)
        path = DOC / f"{q.name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        out.append(dict(name=q.name, row=q.row, N=q.N, side=q.side, late_utc=q.late_utc, out_utc_C=q.out_utc_C,
                        stop_pips_C=q.stop_pips_C, result_pips=pips, max_fav_R=round(mfe, 2),
                        hours_to_max_fav=round(mins / 60, 2), hours_held=round((q.out_utc_C - q.late_utc) / H, 2)))
    with open(R.OUT / "dride21_pics.csv", "w", encoding="utf-8") as fh:
        fh.write("# AI-assumed. Stop C. max_fav_R = best favourable progress (BUY Bid, SELL Ask, 1m) from late entry "
                 "to exit, in multiples of stop_pips_C; exit bar of a stop is not counted. Times UTC.\n")
        pd.DataFrame(out).to_csv(fh, index=False)
    got = list(DOC.glob("Y*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
