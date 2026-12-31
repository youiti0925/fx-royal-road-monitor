"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride_entries.csv の、暦の月ごとに最初の 1 回を描く(ほかの選び方はしない)。
dride/P??.png = 入る足まで(損切り p1〜p3 と利確 g1・g2)。dride/after/ = 入った後 10 日まで(2024-02-01 より前)。
利確が損切りの 2 倍に足りるかは scripts/picture_gate で確かめる(題の OK / SKIP は p1 と g1)。
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_dride as M  # noqa: E402
import ma_ride as R  # noqa: E402
import ride_pics as P  # noqa: E402
import picture_gate  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride"
AFTER = pd.Timedelta("10D")


def draw(name, row, m1, after):
    sg = 1 if row.side == "BUY" else -1
    entry, t = float(row.entry), row.time_utc
    seen = m1[m1.index < (t + AFTER if after else t)]     # t = 入る足が閉じる時刻
    b, d = M.frames(seen)                                  # 平均は見えている値だけで作る
    bar = t - pd.Timedelta("60min")
    today = M.day_of(pd.DatetimeIndex([t]))[0]
    if not after:
        d.loc[d.index >= today, "s20"] = np.nan            # 形成中の日には平均を引かない
    dd = d.iloc[max(0, d.index.searchsorted(today) - 60):]
    h = b[b.index >= bar - pd.Timedelta("7D")]
    lines = [(entry, "ENTRY", "magenta", "-")]
    for p, ls in (("p1", ":"), ("p2", "--"), ("p3", "-.")):
        lines.append((row[p], f"{p} {row[p + '_pips']:.1f}p", "#c92a2a", ls))
    for g, ls in (("g1", "--"), ("g2", "-.")):
        if pd.notna(row[g]):
            lines.append((row[g], f"{g} {row[g + '_pips']:.1f}p", "green", ls))

    fig, (ad, ah) = plt.subplots(2, 1, figsize=(13, 10), dpi=85)
    for ax, x in ((ad, dd), (ah, h)):
        P.candles(ax, x)
        n = np.arange(len(x))
        ax.plot(n, x.s20, color="orange", lw=1.4, label="SMA20")
        if ax is ah:
            ax.plot(n, x.s75, color="blue", lw=1.4, label="SMA75")
            xe = x.index.get_loc(bar)
            xp = x.index.searchsorted(row.pl_time_utc - pd.Timedelta("60min"))
            ax.plot(xp, row.pl, marker="o", ms=10, mfc="none", mec="black", mew=2, ls="none", zorder=6)
            ax.annotate("PL", (xp, row.pl), xytext=(0, -14 * sg), textcoords="offset points",
                        ha="center", va="center", fontsize=9)
            if after and pd.notna(row.ride_off_time):
                off = row.ride_off_time - pd.Timedelta("60min")
                if off in x.index:
                    ax.plot(x.index.get_loc(off), x.BidClose[off], marker="X", ms=12, color="black", ls="none", zorder=6)
                    ax.annotate("ride off", (x.index.get_loc(off), x.BidClose[off]), xytext=(0, 14 * sg),
                                textcoords="offset points", ha="center", va="center", fontsize=9)
        else:
            xe = x.index.get_loc(today) if today in x.index else len(x) - 1
        for y, _, c, ls in lines:
            ax.axhline(y, color=c, ls=ls, lw=0.7 if ls == "-" else 1.2)
        ax.plot(xe, entry, marker="^" if sg > 0 else "v", ms=10, color="magenta", mec="black", ls="none", zorder=5)
        ys = [y for y, *_ in lines]
        lo, hi = min(x.BidLow.min(), *ys), max(x.BidHigh.max(), *ys)
        pad = (hi - lo) * 0.06
        ax.set_ylim(lo - pad, hi + pad)
        step, last = (hi - lo + 2 * pad) * 0.055, None
        for y, s, c, _ in sorted(lines, key=lambda v: v[0]):
            ylab = y if last is None else max(y, last + step)
            last = ylab
            ax.annotate(f"{s} {y:.3f}", xy=(1.0, y), xycoords=("axes fraction", "data"), xytext=(1.015, ylab),
                        textcoords=("axes fraction", "data"), fontsize=8, color=c, va="center",
                        annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c, lw=0.6))
        if after:
            ax.axvline(xe, color="black", lw=1, ls="--")
        P.ticks(ax, x.index)
        fmt = "%y-%m-%d" if ax is ad else "%m-%d %H:%M"
        ax.set_xticklabels([x.index[int(v)].strftime(fmt) for v in ax.get_xticks()], fontsize=8)
        ax.legend(loc="upper left", fontsize=8)
    tail = " + 10 days after" if after else " (up to entry bar)"
    ad.set_title("Daily, 60 days before" + tail + ("" if after else "  (last candle = today so far)"), fontsize=9)
    ah.set_title("60m, 7 days before" + tail, fontsize=9)
    ok = pd.notna(row.g1) and picture_gate.check(sg, entry, row.p1, row.g1)[0]
    rrs = "  ".join(f"{p}/{g} " + (f"{row[f'rr_{p}_{g}']:.1f}x" if pd.notna(row[f"rr_{p}_{g}"]) else "-")
                    for p in M.STOPS for g in M.TARGETS)
    fig.suptitle(f"{'OK' if ok else 'SKIP(<2x)'} p1/g1   {name}  {row.side}  {t:%Y-%m-%d %H:%M} UTC  nth={row.nth}\n{rrs}",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.89, 0.95))
    out = (DOC / "after" if after else DOC) / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def main():
    m1 = R.load_m1()
    df = pd.read_csv(R.OUT / "dride_entries.csv", comment="#",
                     parse_dates=["time_utc", "time_jst", "pl_time_utc", "ride_off_time"])
    pick = df.groupby(df.time_utc.dt.to_period("M"), sort=True).head(1).head(24)
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (idx, row) in enumerate(pick.iterrows(), 1):
        name = f"P{n:02d}"
        draw(name, row, m1, False)
        draw(name, row, m1, True)
        pics.append(dict(picture=name + ".png", row=idx))
    with open(R.OUT / "dride_pics.csv", "w") as f:
        f.write("# chosen: first entry of each calendar month (no other choosing). row = 0-based data row of "
                "dride_entries.csv (comment and header lines not counted)\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("drawn", len(pics), "months", pick.time_utc.dt.to_period("M").nunique(), pick.side.value_counts().to_dict())


if __name__ == "__main__":
    main()
