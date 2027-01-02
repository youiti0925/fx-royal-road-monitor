"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride2_entries.csv の long_pull かつ ok2x_p1_g1 で、dride_pics.csv に無い回から、月ごとに最初の 1 回
(24 か月に足りない時は、古い月から順に月の最後の 1 回を足す)。ほかの選び方はしない。
dride2/Q??.png = 入る足まで(損切り p1・p4 と利確 g1)。dride2/after/ = 入った後 10 日まで(2024-02-01 より前)。
利確が損切りの 2 倍に足りるかは scripts/picture_gate で確かめる(題の上の文は p1 と g1)。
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

DOC = R.ROOT / "docs/research/v9_maride/dride2"
H1 = pd.Timedelta("60min")


def panel(ax, x, lines, fmt):
    P.candles(ax, x)
    ys = [y for y, *_ in lines]
    lo, hi = min([x.BidLow.min()] + ys), max([x.BidHigh.max()] + ys)
    pad = (hi - lo) * 0.07
    ax.set_ylim(lo - pad, hi + pad)
    step, last = (hi - lo + 2 * pad) * 0.065, None
    for y, s, c, ls in sorted(lines, key=lambda v: v[0]):
        ax.axhline(y, color=c, ls=ls, lw=0.7 if ls == "-" else 1.2)
        ylab = y if last is None else max(y, last + step)
        last = ylab
        ax.annotate(f"{s} {y:.3f}", xy=(1.0, y), xycoords=("axes fraction", "data"), xytext=(1.015, ylab),
                    textcoords=("axes fraction", "data"), fontsize=8, color=c, va="center",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=c, lw=0.6))
    P.ticks(ax, x.index)
    ax.set_xticklabels([x.index[int(v)].strftime(fmt) for v in ax.get_xticks()], fontsize=8)


def draw(name, row, m1, after):
    sg = 1 if row.side == "BUY" else -1
    entry, t = float(row.entry), row.time_utc
    seen = m1[m1.index < (t + pd.Timedelta("10D") if after else t)]   # t = 入る足が閉じる時刻
    b, d = M.frames(seen)
    bar, today = t - H1, M.day_of(pd.DatetimeIndex([t]))[0]
    if not after:
        d.loc[d.index >= today, "s20"] = np.nan                      # 形成中の日には平均を引かない
    dd = d.iloc[max(0, d.index.searchsorted(today) - 60):]
    since = min(bar - pd.Timedelta("7D"), row.H0_time_utc - 13 * H1)  # H0 が 7 日より前なら広げる
    h = b[b.index >= since]
    lines = [(entry, "ENTRY", "magenta", "-"),
             (row.p1, f"p1 {row.p1_pips:.1f}p", "#c92a2a", "--"),
             (row.p4, f"p4 {row.p4_pips:.1f}p", "#c92a2a", ":"),
             (row.g1, f"g1 {row.g1_pips:.1f}p", "green", "--")]
    n_ax = 2 if after else 3
    fig, axes = plt.subplots(n_ax, 1, figsize=(13, 9.5 if after else 13), dpi=80)
    ad, ah = axes[0], axes[1]
    mk = "^" if sg > 0 else "v"

    panel(ad, dd, lines, "%y-%m-%d")
    ad.plot(np.arange(len(dd)), dd.s20, color="orange", lw=1.4, label="SMA20")
    xd = dd.index.get_loc(today) if today in dd.index else len(dd) - 1
    ad.plot(xd, entry, marker=mk, ms=9, color="magenta", mec="black", ls="none", zorder=5)

    panel(ah, h, lines, "%m-%d %H:%M")
    n = np.arange(len(h))
    ah.plot(n, h.s20, color="orange", lw=1.4, label="SMA20")
    ah.plot(n, h.s75, color="blue", lw=1.4, label="SMA75")
    xe = h.index.get_loc(bar)
    ah.plot(xe, entry, marker=mk, ms=10, color="magenta", mec="black", ls="none", zorder=5)
    for lab, when, y, off in (("PL", row.pl_time_utc, row.pl, -15 * sg), ("H0", row.H0_time_utc, row.H0, 15 * sg)):
        xx = h.index.get_loc(when - H1)
        ah.plot(xx, y, marker="o", ms=10, mfc="none", mec="black", mew=2, ls="none", zorder=6)
        ah.annotate(lab, (xx, y), xytext=(0, off), textcoords="offset points", ha="center", va="center", fontsize=9)

    if after:
        ad.axvline(xd, color="black", lw=1, ls="--")
        ah.axvline(xe, color="black", lw=1, ls="--")
        off = row.ride_off_time - H1 if pd.notna(row.ride_off_time) else None
        if off is not None and off in h.index:
            xo = h.index.get_loc(off)
            ah.plot(xo, h.BidClose[off], marker="X", ms=12, color="black", ls="none", zorder=6)
            ah.annotate("ride off", (xo, h.BidClose[off]), xytext=(0, 15 * sg), textcoords="offset points",
                        ha="center", va="center", fontsize=9)
    else:
        a5 = axes[2]
        f5 = R.bars(seen.loc[t - pd.Timedelta("6h"):], "5min")
        panel(a5, f5, [lines[0], lines[1]], "%m-%d %H:%M")
        a5.set_title("5m, last 6 hours before entry", fontsize=9)
    ad.legend(loc="upper left", fontsize=8)
    ah.legend(loc="upper left", fontsize=8)
    tail = " + 10 days after" if after else " (up to entry bar)"
    ad.set_title("Daily, 60 days before" + tail + ("" if after else "  (last candle = today so far)"), fontsize=9)
    wide = "7 days" if since == bar - pd.Timedelta("7D") else f"since {since:%m-%d} (to show H0)"
    ah.set_title(f"60m, {wide} before" + tail, fontsize=9)
    ret = f"{row.pull_ret_pct:.0f}%" if pd.notna(row.pull_ret_pct) else "-"
    fig.suptitle(f"{picture_gate.entry_label(sg, entry, row.p1, row.g1).replace('入る', 'OK')}   {name}  {row.side}  "
                 f"{t:%Y-%m-%d %H:%M} UTC  pull_bars={row.pull_bars}  pull_ret_pct={ret}", fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.9, 0.97))
    out = (DOC / "after" if after else DOC) / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def choose(df):
    used = set(pd.read_csv(R.OUT / "dride_pics.csv", comment="#").row)
    pool = df[(df.long_pull == 1) & (df.ok2x_p1_g1 == 1) & ~df.row.isin(used)]
    g = pool.groupby(pool.time_utc.dt.to_period("M"), sort=True)
    pick = g.head(1).head(24)
    extra = g.tail(1)
    extra = extra[~extra.row.isin(pick.row)].head(24 - len(pick))
    print("pool", len(pool), "months", g.ngroups, "first", len(pick), "added last", len(extra))
    return pd.concat([pick, extra]).sort_values("time_utc", kind="stable")


def main():
    m1 = R.load_m1()
    df = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#",
                     parse_dates=["time_utc", "time_jst", "pl_time_utc", "ride_off_time", "H0_time_utc"])
    pick = choose(df)
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, row in enumerate(pick.itertuples(index=False), 1):
        name = f"Q{n:02d}"
        draw(name, row, m1, False)
        draw(name, row, m1, True)
        pics.append(dict(picture=name + ".png", row=row.row))
    with open(R.OUT / "dride2_pics.csv", "w") as f:
        f.write("# long_pull=1, ok2x_p1_g1=1, not in dride_pics.csv; first such entry of each month, then (if < 24 "
                "months) last such entry of months, earliest first. row = 0-based data row of dride2_entries.csv\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("drawn", len(pics), pick.side.value_counts().to_dict())


if __name__ == "__main__":
    main()
