"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 66 回の絵:損切りになった時点の絵(その先は隠す)。反対側から見る。
r66_after_fail.csv の入る時刻順に 3 つに 1 つ。読むのは損切りの時点で分かる列だけ。
損切りになった 1 分足は、始値から損切りの値段までだけを描く(その分の残りは先なので描かない)。
利確は決まっていないので「入る」とは書かない(picture_gate には利確の幅 0 として渡す)。
  python -B research_pdca/bb_playbook/code/r66_pics.py [開始 終了]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r30_pics import bars                                                    # noqa: E402
from r53_stops import load, TAB, ROOT, CUT                                   # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r66"
COLS = ["row", "N", "side", "attempt", "entry_utc", "entry_price", "stop_price", "fail_utc", "fail_price",
        "opp_side", "opp_stop", "opp_stop_pips", "minutes_entry_to_fail"]     # 損切りの時点で分かる列だけ
mi = pd.Timedelta(minutes=1)


def cut_at_fail(m, q, prefix, orig):
    """fail_utc までの 1 分足。最後の足は始値→損切りの値段(別の側の値段には始値の差を足す)。"""
    f = m.loc[q.t - pd.Timedelta(days=30):q.f, [prefix + c for c in ("Open", "High", "Low", "Close")]].copy()
    f.columns = list("ohlc")
    assert f.index[-1] == q.f
    o = f.o.iat[-1]
    c = q.fail_price + (o - m.at[q.f, orig + "Open"])
    f.iloc[-1] = [o, max(o, c), min(o, c), c]
    return f


def resample(f, minutes):
    ren = dict(o="bo", h="bh", l="bl", c="bc")
    return bars(f.rename(columns=ren), minutes).set_axis(list("ohlc"), axis=1)


def panel(ax, f, q, sg, title, bb=False):
    assert len(f) and f.index.max() <= q.f, ("future bar", q.row, q.N, f.index.max(), q.f)
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    ys = [f.l.min(), f.h.max(), q.entry_price, q.stop_price, q.opp_stop]
    if bb:
        ax.plot(x, f["mid"].values, color="#e08000", lw=1, zorder=1.5)
        for col in ("up", "dn"):
            ax.plot(x, f[col].values, color="#3060c0", lw=1, zorder=1.5)
        ys += [f.dn.min(), f.up.max()]
    lo, hi = np.nanmin(ys), np.nanmax(ys)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.22)
    # 利確が無いので利確の幅 0 として門に渡す → 必ず「見送り」の名前になる(損切りの側もここで確かめる)
    label = picture_gate.entry_label(sg, q.fail_price, q.opp_stop, q.fail_price)
    lines = ((q.entry_price, "#666666", "-", f"元の入り {q.entry_price:.3f}"),
             (q.stop_price, "#0050d0", "-", f"当たった損切り {q.stop_price:.3f}\n= 反対側 {label}"),
             (q.opp_stop, "#d00000", "--", f"反対側の損切り {q.opp_stop:.3f}"))
    for val, color, style, text in lines:
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, val, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    if not bb and f.index[0] <= q.t:                    # 元の入りの時刻
        ax.axvline(int((f.index < q.t).sum()) - .5, color="#666666", lw=1.1, ls=":", zorder=4)
    ax.plot(n - 1, q.fail_price, marker="^" if sg > 0 else "v", ms=10, color="#0050d0", mec="black", ls="", zorder=8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m = load().set_index("t")
    d = pd.read_csv(TAB / "r66_after_fail.csv", comment="#", usecols=COLS)
    d["t"], d["f"] = pd.to_datetime(d.entry_utc), pd.to_datetime(d.fail_utc)
    s = d.sort_values(["t", "row"], kind="stable").iloc[::3]
    assert (s.f < CUT).all()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(s))
    key = []
    for num, q in enumerate(s.itertuples(index=False), 1):
        name = f"K{num:02d}"
        key.append(dict(name=name, row=q.row, N=q.N, attempt=q.attempt, side=q.side, entry_utc=q.entry_utc))
        if not a <= num <= b:
            continue
        sg = 1 if q.opp_side == "buy" else -1
        opp, orig = ("Bid", "Ask") if sg > 0 else ("Ask", "Bid")
        h1 = resample(cut_at_fail(m, q, "Bid", orig), 60)
        mid, sd = h1.c.rolling(20).mean(), h1.c.rolling(20).std(ddof=0)
        h1["mid"], h1["up"], h1["dn"] = mid, mid + 2 * sd, mid - 2 * sd
        one = cut_at_fail(m, q, opp, orig)
        f5 = resample(one, 5)
        f5 = f5[f5.index >= (q.t - 180 * mi).floor("5min")]
        f1 = one[one.index > q.f - 60 * mi]
        fig = plt.figure(figsize=(16, 14), dpi=100)
        fig.text(.05, .983, f"{name}  反対側 {q.opp_side.upper()}({'買い' if sg > 0 else '売り'})  反対側の損切り "
                            f"{q.opp_stop_pips:.1f} pips   入りから損切りまで {q.minutes_entry_to_fail} 分", fontsize=15,
                 va="center")
        fig.text(.05, .960, "見送り(利確は未定。2 倍に届くか確かめていないので「入る」とは言わない)", fontsize=14,
                 va="center", color="#d00000")
        fig.text(.05, .937, f"実験 / 売買未使用   元の入り {q.side.upper()} {q.t:%Y-%m-%d %H:%M} UTC   絵は損切りに当たった "
                            f"{q.f:%m-%d %H:%M} まで(最後の足は損切りの値段で切ってある。先は描いていない)", fontsize=10,
                 va="center")
        boxes = ((.675, .235), (.37, .26), (.035, .29))
        axes = [fig.add_axes([.055, y, .93, ht]) for y, ht in boxes]
        panel(axes[0], h1.iloc[-96:], q, sg, "60分足 Bid + ボリンジャー(20, 2σ)", True)
        panel(axes[1], f5, q, sg, f"5分足 {opp}  元の入りの 3 時間前から(点線 = 元の入り)")
        panel(axes[2], f1, q, sg, f"1分足 {opp}  最後の 60 分")
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    with open(TAB / "r66_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures end at fail_utc (the stop hit). Every 3rd failed "
                 "entry (offset 0, entry_utc order) of r66_after_fail.csv.\n")
        pd.DataFrame(key).to_csv(fh, index=False)
    print("pics", len(s), "drawn", a, b, "pngs", len(list(DOC.glob("K*.png"))))


if __name__ == "__main__":
    main()
