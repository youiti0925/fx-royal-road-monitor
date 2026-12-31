"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35_entries.csv の入り(attempt>=1)を entry_utc 順に並べ、3 行に 1 行を描く。上から 60 分足(Bid)・5 分足・1 分足
(5 分足と 1 分足は BUY=Bid / SELL=Ask)。合計は出さない。
  python3 -B research_pdca/v9_maride/code/dride35_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402
from dride33_horizon import load  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride35"
M = pd.Timedelta("1min")
REASON = {"stop": "損切り", "target": "利確", "life_end": "期限・データ終わり"}


def panel(ax, f, width, q, sg, title, sma=False, box=None):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    if sma:
        ax.plot(x, f.sma.to_numpy(), color="#e09000", lw=1.3, zorder=4, label="SMA20")
    entry = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    levels = [(q.entry_price, "black", "-", f"{entry} {q.entry_price:.3f}"),
              (q.target, "#008a2e", "--", f"利確 {q.target:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")]
    lo = min(l.min(), *(v[0] for v in levels))
    hi = max(h.max(), *(v[0] for v in levels))
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1)
    for val, color, ls, text in levels:
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, (val - lo) / (hi - lo), text, color=color, fontsize=9, va="center", transform=ax.transAxes)
    # 足の番号: その時刻を含む足
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    if box is not None:  # 抜かれる 12 本の高値(安値)
        level, first, sig = box
        a, b = at(first), at(sig)
        ax.axvspan(a - .5, b - .5, color="#f0e0a0", alpha=.45, zorder=0)
        ax.hlines(level, a - .5, b + .5, colors="#8030a0", lw=2, zorder=5,
                  label=f"直前12本の{'高値' if sg > 0 else '安値'} {level:.3f}")
    # 入りは「足が終わった時刻」なので、直前の足(合図の足)の上に置く
    xe = at(q.entry_utc - M)
    ax.plot(xe, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8, label=entry)
    if f.index[0] <= q.out_utc < f.index[-1] + width:
        ax.plot(at(q.out_utc), q.out_price, marker="X", ms=11, color="#ff00c0", mec="black", ls="", zorder=9,
                label=f"出口({REASON[q.reason]}){q.out_utc:%m-%d %H:%M}")
    else:
        ax.text(.99, .02, "出口はこの図の外", fontsize=9, ha="right", transform=ax.transAxes)
    ax.legend(loc="best", fontsize=8, framealpha=.8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def draw(q, bars):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    h1, five, one = bars["Bid", "60min"], bars[s, "5min"], bars[s, "1min"]
    sig = q.entry_utc - 5 * M
    i = five.index.get_loc(sig)
    prev = five.iloc[i - 12:i]
    box = (prev.High.max() if sg > 0 else prev.Low.min(), prev.index[0], sig)
    fig = plt.figure(figsize=(16, 14), dpi=100)

    a = h1.index.searchsorted((q.entry_utc - pd.Timedelta("5D")).floor("60min"))
    # 週末を挟んでも 5 日前ぶんが見えるように、最低 80 本
    a = min(a, max(h1.index.searchsorted(q.entry_utc) - 80, 0))
    f = h1.iloc[a:h1.index.searchsorted(q.out_utc, side="right")]
    panel(fig.add_axes([.05, .69, .83, .225]), f, 60 * M, q, sg,
          "60分足(Bid)約5日前から出口の足まで(時刻は UTC)", sma=True)

    end = min(q.entry_utc + pd.Timedelta("6h"), q.out_utc + 15 * M)
    f = five[(five.index >= q.entry_utc - pd.Timedelta("3h")) & (five.index <= end)]
    if prev.index[0] < f.index[0]:
        f = five[(five.index >= prev.index[0]) & (five.index <= end)]
    panel(fig.add_axes([.05, .375, .83, .26]), f, 5 * M, q, sg,
          f"5分足({s})入る3時間前から、6時間後か出口まで。黄色=直前12本", box=box)

    f = one[(one.index >= q.entry_utc - 60 * M) & (one.index <= q.entry_utc + 120 * M)]
    panel(fig.add_axes([.05, .045, .83, .275]), f, M, q, sg, f"1分足({s})入る60分前から120分後まで")

    ok, risk, gain, rr = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)
    res = 100 * sg * (q.out_price - q.entry_price)
    fig.text(.05, .975, f"{q.name}  {q.side}  {int(q.attempt)}回目  損切り {q.stop_pips:.1f} pips / 利確 {q.target_pips:.1f} pips / "
                        f"{q.rr:.2f} 倍  待ち {int(q.wait_min)} 分  結果 {res:+.1f} pips({REASON[q.reason]})", fontsize=14)
    fig.text(.05, .949, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target) + "  [実験・AIの仮定・売買未使用]",
             fontsize=11 if ok else 15, color="black" if ok else "#d00000")
    path = DOC / f"{q.name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TAB / "dride35_entries.csv", comment="#", parse_dates=["late_utc", "entry_utc", "out_utc"])
    p = t[t.attempt >= 1].sort_values(["entry_utc", "row", "N", "attempt"]).iloc[::3].copy()
    p.insert(0, "name", [f"M{i + 1:02d}" for i in range(len(p))])
    m1 = load()
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {}
    for s in ("Bid", "Ask"):
        one = m1[[s + k for k in agg]].set_axis(list(agg), axis=1)
        bars[s, "1min"] = one
        for r in ("5min", "60min"):
            bars[s, r] = one.resample(r).agg(agg).dropna()
    bars["Bid", "60min"]["sma"] = bars["Bid", "60min"].Close.rolling(20).mean()
    for q in p.itertuples(index=False):
        draw(q, bars)
    p[["name", "row", "N", "attempt", "side", "entry_utc", "reason"]].to_csv(TAB / "dride35_key.csv", index=False)
    files = list(DOC.glob("M*.png"))
    print("pictures", len(files), "rows", len(p), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
