"""別ルートの実験。王道の検証ではない。門は通っていない。
ride_entries.csv から 24 回を時刻順に等間隔で取り(半年、ok2x_b だけ、選ばない)、絵を描く。
M??.png = 入る足まで。after/M??.png = 入った後 4 時間まで(降りる a の ×、損切り・利確 b に届いた所)。
利確が損切りの 2 倍に足りるかは scripts/picture_gate で確かめる(損切りの幅と利確の幅を題に出す)。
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
import picture_gate  # noqa: E402

DOC = R.ROOT / "docs/research/v9_maride"


def candles(ax, d):
    x = np.arange(len(d))
    up = d.BidClose >= d.BidOpen
    col = np.where(up, "#2a9d8f", "#555555")
    ax.vlines(x, d.BidLow, d.BidHigh, color=col, lw=0.8)
    ax.bar(x, (d.BidClose - d.BidOpen).abs().clip(lower=0.002), bottom=d[["BidOpen", "BidClose"]].min(axis=1),
           color=col, width=0.7)


def ticks(ax, idx):
    pos = np.linspace(0, len(idx) - 1, 7).astype(int)
    ax.set_xticks(pos)
    ax.set_xticklabels([idx[p].strftime("%H:%M") for p in pos], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False)
    ax.grid(alpha=0.25)


def draw(name, row, m1, b5, after):
    t, sg = row.time, 1 if row.side == "BUY" else -1
    entry, stop = float(row.entry), float(row.stop)
    target = float(row.target_b)
    ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
    i = m1.index.get_loc(t)
    j = m1.index.searchsorted(t + pd.Timedelta("240min"), "right") - 1 if after else i
    seen = m1.iloc[:j + 1]
    # 5分足: 入る足まで(後の絵は入った後 4 時間まで)。最後の足は途中までの値で作る
    f5 = R.bars(seen.loc[t - pd.Timedelta("7D"):], "5min")
    f5 = f5.join(b5[["s20", "s75"]])
    f5.loc[f5.index[-1], ["s20", "s75"]] = np.nan if seen.index[-1].minute % 5 != 4 else f5.iloc[-1][["s20", "s75"]]
    f5 = f5.loc[t - pd.Timedelta("360min"):]
    f1 = seen.iloc[max(0, i - 89):]
    closed = b5.index.searchsorted(f1.index.floor("5min")) - 1
    fig, (a5, a1) = plt.subplots(2, 1, figsize=(12, 8.4), dpi=90)
    for ax, d in ((a5, f5), (a1, f1)):
        candles(ax, d)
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
        if ax is a1:  # 1分足は値段の動きが見える幅にする(遠い 75 本平均は枠の外でよい)
            lo = min(d.BidLow.min(), stop, target)
            hi = max(d.BidHigh.max(), stop, target)
            pad = (hi - lo) * 0.06
            ax.set_ylim(lo - pad, hi + pad)
        # 右の字は重ならないように上下へ離す
        lo, hi = ax.get_ylim()
        step, last = (hi - lo) * 0.065, None
        for y, s, c in sorted(((stop, "STOP", "red"), (target, "TARGET b", "green"), (entry, "ENTRY", "magenta"))):
            ylab = y if last is None else max(y, last + step)
            last = ylab
            ax.annotate(f"{s} {y:.3f}", (1.005, ylab), xycoords=("axes fraction", "data"), fontsize=8, color=c,
                        va="center", annotation_clip=False)
        ticks(ax, d.index)
    a5.legend(loc="upper left", fontsize=8)
    a5.set_title("5m, last 6 hours" + (" + 4 hours after" if after else ""), fontsize=9)
    a1.set_title("1m, last 90 minutes" + (" + 4 hours after" if after else "") +
                 "  (orange/blue = last closed 5m SMA20/75)", fontsize=9)
    if after:
        mark_after(a5, a1, f5, f1, m1.iloc[i + 1:j + 1], b5, t, sg, stop, target)
    head = "" if ok else "SKIP(<2x) "
    fig.suptitle(f"{head}{name}  {row.side}  stop {risk} pips / target {gain} pips = {rr:.1f}x   "
                 f"{t:%Y-%m-%d %H:%M} UTC", fontsize=12)
    fig.tight_layout(rect=(0, 0, 0.93, 0.96))
    out = DOC / ("after" if after else "") / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    assert out.stat().st_size < 300_000, out


def mark_after(a5, a1, f5, f1, later, b5, t, sg, stop, target):
    """印だけ。数は出さない。"""
    def put(when, y, marker, color, label):
        for ax, d in ((a5, f5), (a1, f1)):
            x = d.index.searchsorted(when.floor("5min") if ax is a5 else when)
            ax.plot(x, y, marker=marker, color=color, ms=12, mew=2.5, ls="none", zorder=6)
            ax.annotate(label, (x, y), fontsize=8, color=color, xytext=(4, 6), textcoords="offset points")

    on_side = False
    for k, c in b5.loc[t.floor("5min"):later.index[-1].floor("5min")].iterrows() if len(later) else []:
        end = k + pd.Timedelta("5min")
        if end - pd.Timedelta("1min") > later.index[-1]:
            break
        if sg * (c.BidClose - c.s20) > 0:
            on_side = True
        elif on_side:
            put(end - pd.Timedelta("1min"), c.BidClose, "x", "black", "exit a")
            break
    low = later.BidLow if sg > 0 else -later.AskHigh
    high = later.BidHigh if sg > 0 else -later.AskLow
    hs = later.index[low <= sg * stop]
    ht = later.index[high >= sg * target]
    if len(hs):
        put(hs[0], stop, "o", "red", "stop touched")
    if len(ht):
        put(ht[0], target, "*", "green", "target touched")


def main():
    m1 = R.load_m1()
    b5, _ = R.frames(m1)
    df = pd.read_csv(R.OUT / "ride_entries.csv", parse_dates=["time"])
    pool = df[(df.time >= "2022-09-01") & (df.time < "2023-03-01") & (df.ok2x_b == 1)]
    pick = pool.iloc[np.linspace(0, len(pool) - 1, 24).round().astype(int)]
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (idx, row) in enumerate(pick.iterrows(), 1):
        name = f"M{n:02d}"
        draw(name, row, m1, b5, False)
        draw(name, row, m1, b5, True)
        pics.append(dict(picture=name + ".png", row=idx + 1))  # row = 見出しを除く何行目か(1 始まり)
    pd.DataFrame(pics).to_csv(R.OUT / "ride_pics.csv", index=False)
    print("pool", len(pool), "drawn", len(pics))


if __name__ == "__main__":
    main()
