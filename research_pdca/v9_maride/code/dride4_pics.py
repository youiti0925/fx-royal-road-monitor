"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride4_legs.csv の絵。入り直しがある(入った回が 2 回以上の)回から、月ごとに最初の 1 回、足りない分は古い順に足して 24 枚。
結果が見える絵(後から見るための物)。損切りと利確の幅は scripts/picture_gate で確かめる(損切り / 利確)。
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

plt.rcParams["font.family"] = ["DejaVu Sans", "IPAGothic"]
DOC = R.ROOT / "docs/research/v9_maride/dride4"
H1 = pd.Timedelta("60min")


def draw(name, legs, g1, b):
    first = legs.iloc[0]
    sg = 1 if first.side == "BUY" else -1
    h = b[(b.index >= first.in_utc - pd.Timedelta("3D")) & (b.index < first.life_end_utc)]
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=90)
    P.candles(ax, h)
    n = np.arange(len(h))
    ax.plot(n, h.s20, color="orange", lw=1.3, label="SMA20 (60m)")
    ax.plot(n, h.s75, color="blue", lw=1.3, label="SMA75 (60m)")
    ax.axhline(g1, color="green", ls="--", lw=1.2, label=f"g1 {g1:.3f}")

    def xpos(t):   # t を含む 60 分足の番号
        return h.index.searchsorted(t, "right") - 1

    real = legs[legs.out_reason != "skipped_not2x"]
    for q in real.itertuples():
        xi, xo = xpos(q.in_utc - pd.Timedelta("1min")), xpos(q.out_utc)   # in_utc = 足が閉じた時刻
        ax.plot(xi, q.in_price, marker="^" if sg > 0 else "v", ms=12, color="magenta", mec="black", ls="none",
                zorder=6)
        ax.annotate(f"{q.leg_no}", (xi, q.in_price), xytext=(-9, 6 * sg), textcoords="offset points", fontsize=11,
                    color="magenta", ha="center", va="center", fontweight="bold")
        ax.plot(xo, q.out_price, marker="x", ms=10, mew=2.5, color="black", ls="none", zorder=7)
        lab = {"stop": "stop", "target": "target", "life_end": "end"}[q.out_reason]
        ax.annotate(f"{q.leg_no} {lab}", (xo, q.out_price), xytext=(5, -10 * sg), textcoords="offset points",
                    fontsize=9)
        ax.hlines(q.stop, xi, max(xo, xi + 2), color="red", lw=1.6, zorder=4)
        ax.annotate(f"{q.stop_pips:.0f} p", ((xi + max(xo, xi + 2)) / 2, q.stop), xytext=(0, -9 * sg),
                    textcoords="offset points", fontsize=8, color="red", ha="center", va="center")
    P.ticks(ax, h.index)
    ax.set_xticklabels([h.index[int(v)].strftime("%m-%d %H:%M") for v in ax.get_xticks()], fontsize=8)
    ax.legend(loc="best", fontsize=8)
    ax.set_title(f"{name}  {first.side}  {first.in_utc:%Y-%m-%d %H:%M} UTC  legs={len(real)}\n"
                 f"leg 1: {picture_gate.headline(sg, first.in_price, first.stop, g1)}", fontsize=11)
    fig.tight_layout()
    out = DOC / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def main():
    legs = pd.read_csv(R.OUT / "dride4_legs.csv", comment="#", parse_dates=["in_utc", "out_utc", "life_end_utc"])
    e = pd.read_csv(R.OUT / "dride2_entries.csv", comment="#")
    size = legs[legs.out_reason != "skipped_not2x"].groupby("campaign").size()
    pool = legs[(legs.leg_no == 1) & legs.campaign.isin(size[size >= 2].index)].sort_values(["in_utc", "campaign"])
    month = pool.in_utc.dt.to_period("M")
    pick = pool.groupby(month).head(1)
    extra = pool[~pool.campaign.isin(pick.campaign)].head(max(0, 24 - len(pick)))
    print("pool", len(pool), "months", month.nunique(), "added", len(extra))
    pick = pd.concat([pick, extra]).sort_values(["in_utc", "campaign"]).head(24)
    b, _ = M.frames(R.load_m1())
    DOC.mkdir(parents=True, exist_ok=True)
    pics = []
    for n, c in enumerate(pick.campaign, 1):
        name = f"L{n:02d}"
        draw(name, legs[legs.campaign == c], float(e.g1[c]), b)
        pics.append(dict(picture=name + ".png", campaign=c))
    with open(R.OUT / "dride4_pics.csv", "w") as f:
        f.write("# campaigns with >= 2 entered legs; first of each month, then earliest others, up to 24. campaign = "
                "0-based data row of dride2_entries.csv\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("drawn", len(pics))


if __name__ == "__main__":
    main()
