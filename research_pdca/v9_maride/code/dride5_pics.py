"""別ルートの実験。王道の検証ではない。門は通っていない。観測専用 / READY通知不可 / 売買未使用。
dride5_exits.csv の絵。long_pull=1 で 2R まで行ったのに損切りか期限で終わった回(戻された回)を、月ごとに最初の 1 回、
足りない分は古い順に足して 24 枚。それでも足りなければ利確に届いた回で埋める。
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
DOC = R.ROOT / "docs/research/v9_maride/dride5"
COL = ["black", "#d62728", "#ff7f0e", "#1f77b4", "#9467bd", "#8c564b"]


def draw(name, q, b):
    sg = 1 if q.side == "BUY" else -1
    rr = abs(q.entry - q.p4)
    end = min(q.x0_out_utc + pd.Timedelta("1D"), q.life_end_utc)
    h = b[(b.index >= q.in_utc - pd.Timedelta("2D")) & (b.index < end)]
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=90)
    P.candles(ax, h)
    n = np.arange(len(h))
    ax.plot(n, h.s20, color="orange", lw=1.3, label="SMA20 (60m)")
    xe = h.index.searchsorted(q.in_utc - pd.Timedelta("1min"), "right") - 1   # in_utc = 足が閉じた時刻
    lines = [(q.entry, "black", "-", "entry"), (q.p4, "red", "-", f"stop {q.R_pips:.0f} p"),
             (q.g1, "green", "--", "g1"), (q.entry + sg * rr, "grey", ":", "+1R"),
             (q.entry + sg * 2 * rr, "grey", ":", "+2R")]
    for y, c, ls, lab in lines:
        ax.axhline(y, color=c, ls=ls, lw=1.1)
        ax.annotate(f"{lab} {y:.3f}", (1.005, y), xycoords=("axes fraction", "data"), color=c, fontsize=8,
                    va="center", annotation_clip=False)
    ax.plot(xe, q.entry, marker="^" if sg > 0 else "v", ms=12, color="magenta", mec="black", ls="none", zorder=6)
    same = {}
    for k in range(6):
        t, y, why = q[f"x{k}_out_utc"], q[f"x{k}_out_price"], q[f"x{k}_reason"]
        x = h.index.searchsorted(t, "right") - 1
        ax.plot(x, y, marker="x", ms=18 - 2.2 * k, mew=2.6, color=COL[k], ls="none", zorder=7 + k,
                label=f"X{k} {why}")
        same.setdefault((x, round(y, 3)), []).append(k)
    for i, ((x, y), ks) in enumerate(sorted(same.items())):
        ax.annotate(",".join(f"X{k}" for k in ks), (x, y), xytext=(6, (12, -16, 24, -28)[i % 4]),
                    textcoords="offset points", fontsize=9, fontweight="bold", color=COL[ks[0]], zorder=20)
    P.ticks(ax, h.index)
    ax.set_xticklabels([h.index[int(v)].strftime("%m-%d %H:%M") for v in ax.get_xticks()], fontsize=8)
    ax.legend(loc="best", fontsize=8)
    ax.set_title(f"{name}  {q.side}  {q.in_utc:%Y-%m-%d %H:%M} UTC\n"
                 f"{picture_gate.headline(sg, q.entry, q.p4, q.g1)}", fontsize=11)
    fig.tight_layout(rect=(0, 0, 0.93, 1))
    out = DOC / f"{name}.png"
    fig.savefig(out)
    plt.close(fig)
    if out.stat().st_size >= 300_000:
        from PIL import Image
        Image.open(out).convert("P", palette=Image.ADAPTIVE).save(out, optimize=True)
    assert out.stat().st_size < 300_000, out


def choose(pool, n):
    head = pool.groupby(pool.in_utc.dt.to_period("M")).head(1)
    return pd.concat([head, pool[~pool.row.isin(head.row)]]).head(n)


def main():
    t = pd.read_csv(R.OUT / "dride5_exits.csv", comment="#",
                    parse_dates=["in_utc", "life_end_utc"] + [f"x{k}_out_utc" for k in range(6)])
    t = t[t.long_pull == 1].sort_values(["in_utc", "row"])
    pick = choose(t[(t.mfe_R >= 2) & t.x0_reason.isin(["stop", "life_end"])], 24)
    give = len(pick)
    if give < 24:
        pick = pd.concat([pick, choose(t[t.x0_reason == "target"], 24 - give)])
    pick = pick.sort_values(["in_utc", "row"])
    b, _ = M.frames(R.load_m1())
    DOC.mkdir(parents=True, exist_ok=True)
    pics = []
    for n, (_, q) in enumerate(pick.iterrows(), 1):
        name = f"E{n:02d}"
        draw(name, q, b)
        pics.append(dict(picture=name + ".png", row=q.row))
    with open(R.OUT / "dride5_pics.csv", "w") as f:
        f.write("# give-back rows (long_pull=1, mfe_R>=2, X0 stop/life_end): first of each month, then earliest "
                "others; filled with X0 target rows if under 24. row = 0-based data row of dride2_entries.csv\n")
        pd.DataFrame(pics).to_csv(f, index=False)
    print("drawn", len(pics), "give-back drawn", give)


if __name__ == "__main__":
    main()
