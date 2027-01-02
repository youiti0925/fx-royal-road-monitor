"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
h1w_entries.csv の ok2x_w3_tb の回から、月ごとに最初の 1 回(24 か月)を描く。損切り w1〜w5 と利確 tb・tc。
h1w/W??.png = 入る足まで。h1w/after/W??.png = 入った後 5 日まで(2024-02-01 より前まで)。
上 = 60分足 10 日分(240 本)、下 = 5分足 12 時間分。倍率は scripts/picture_gate.py。
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_h1 as H  # noqa: E402
import ma_ride as R  # noqa: E402
import ride_pics as P  # noqa: E402
import picture_gate  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/h1w"
AFTER = pd.Timedelta("5D")
STYLE = {"w1": ("#ff6b6b", ":"), "w2": ("#e03131", "--"), "w3": ("#c92a2a", "-."),
         "w4": ("#862e2e", (0, (8, 3))), "w5": ("#d6336c", (0, (3, 1, 1, 1, 1, 1)))}


def draw(name, row, x, m1, after):
    sg = 1 if row.side == "BUY" else -1
    entry, t = float(row.entry), row.time
    t5 = x.t
    i = t5.get_loc(t)
    j = t5.searchsorted(t + AFTER, "right") - 1 if after else i
    seen = m1[m1.index < t5[j] + pd.Timedelta("5min")]
    h = R.bars(seen.loc[t - pd.Timedelta("30D"):], "60min").join(x.b60[["s20", "s75"]])
    if seen.index[-1].minute != 59:
        h.loc[h.index[-1], ["s20", "s75"]] = np.nan
    h = h.iloc[max(0, h.index.get_loc(t.floor("60min")) - 239):]
    f = x.m5.iloc[max(0, i - 143):j + 1]
    k = x.i5[t5.get_indexer(f.index)]

    lines = [(entry, "ENTRY", "magenta", "-")]
    for w, (c, ls) in STYLE.items():
        if pd.notna(row[w]):
            lines.append((row[w], f"{w} {row[w + '_pips']:.1f}p", c, ls))
    for tn, ls in (("tb", "--"), ("tc", "-.")):
        if pd.notna(row[tn]):
            lines.append((row[tn], f"{tn} {100 * sg * (row[tn] - entry):.1f}p", "green" if tn == "tb" else "#5c940d", ls))

    fig, (a60, a5) = plt.subplots(2, 1, figsize=(13, 10), dpi=85)
    for ax, d in ((a60, h), (a5, f)):
        P.candles(ax, d)
        n = np.arange(len(d))
        if ax is a60:
            ax.plot(n, d.s20, color="orange", lw=1.4, label="SMA20 (60m)")
            ax.plot(n, d.s75, color="blue", lw=1.4, label="SMA75 (60m)")
            xx = d.index.get_loc(t.floor("60min"))
        else:
            ax.plot(n, x.s20[k], color="orange", lw=1.4, drawstyle="steps-post")
            ax.plot(n, x.s75[k], color="blue", lw=1.4, drawstyle="steps-post")
            xx = d.index.get_loc(t)
        for y, _, c, ls in lines:
            ax.axhline(y, color=c, ls=ls, lw=0.7 if ls == "-" else 1.3)
        ax.plot(xx, entry, marker="^" if sg > 0 else "v", ms=10, color="magenta", mec="black", ls="none", zorder=5)
        ys = [y for y, *_ in lines]
        lo, hi = min(d.BidLow.min(), *ys), max(d.BidHigh.max(), *ys)
        pad = (hi - lo) * 0.06
        ax.set_ylim(lo - pad, hi + pad)
        step, last = (hi - lo + 2 * pad) * (0.055 if ax is a60 else 0.055), None
        for y, s, c, _ in sorted(lines, key=lambda v: v[0]):
            ylab = y if last is None else max(y, last + step)
            last = ylab
            ax.annotate(f"{s} {y:.3f}", xy=(1.0, y), xycoords=("axes fraction", "data"), xytext=(1.015, ylab),
                        textcoords=("axes fraction", "data"), fontsize=8, color=c, va="center",
                        annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c, lw=0.6))
        if after:
            ax.axvline(xx, color="black", lw=1, ls="--")
        P.ticks(ax, d.index)
        if after:
            ax.set_xticklabels([d.index[int(v)].strftime("%m-%d %H:%M") for v in ax.get_xticks()], fontsize=8)
    a60.legend(loc="upper left", fontsize=8)
    tail = " + 5 days after" if after else " (up to entry bar)"
    a60.set_title("60m, last 10 days" + tail, fontsize=9)
    a5.set_title("5m, last 12 hours" + tail + "  (orange/blue = last closed 60m SMA20/75)", fontsize=9)
    stops = "  ".join(f"{w} {row[w + '_pips']:.1f}" if pd.notna(row[w]) else f"{w} -" for w in STYLE)
    rrs = "  ".join(f"{w} {row[f'rr_{w}_tb']:.1f}x" if pd.notna(row[f"rr_{w}_tb"]) else f"{w} -" for w in STYLE)
    ok = picture_gate.check(sg, entry, row.w3, row.tb)[0]
    fig.suptitle(f"{'' if ok else 'SKIP(<2x) '}{name}  {row.side}  {row.entry_close_time:%Y-%m-%d %H:%M} UTC\n"
                 f"stop pips: {stops}\ntb/stop: {rrs}", fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.89, 0.93))
    out = (DOC / "after" if after else DOC) / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def main():
    m1 = R.load_m1()
    x = H.H1(m1)
    df = pd.read_csv(R.OUT / "h1w_entries.csv", comment="#", parse_dates=["time", "entry_close_time"])
    pool = df[df.ok2x_w3_tb == 1]
    pick = pool.groupby(pool.time.dt.to_period("M"), sort=True).head(1)
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (idx, row) in enumerate(pick.iterrows(), 1):
        name = f"W{n:02d}"
        draw(name, row, x, m1, False)
        draw(name, row, x, m1, True)
        pics.append(dict(picture=name + ".png", row=idx))
    with open(R.OUT / "h1w_pics.csv", "w") as fp:
        fp.write("# chosen: rows with ok2x_w3_tb==1, the first one in each calendar month (no other choosing). "
                 "row = 0-based data row of h1w_entries.csv (comment and header lines not counted)\n")
        pd.DataFrame(pics).to_csv(fp, index=False)
    print("pool", len(pool), "drawn", len(pics), "months", pick.time.dt.to_period("M").nunique())


if __name__ == "__main__":
    main()
