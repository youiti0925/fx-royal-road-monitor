"""別ルートの実験。王道の検証ではない。門は通っていない。
turn_entries.csv の way=hl かつ ok2x_b の回(半年 2022-09-01〜2023-02-28)から、時刻順に等間隔で 24(選ばない)を描く。
T??.png = 入る足まで。after/T??.png = 入った後 4 時間まで(利確・損切りに届いた所。作った人は開かない)。
1分足の ○ = 安値 L1 と切り上げた安値 L2(売りは高値と切り下げ)、横の短い線 = 越えた戻り高値 H。
利確が損切りの 2 倍に足りるかは scripts/picture_gate で確かめる。
対応表 tables/turn_pics.csv の row = turn_entries.csv の行番号(見出しを除き 0 から数える)。
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ma_ride as R  # noqa: E402
import ride_pics as P  # noqa: E402
import picture_gate  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride/turn"


def draw(name, row, m1, b5, after):
    t, sg = row.time, 1 if row.side == "BUY" else -1
    entry, stop, target = float(row.entry), float(row.stop), float(row.target_b)
    ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
    i = m1.index.get_loc(t)
    j = m1.index.searchsorted(t + pd.Timedelta("240min"), "right") - 1 if after else i
    seen = m1.iloc[:j + 1]
    f5 = R.bars(seen.loc[t - pd.Timedelta("7D"):], "5min").join(b5[["s20", "s75"]])
    if seen.index[-1].minute % 5 != 4:  # まだ閉じていない5分足の平均は描かない
        f5.loc[f5.index[-1], ["s20", "s75"]] = np.nan
    f5 = f5.loc[t - pd.Timedelta("360min"):]
    f1 = seen.iloc[max(0, i - 89):]
    closed = b5.index.searchsorted(f1.index.floor("5min")) - 1
    fig, (a5, a1) = plt.subplots(2, 1, figsize=(12, 8.4), dpi=90)
    for ax, d in ((a5, f5), (a1, f1)):
        P.candles(ax, d)
        x = np.arange(len(d))
        if ax is a5:
            ax.plot(x, d.s20, color="orange", lw=1.4, label="SMA20 (5m)")
            ax.plot(x, d.s75, color="blue", lw=1.4, label="SMA75 (5m)")
            xe = d.index.searchsorted(t.floor("5min"))
        else:
            ax.plot(x, b5.s20.to_numpy()[closed], color="orange", lw=1.4, drawstyle="steps-post")
            ax.plot(x, b5.s75.to_numpy()[closed], color="blue", lw=1.4, drawstyle="steps-post")
            xe = d.index.get_loc(t)
        ax.axhline(stop, color="red", ls=":", lw=1.3)
        ax.axhline(target, color="green", ls=":", lw=1.3)
        ax.plot(xe, entry, marker="^" if sg > 0 else "v", ms=11, color="magenta", mec="black", ls="none", zorder=5)
        ax.axhline(entry, color="magenta", lw=0.6, alpha=0.6)
        if ax is a1:
            lo = min(d.BidLow.min(), stop, target)
            hi = max(d.BidHigh.max(), stop, target)
            pad = (hi - lo) * 0.06
            ax.set_ylim(lo - pad, hi + pad)
            xl1, xh, xl2 = (d.index.get_loc(pd.Timestamp(v)) for v in (row.l1_time, row.h_time, row.l2_time))
            l1_price = m1.loc[pd.Timestamp(row.l1_time), "BidLow" if sg > 0 else "BidHigh"]
            for xx, yy, lab in ((xl1, l1_price, "L1"), (xl2, float(row.l2_price), "L2")):
                if sg < 0:
                    lab = lab.replace("L", "H")
                ax.plot(xx, yy, marker="o", ms=10, mfc="none", mec="black", mew=1.6, ls="none", zorder=6)
                ax.annotate(lab, (xx, yy), fontsize=8, ha="center", xytext=(0, -15 if sg > 0 else 9),
                            textcoords="offset points")
            hp = float(row.h_price)
            ax.hlines(hp, xh - 0.6, xe + 0.6, color="black", lw=1.5, zorder=4)
            ax.annotate("break level", (xh - 0.6, hp), fontsize=8, ha="right", va="center", xytext=(-3, 0),
                        textcoords="offset points")
        lo, hi = ax.get_ylim()
        step, last = (hi - lo) * 0.065, None
        for y, s, c in sorted(((stop, "STOP", "red"), (target, "TARGET b", "green"), (entry, "ENTRY", "magenta"))):
            ylab = y if last is None else max(y, last + step)
            last = ylab
            ax.annotate(f"{s} {y:.3f}", (1.005, ylab), xycoords=("axes fraction", "data"), fontsize=8, color=c,
                        va="center", annotation_clip=False)
        P.ticks(ax, d.index)
    a5.legend(loc="upper left", fontsize=8)
    a5.set_title("5m, last 6 hours" + (" + 4 hours after" if after else ""), fontsize=9)
    a1.set_title("1m, last 90 minutes" + (" + 4 hours after" if after else "") +
                 "  (orange/blue = last closed 5m SMA20/75)", fontsize=9)
    if after:
        P.mark_after(a5, a1, f5, f1, m1.iloc[i + 1:j + 1], b5, t, sg, stop, target)
    head = "" if ok else "SKIP(<2x) "
    fig.suptitle(f"{head}{name}  {row.side}  stop {risk} pips / target {gain} pips = {rr:.1f}x   "
                 f"{t:%Y-%m-%d %H:%M} UTC", fontsize=12)
    fig.tight_layout(rect=(0, 0, 0.93, 0.96))
    out = (DOC / "after" if after else DOC) / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    assert out.stat().st_size < 300_000, out


def main():
    m1 = R.load_m1()
    b5, _ = R.frames(m1)
    df = pd.read_csv(R.OUT / "turn_entries.csv", parse_dates=["time"])
    pool = df[(df.way == "hl") & (df.ok2x_b == 1) & (df.time >= "2022-09-01") & (df.time < "2023-03-01")]
    pick = pool.iloc[np.linspace(0, len(pool) - 1, 24).round().astype(int)]
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (idx, row) in enumerate(pick.iterrows(), 1):
        name = f"T{n:02d}"
        draw(name, row, m1, b5, False)
        draw(name, row, m1, b5, True)
        pics.append(dict(picture=name + ".png", row=idx))
    with open(R.OUT / "turn_pics.csv", "w") as f:
        f.write("# row = turn_entries.csv の行番号(見出しを除き 0 から数える)\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("pool", len(pool), "drawn", len(pics))
    cols = ["side", "risk_pips", "gain_b_pips", "rr_b", "entry_from_edge_pips", "entry_from_sma20_pips", "wait_min"]
    out = pick[cols].copy()
    s = np.where(pick.side == "BUY", 1, -1)
    out["over_H"] = (100 * s * (pick.entry - pick.h_price.astype(float))).round(1)
    out.insert(0, "pic", [p["picture"][:3] for p in pics])
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
