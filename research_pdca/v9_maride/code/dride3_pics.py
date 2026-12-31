"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride3_entries.csv の unique=1 かつ ok2x_q1_g1 から、月ごとに最初の 1 回(24 に足りない時は古い月から順に月の最後の
1 回を足す)。ほかの選び方はしない。
dride3/R??.png = 入る足まで(損切り q1・q3 と利確 g1)。dride3/after/ = 入った後 10 日まで(2024-02-01 より前)。
利確が損切りの 2 倍に足りるかは scripts/picture_gate で確かめる(題の上の文は q1 と g1)。
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride2_pics as Q  # noqa: E402
import ma_dride as M  # noqa: E402
import ma_ride as R  # noqa: E402
import picture_gate  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/dride3"
H1 = pd.Timedelta("60min")


def mark(ax, x, y, lab, marker, color, off, size=10):
    ax.plot(x, y, marker=marker, ms=size, mfc="none" if marker == "o" else color, mec="black", mew=1.6,
            ls="none", zorder=6)
    ax.annotate(lab, (x, y), xytext=(0, off), textcoords="offset points", ha="center", va="center", fontsize=9,
                fontweight="bold", zorder=7, bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))


def draw(name, row, m1, after):
    sg = 1 if row.side == "BUY" else -1
    entry, t, t1 = float(row.entry), row.entry_time_utc, row.s1_time_utc
    seen = m1[m1.index < (t + pd.Timedelta("10D") if after else t)]   # t = 入る足が閉じる時刻
    b, d = M.frames(seen)
    bar, bar1, today = t - H1, t1 - H1, M.day_of(pd.DatetimeIndex([t]))[0]
    if not after:
        d.loc[d.index >= today, "s20"] = np.nan                      # 形成中の日には平均を引かない
    dd = d.iloc[max(0, d.index.searchsorted(today) - 60):]
    h = b[b.index >= bar - pd.Timedelta("7D")]
    lines = [(entry, "ENTRY", "magenta", "-"),
             (row.q1, f"q1 {row.q1_pips:.1f}p", "#c92a2a", "--"),
             (row.q3, f"q3 {row.q3_pips:.1f}p", "#c92a2a", ":"),
             (row.g1, f"g1 {row.g1_pips:.1f}p", "green", "--")]
    n_ax = 2 if after else 3
    fig, axes = plt.subplots(n_ax, 1, figsize=(13, 9.5 if after else 13), dpi=80)
    ad, ah = axes[0], axes[1]
    mk = "^" if sg > 0 else "v"

    Q.panel(ad, dd, lines, "%y-%m-%d")
    ad.plot(np.arange(len(dd)), dd.s20, color="orange", lw=1.4, label="SMA20")
    xd = dd.index.get_loc(today) if today in dd.index else len(dd) - 1
    ad.plot(xd, entry, marker=mk, ms=9, color="magenta", mec="black", ls="none", zorder=5)

    Q.panel(ah, h, lines, "%m-%d %H:%M")
    n = np.arange(len(h))
    ah.plot(n, h.s20, color="orange", lw=1.4, label="SMA20")
    ah.plot(n, h.s75, color="blue", lw=1.4, label="SMA75")
    x1, xe = h.index.get_loc(bar1), h.index.get_loc(bar)
    after_s1 = h.iloc[x1 + 1:xe + 1]
    lowc, highc = ("BidLow", "BidHigh") if sg > 0 else ("AskHigh", "BidLow")
    low_t = after_s1[lowc].idxmin() if sg > 0 else after_s1[lowc].idxmax()
    before_low = after_s1.iloc[:-1][lowc]
    k_t = before_low.idxmin() if sg > 0 else before_low.idxmax()     # 押しの端を決めた足まで
    first = h.iloc[x1:h.index.get_loc(k_t) + 1][highc]
    push_t = first.idxmax() if sg > 0 else first.idxmin()
    assert abs(first[push_t] - row.push_high) < 0.0006 and abs(after_s1[lowc][low_t] - row.retest_low) < 0.0006
    xp = h.index.get_loc(push_t)
    ah.hlines(row.push_high, xp, xe, color="black", lw=1.1, zorder=4)
    ah.plot(x1, float(row.s1_close), marker="D", ms=8, color="yellow", mec="black", mew=1.6, ls="none", zorder=6)
    ah.annotate("S1", (x1, float(row.s1_close)), xytext=(-14, 0), textcoords="offset points", ha="right",
                va="center", fontsize=9, fontweight="bold", zorder=7,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    mark(ah, h.index.get_loc(low_t), row.retest_low, "retest low" if sg > 0 else "retest high", "o", "black", -15 * sg)
    mark(ah, xp, row.push_high, "push high" if sg > 0 else "push low", "o", "black", 15 * sg)
    ah.plot(xe, entry, marker=mk, ms=11, color="magenta", mec="black", ls="none", zorder=8)
    ah.annotate("ENTRY", (xe, entry), xytext=(14, 14 * sg), textcoords="offset points", color="magenta",
                fontsize=9, fontweight="bold", va="center", zorder=8)

    if after:
        ad.axvline(xd, color="black", lw=1, ls="--")
        ah.axvline(xe, color="black", lw=1, ls="--")
    else:
        a5 = axes[2]
        f5 = R.bars(seen.loc[t - pd.Timedelta("6h"):], "5min")
        Q.panel(a5, f5, [lines[0], lines[1]], "%m-%d %H:%M")
        a5.set_title("5m, last 6 hours before entry", fontsize=9)
    ad.legend(loc="upper left", fontsize=8)
    ah.legend(loc="upper left", fontsize=8)
    tail = " + 10 days after" if after else " (up to entry bar)"
    ad.set_title("Daily, 60 days before" + tail + ("" if after else "  (last candle = today so far)"), fontsize=9)
    ah.set_title("60m, 7 days before" + tail, fontsize=9)
    ret = f"{row.retest_depth_pct:.0f}%" if pd.notna(row.retest_depth_pct) else "-"
    fig.suptitle(f"{picture_gate.entry_label(sg, entry, row.q1, row.g1).replace('入る', 'OK')}   {name}  {row.side}  "
                 f"{t:%Y-%m-%d %H:%M} UTC  hours_from_s1={int(row.hours_from_s1)}  retest_depth_pct={ret}",
                 fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.9, 0.97))
    out = (DOC / "after" if after else DOC) / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def choose(df):
    pool = df[(df.unique == 1) & (df.ok2x_q1_g1 == 1)].sort_values("entry_time_utc", kind="stable")
    g = pool.groupby(pool.entry_time_utc.dt.to_period("M"), sort=True)
    pick = g.head(1).head(24)
    extra = g.tail(1)
    extra = extra[~extra.row.isin(pick.row)].head(24 - len(pick))
    print("pool", len(pool), "months", g.ngroups, "first", len(pick), "added last", len(extra))
    return pd.concat([pick, extra]).sort_values("entry_time_utc", kind="stable")


def main():
    m1 = R.load_m1()
    df = pd.read_csv(R.OUT / "dride3_entries.csv", comment="#", parse_dates=["s1_time_utc", "entry_time_utc"])
    pick = choose(df)
    b, _ = M.frames(m1)
    pick = pick.assign(s1_close=[b.BidClose[t - H1] for t in pick.s1_time_utc])
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, row in enumerate(pick.itertuples(index=False), 1):
        name = f"R{n:02d}"
        draw(name, row, m1, False)
        draw(name, row, m1, True)
        pics.append(dict(picture=name + ".png", row=row.row))
    with open(R.OUT / "dride3_pics.csv", "w") as f:
        f.write("# unique=1 and ok2x_q1_g1=1; first such entry of each month, then (if < 24 months) last such entry "
                "of months, earliest first. row = 0-based data row of dride2_entries.csv / dride3_entries.csv\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("drawn", len(pics), pick.side.value_counts().to_dict())


if __name__ == "__main__":
    main()
