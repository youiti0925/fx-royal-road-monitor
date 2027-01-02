"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
12 時間後に入る形の目隠し絵(N=12、alive=1、valid_C=1、rr_C>=2、pos_R>=0.25 の全部)。遅い入りの分より後は描かない。
  python -B dride11_pics.py"""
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
DOC = R.ROOT / "docs/research/v9_maride/dride11"
H = pd.Timedelta("1h")


def levels_of(q, sg):
    return [(q.entry, "grey", "-", "元の入り"),
            (q.late_price, "black", "-", picture_gate.entry_label(sg, q.late_price, q.stop_C, q.g1)),
            (q.stop_C, "#d00000", "--", f"stop {100 * sg * (q.late_price - q.stop_C):.0f} p"),
            (q.g1, "#0077aa", "--", f"target {100 * sg * (q.g1 - q.late_price):.0f} p")]


def panel(ax, f, q, sg, title, step, label):
    candles(ax, f)
    n = len(f)
    levels = levels_of(q, sg)
    lo = min([f.BidLow.min()] + [v for v, *_ in levels])
    hi = max([f.BidHigh.max()] + [v for v, *_ in levels])
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1, n * 1.3)
    used = []
    for val, color, style, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=style, lw=1.3, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .09 for u in used):  # 名前を重ねない
            y += .01
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    if q.time_utc >= f.index[0]:  # 元の入りの時刻(窓の中にある時だけ)
        ax.axvline(max(f.index.searchsorted(q.time_utc, side="right") - 1, 0), color="grey", ls=":", lw=1.3, zorder=2)
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [label(f.index[i]) for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def pick():
    t = pd.read_csv(R.OUT / "dride10_late.csv", comment="#", parse_dates=["time_utc", "late_utc"])
    z = t[(t.N == 12) & (t.alive == 1) & (t.valid_C == 1) & (t.rr_C >= 2) & (t.pos_R >= .25)]
    z = z.sort_values(["time_utc", "row"])
    assert z.row.is_unique
    p = z.iloc[np.random.RandomState(11).permutation(len(z))].reset_index(drop=True)
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "micro", [f"Q{i + 1:02d}" for i in range(len(p))])
    return p


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    p = pick()
    gate_no, gaps = 0, []
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        past = m1[(m1.index >= q.time_utc - pd.Timedelta("40D")) & (m1.index < q.late_utc)]  # 入る分より後は使わない
        hour = R.bars(past, "60min")
        s20, s75 = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        h = hour[hour.index >= q.time_utc - pd.Timedelta("3D")]
        five = R.bars(past[past.index >= q.time_utc - 3 * H], "5min")
        one = past[past.index >= q.late_utc - pd.Timedelta("90min")]
        gap = len(one) < 30  # 週末などの空きで直前 90 分に足がほぼ無い時は、直前の 90 本
        if gap:
            one = past.tail(90)
            gaps.append(q.micro)
        fig = plt.figure(figsize=(14, 15), dpi=100)
        fig.text(.05, .984, f"{q.micro}  {q.side}", fontsize=15, va="center")
        ok = picture_gate.check(sg, q.late_price, q.stop_C, q.g1)[0]
        gate_no += not ok
        fig.text(.05, .966, f"損切り: {picture_gate.headline(sg, q.late_price, q.stop_C, q.g1)}", fontsize=13,
                 va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, b, .92, .272]) for b in (.669, .351, .033)]
        hours = lambda ts: f"{(ts - q.time_utc) / H:+.0f}h"
        mins = lambda ts: f"{(ts - q.late_utc) / pd.Timedelta('1min'):+.0f}m"
        panel(axes[0], h, q, sg, "60分足 Bid(橙 = SMA20、青 = SMA75。横軸は元の入りからの時間)",
              max(len(h) // 10, 1), hours)
        for s, color in ((s20, "orange"), (s75, "blue")):
            axes[0].plot(np.arange(len(h)), s.loc[h.index].to_numpy(), color=color, lw=1.4, zorder=2, scaley=False)
        panel(axes[1], five, q, sg, "5分足 Bid(元の入りの3時間前 〜 遅い入りの直前)", max(len(five) // 10, 1), hours)
        panel(axes[2], one, q, sg, "1分足 Bid(市場が開いていた直前の 90 本。間に休みあり。横軸は遅い入りまでの分)" if gap
              else "1分足 Bid(遅い入りの直前 90 分。横軸は遅い入りまでの分)",
              max(len(one) // 10, 1), mins)
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride11_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv). N=12h, stop C, target g1\n")
        p[["micro", "row"]].to_csv(f, index=False)
    got = list(DOC.glob("Q*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got), "gate_no", gate_no, "gap_1m", len(gaps), gaps)


if __name__ == "__main__":
    main()
