"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
遅い入りの後に何が起きたかを見る絵(負けの見直し用)。対象は tables/dride13_rows.csv の 46 行、stop C。合計は出さない。
  python -B dride13_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

import dride10_late as L  # noqa: E402  (ma_ride が scripts/ を sys.path に入れる)
import picture_gate  # noqa: E402
from dride10_late import R, np, pd  # noqa: E402
from dride10_pics import candles  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = R.ROOT / "docs/research/v9_maride/dride13"
H = pd.Timedelta("1h")
MIN = pd.Timedelta("1min")


def pick():
    k = pd.read_csv(R.OUT / "dride13_rows.csv", comment="#")
    t = pd.concat([pd.read_csv(R.OUT / f, comment="#", parse_dates=["time_utc", "late_utc", "out_utc_C"])
                   .query(f"N == {n}") for f, n in (("dride10_late.csv", 12), ("dride11_late.csv", 8))])
    p = k.merge(t, on=["row", "N"], how="left", validate="one_to_one")
    assert len(p) == len(k) and p.late_utc.notna().all() and p.out_utc_C.notna().all() and (p.valid_C == 1).all()
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p["not_stop"] = (p.out_reason_C != "stop").astype(int)
    p = p.sort_values(["not_stop", "late_utc", "row"]).reset_index(drop=True)
    p.insert(0, "name", [f"S{i + 1:02d}" for i in range(len(p))])
    return p


def after(m1, q, sg):
    """遅い入り〜出口の有利・不利の最大(stop C 幅の倍数)と、有利の最大までの分。買いは Bid、売りは Ask。
    出口の足は、損切りなら有利側を数えない(損切りを先に見る決まり)。"""
    w = m1[(m1.index >= q.late_utc) & (m1.index <= q.out_utc_C)]
    up, down = ("BidHigh", "BidLow") if sg > 0 else ("AskLow", "AskHigh")
    fav = sg * (w[up] - q.late_price) * 100
    adv = sg * (q.late_price - w[down]) * 100
    last = w.index == q.out_utc_C
    out = sg * (q.out_price_C - q.late_price) * 100
    if q.out_reason_C == "stop":
        fav[last], adv[last] = out, -out
    elif q.out_reason_C == "target":
        fav[last] = out
    best, worst = max(fav.max(), 0), max(adv.max(), 0)
    mins = int((fav.idxmax() - q.late_utc) / MIN) if best > 0 else 0
    return best / q.stop_pips_C, worst / q.stop_pips_C, mins


def panel(ax, f, smas, q, sg, title):
    candles(ax, f)
    n = len(f)
    target = q.late_price + sg * q.target_pips_C / 100
    levels = [(q.entry, "grey", "-", "元の入り"),
              (q.late_price, "black", "-", picture_gate.entry_label(sg, q.late_price, q.stop_C, target)),
              (q.stop_C, "#d00000", "--", f"損切り C {q.stop_pips_C:.0f} p"),
              (target, "#0077aa", "--", f"利確 {q.target_pips_C:.0f} p")]
    for s, color in smas:
        ax.plot(np.arange(n), s.loc[f.index].to_numpy(), color=color, lw=1.4, zorder=2)
    lo = min([f.BidLow.min(), q.out_price_C] + [v for v, *_ in levels])
    hi = max([f.BidHigh.max(), q.out_price_C] + [v for v, *_ in levels])
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.18)
    used = []
    for val, color, style, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .06 for u in used):  # 名前を重ねない
            y += .01
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    at = lambda ts: max(f.index.searchsorted(ts, side="right") - 1, 0)
    ax.axvline(at(q.late_utc), color="black", ls=":", lw=1.5, zorder=2)
    step = f.index[1] - f.index[0] if n > 1 else H
    shown = q.out_utc_C < f.index[-1] + max(step, H if "60分" in title else 5 * MIN)
    if shown:
        ax.plot(at(q.out_utc_C), q.out_price_C, marker="X", ms=15, color="#ff00ff", mec="black", ls="", zorder=8)
        ax.annotate(f"出口 {q.out_reason_C}\n{q.out_utc_C:%m-%d %H:%M} {q.out_price_C:.3f}",
                    (at(q.out_utc_C), q.out_price_C), xytext=(0, 22 if sg * (q.out_price_C - q.late_price) > 0 else -38),
                    textcoords="offset points", ha="center", fontsize=10, zorder=9,
                    bbox=dict(facecolor="white", edgecolor="#ff00ff", pad=2, alpha=.85))
    else:
        title += f"  ※出口({q.out_utc_C:%m-%d %H:%M} {q.out_price_C:.3f})はこの図より後"
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)
    return shown


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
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
        start = q.late_utc - 48 * H
        end = min(q.out_utc_C + 12 * H, start + pd.Timedelta("10D"))
        h = b60[(b60.index >= start.floor("60min")) & (b60.index <= end)]
        five = b5[(b5.index >= q.late_utc - 6 * H) & (b5.index <= min(q.out_utc_C + 3 * H, q.late_utc + 30 * H))]
        fig = plt.figure(figsize=(16, 12), dpi=100)
        fig.text(.05, .978, f"{q.name}  {q.side}  結果 {result} {pips:+.1f} pips  損切り幅 {q.stop_pips_C:.1f} pips  "
                            f"best +{mfe:.1f}R after entry", fontsize=15, va="center")
        target = q.late_price + sg * q.target_pips_C / 100
        ok = picture_gate.check(sg, q.late_price, q.stop_C, target)[0]
        fig.text(.05, .952, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, target)}", fontsize=12,
                 va="center", color="black" if ok else "#d00000")
        a1, a2 = (fig.add_axes([.055, b, .93, .39]) for b in (.522, .055))
        if not panel(a1, h, ((s20, "orange"), (s75, "blue")), q, sg, "60分足 Bid(橙 = SMA20、青 = SMA75。時刻は UTC)"):
            hidden60.append(q.name)
        if not panel(a2, five, ((f20, "orange"),), q, sg, "5分足 Bid(橙 = 5分終値の SMA20。点線 = 遅い入り)"):
            hidden5.append(q.name)
        path = DOC / f"{q.name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)
        out.append(dict(name=q.name, row=q.row, N=q.N, micro=q.micro, side=q.side, result=result, result_pips=pips,
                        hours_to_exit=round((q.out_utc_C - q.late_utc) / H, 2), mfe_after_R=round(mfe, 2),
                        mae_after_R=round(mae, 2), minutes_to_mfe_after=mins))
    pd.DataFrame(out).to_csv(R.OUT / "dride13_pics.csv", index=False)
    got = list(DOC.glob("S*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "exit_off_60", hidden60,
          "exit_off_5", hidden5)


if __name__ == "__main__":
    main()
