"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
24 時間後に入る形の目隠し絵 24 枚(N=24、alive=1 を時間順に同じ間隔で取る)。遅い入りの分より後は描かない。
  python -B dride10_pics.py"""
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

plt.rcParams["font.family"] = "IPAGothic"
DOC = R.ROOT / "docs/research/v9_maride/dride10"
H = pd.Timedelta("1h")


def candles(ax, f):
    x = np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("BidOpen", "BidHigh", "BidLow", "BidClose"))
    col = np.where(c >= o, "#1a9850", "#d73027")
    ax.vlines(x, l, h, colors=col, lw=1, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .0015), bottom=np.minimum(o, c), width=.65, color=col, zorder=3)


def levels_of(q, sg):
    ok = {k: getattr(q, f"valid_{k}") == 1 and picture_gate.check(sg, q.late_price, getattr(q, f"stop_{k}"), q.g1)[0]
          for k in "AC"}
    if ok["A"] and ok["C"]:
        name = picture_gate.entry_label(sg, q.late_price, q.stop_A, q.g1)
    else:
        name = "24時間後の値段(" + " / ".join(f"{k}: {'入る' if ok[k] else '見送り'}" for k in "AC") + ")"
    pips = lambda v: f"{100 * sg * (q.late_price - v):.0f} p"
    return [(q.entry, "grey", "-", "元の入り"), (q.late_price, "black", "-", name),
            (q.stop_A, "#d00000", "--", f"stop A {pips(q.stop_A)}"),
            (q.stop_C, "#7b2cbf", "--", f"stop C {pips(q.stop_C)}"),
            (q.g1, "#0077aa", "--", f"target {100 * sg * (q.g1 - q.late_price):.0f} p")]


def panel(ax, f, q, sg, title, step):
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
        while any(abs(y - u) < .06 for u in used):  # 名前を重ねない
            y += .01
        used.append(y)
        ax.text(n * 1.01, lo + y * (hi - lo), text, color=color, fontsize=11, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axvline(max(f.index.searchsorted(q.time_utc, side="right") - 1, 0), color="grey", ls=":", lw=1.3, zorder=2)
    # 目盛りは日付を出さず、元の入りからの時間
    ticks = list(range(0, n, step))
    ax.set_xticks(ticks, [f"{(f.index[i] - q.time_utc) / H:+.0f}h" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def pick():
    t = pd.read_csv(R.OUT / "dride10_late.csv", comment="#", parse_dates=["time_utc", "late_utc"])
    z = t[(t.N == 24) & (t.alive == 1)].sort_values(["time_utc", "row"])
    p = z.iloc[[int((i + .5) * len(z) / 24) for i in range(24)]]
    assert p.row.is_unique
    p = p.iloc[np.random.RandomState(10).permutation(24)].reset_index(drop=True)
    p["entry"] = L.rows().set_index("row").entry.loc[p.row].to_numpy()
    p.insert(0, "micro", [f"P{i + 1:02d}" for i in range(24)])
    return p


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = R.load_m1()
    p = pick()
    for q in p.itertuples():
        sg = 1 if q.side == "BUY" else -1
        past = m1[(m1.index >= q.time_utc - pd.Timedelta("40D")) & (m1.index < q.late_utc)]  # 入る分より後は使わない
        hour = R.bars(past, "60min")
        s20, s75 = hour.BidClose.rolling(20).mean(), hour.BidClose.rolling(75).mean()
        h = hour[hour.index >= q.time_utc - pd.Timedelta("3D")]
        five = R.bars(past[past.index >= q.time_utc - 3 * H], "5min")
        fig = plt.figure(figsize=(14, 11), dpi=100)
        fig.text(.05, .982, f"{q.micro}  {q.side}", fontsize=15, va="center")
        for k, y in (("A", .958), ("C", .936)):
            if getattr(q, f"valid_{k}") == 1:
                stop = getattr(q, f"stop_{k}")
                ok = picture_gate.check(sg, q.late_price, stop, q.g1)[0]
                text = picture_gate.headline(sg, q.late_price, stop, q.g1)
            else:
                ok, text = False, "見送り(損切りが 3 pips 未満、または利確を過ぎている)"
            fig.text(.05, y, f"損切り {k}: {text}", fontsize=13, va="center", color="black" if ok else "#d00000")
        axes = [fig.add_axes([.06, b, .92, .385]) for b in (.51, .05)]
        panel(axes[0], h, q, sg, "60分足 Bid(橙 = SMA20、青 = SMA75。横軸は元の入りからの時間)", max(len(h) // 10, 1))
        for s, color in ((s20, "orange"), (s75, "blue")):
            axes[0].plot(np.arange(len(h)), s.loc[h.index].to_numpy(), color=color, lw=1.4, zorder=2, scaley=False)
        panel(axes[1], five, q, sg, "5分足 Bid(元の入りの3時間前 〜 24時間後の入りの直前)", max(len(five) // 10, 1))
        path = DOC / f"{q.micro}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (q.micro, path.stat().st_size)
    with open(R.OUT / "dride10_key.csv", "w") as f:
        f.write("# blind key: picture micro -> row (0-based data row of dride2_entries.csv). N=24h, target g1\n")
        p[["micro", "row"]].to_csv(f, index=False)
    got = list(DOC.glob("P*.png"))
    print("pictures", len(got), "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
