"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
h1_entries.csv の way=hl かつ ok2x_b(同じ時刻・向きの重なりは除く)から、時刻順に等間隔で 24(選ばない)を描く。
h1/R??.png = 入る足まで。h1/after/R??.png = 入った後 3 日まで(作った人は開かない)。
上 = 60分足 10 日分(240 本)と 20本・75本平均。下 = 5分足 12 時間分(60分の平均は段々の線)。
○ = L1 と切り上げた L2(売りは H1・H2)、黒線 = 越えた戻り高値(安値)。
対応表 tables/h1_pics.csv の row = h1_entries.csv の行番号(見出しを除き 0 から数える)。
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

DOC = R.ROOT / "docs/research/v9_maride/h1"
AFTER = pd.Timedelta("3D")


def draw(name, row, x, m1, after):
    sg = 1 if row.side == "BUY" else -1
    entry, stop, target = float(row.entry), float(row.stop), float(row.target_b)
    ok, risk, gain, rr = picture_gate.check(sg, entry, stop, target)
    t = row.time  # 入った5分足の始まり
    t5 = x.t
    i = t5.get_loc(t)
    j = t5.searchsorted(t + AFTER, "right") - 1 if after else i
    seen = m1[m1.index < t5[j] + pd.Timedelta("5min")]
    # 上: 60分足。今の1時間は見えた所までで作り、平均は閉じた足だけ
    h = R.bars(seen.loc[t - pd.Timedelta("30D"):], "60min").join(x.b60[["s20", "s75"]])
    if seen.index[-1].minute != 59:
        h.loc[h.index[-1], ["s20", "s75"]] = np.nan
    xe60 = h.index.get_loc(t.floor("60min"))
    h = h.iloc[max(0, xe60 - 239):]
    xe60 = h.index.get_loc(t.floor("60min"))
    f = x.m5.iloc[max(0, i - 143):j + 1]
    xe = f.index.get_loc(t)
    k = x.i5[t5.get_indexer(f.index)]

    fig, (a60, a5) = plt.subplots(2, 1, figsize=(13, 9), dpi=85)
    for ax, d, xx in ((a60, h, xe60), (a5, f, xe)):
        P.candles(ax, d)
        if ax is a60:
            n = np.arange(len(d))
            ax.plot(n, d.s20, color="orange", lw=1.4, label="SMA20 (60m)")
            ax.plot(n, d.s75, color="blue", lw=1.4, label="SMA75 (60m)")
        else:
            n = np.arange(len(d))
            ax.plot(n, x.s20[k], color="orange", lw=1.4, drawstyle="steps-post")
            ax.plot(n, x.s75[k], color="blue", lw=1.4, drawstyle="steps-post")
        ax.axhline(stop, color="red", ls=":", lw=1.3)
        ax.axhline(target, color="green", ls=":", lw=1.3)
        ax.axhline(entry, color="magenta", lw=0.6, alpha=0.6)
        ax.plot(xx, entry, marker="^" if sg > 0 else "v", ms=10, color="magenta", mec="black", ls="none", zorder=5)
        lo = min(d.BidLow.min(), stop, target)
        hi = max(d.BidHigh.max(), stop, target)
        pad = (hi - lo) * 0.06
        ax.set_ylim(lo - pad, hi + pad)
        if ax is a5:
            xl1, xh, xl2 = (d.index.get_loc(pd.Timestamp(v)) for v in (row.l1_time, row.h_time, row.l2_time))
            for xp, yp, lab in ((xl1, float(row.l1_price), "1"), (xl2, float(row.l2_price), "2")):
                ax.plot(xp, yp, marker="o", ms=10, mfc="none", mec="black", mew=1.6, ls="none", zorder=6)
                ax.annotate(("L" if sg > 0 else "H") + lab, (xp, yp), fontsize=8, ha="center",
                            xytext=(0, -15 if sg > 0 else 9), textcoords="offset points")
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
        if after:
            ax.axvline(xx + 0.5, color="gray", lw=1, ls="--")
        P.ticks(ax, d.index)
    a60.legend(loc="upper left", fontsize=8)
    a60.set_title("60m, last 10 days" + (" + 3 days after" if after else ""), fontsize=9)
    a5.set_title("5m, last 12 hours" + (" + 3 days after" if after else "") +
                 "  (orange/blue = last closed 60m SMA20/75)", fontsize=9)
    head = "" if ok else "SKIP(<2x) "
    fig.suptitle(f"{head}{name}  {row.side}  stop {risk} pips / target {gain} pips = {rr:.1f}x   "
                 f"{row.entry_close_time:%Y-%m-%d %H:%M} UTC", fontsize=12)
    fig.tight_layout(rect=(0, 0, 0.92, 0.96))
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
    df = pd.read_csv(R.OUT / "h1_entries.csv", parse_dates=["time", "entry_close_time"])
    pool = df[(df.way == "hl") & (df.ok2x_b == 1) & (df.dup == 0)]
    pick = pool.iloc[np.linspace(0, len(pool) - 1, 24).round().astype(int)]
    (DOC / "after").mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (idx, row) in enumerate(pick.iterrows(), 1):
        name = f"R{n:02d}"
        draw(name, row, x, m1, False)
        draw(name, row, x, m1, True)
        pics.append(dict(picture=name + ".png", row=idx))
    with open(R.OUT / "h1_pics.csv", "w") as f:
        f.write("# row = h1_entries.csv の行番号(見出しを除き 0 から数える)\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("pool", len(pool), "drawn", len(pics))
    out = pick[["side", "risk_pips", "gain_b_pips", "rr_b", "step_pips", "wait_min", "entry_from_edge_pips",
                "nth_pull", "flow_still_at_entry"]].copy()
    s = np.where(pick.side == "BUY", 1, -1)
    out["over_H"] = (100 * s * (pick.entry - pick.h_price.astype(float))).round(1)
    out.insert(0, "pic", [p["picture"][:3] for p in pics])
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
