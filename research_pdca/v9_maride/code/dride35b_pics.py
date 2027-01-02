"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride35_key.csv の 84 件を描き直す(結果つき)。絵の中身は dride35_pics.py と同じで、縦の幅だけ変える:
縦 = 描いた足 + 入る + 損切り + (その段に出口の印があれば)出口。利確が外なら線を引かず「利確まで N pips」と書く。
見出しと倍率の判定(picture_gate)は dride35_pics.draw のもの。合計は出さない。
  python3 -B research_pdca/v9_maride/code/dride35b_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dride35_pics as d  # noqa: E402  (scripts/ を sys.path に足し、picture_gate も読む)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402

DOC = d.ROOT / "docs/research/v9_maride/dride35b"


def panel(ax, f, width, q, sg, title, sma=False, box=None):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    if sma:
        ax.plot(x, f.sma.to_numpy(), color="#e09000", lw=1.3, zorder=4, label="SMA20")
    entry = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    shows_exit = f.index[0] <= q.out_utc < f.index[-1] + width
    base = [l.min(), h.max(), q.entry_price, q.stop_price] + ([q.out_price] if shows_exit else [])
    lo, hi = min(base), max(base)
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1)
    levels = [(q.entry_price, "black", "-", f"{entry} {q.entry_price:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")]
    if lo <= q.target <= hi:
        levels.append((q.target, "#008a2e", "--", f"利確 {q.target:.3f}"))
    else:
        up = q.target > hi
        # 注記の箱が足に重ならないように、その側を少し空ける
        lo, hi = (lo, hi + (hi - lo) * .12) if up else (lo - (hi - lo) * .12, hi)
        ax.set_ylim(lo, hi)
        ax.text(.008 if up else .992, .95 if up else .08,
                f"利確まで {q.target_pips:.1f} pips {'↑' if up else '↓'}(利確 {q.target:.3f} は図の外)",
                color="#008a2e", fontsize=10, ha="left" if up else "right", va="top" if up else "bottom",
                transform=ax.transAxes, zorder=10, bbox=dict(fc="white", ec="#008a2e", alpha=.9))
    for val, color, ls, text in levels:
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, (val - lo) / (hi - lo), text, color=color, fontsize=9, va="center", transform=ax.transAxes)
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    if box is not None:
        level, first, sig = box
        a, b = at(first), at(sig)
        ax.axvspan(a - .5, b - .5, color="#f0e0a0", alpha=.45, zorder=0)
        ax.hlines(level, a - .5, b + .5, colors="#8030a0", lw=2, zorder=5,
                  label=f"直前12本の{'高値' if sg > 0 else '安値'} {level:.3f}")
    ax.plot(at(q.entry_utc - d.M), q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black",
            ls="", zorder=8, label=entry)
    if shows_exit:
        ax.plot(at(q.out_utc), q.out_price, marker="X", ms=11, color="#ff00c0", mec="black", ls="", zorder=9,
                label=f"出口({d.REASON[q.reason]}){q.out_utc:%m-%d %H:%M}")
    else:
        ax.text(.99, .012, "出口はこの図の外", fontsize=9, ha="right", transform=ax.transAxes)
    ax.legend(loc="best", fontsize=8, framealpha=.8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    d.DOC, d.panel = DOC, panel
    t = pd.read_csv(d.TAB / "dride35_entries.csv", comment="#", parse_dates=["late_utc", "entry_utc", "out_utc"])
    k = pd.read_csv(d.TAB / "dride35_key.csv", usecols=["name", "row", "N", "attempt"])
    p = k.merge(t, on=["row", "N", "attempt"], how="left", validate="one_to_one")
    assert len(p) == len(k) and p.entry_utc.notna().all()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = d.load()
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {}
    for s in ("Bid", "Ask"):
        one = m1[[s + key for key in agg]].set_axis(list(agg), axis=1)
        bars[s, "1min"] = one
        for r in ("5min", "60min"):
            bars[s, r] = one.resample(r).agg(agg).dropna()
    bars["Bid", "60min"]["sma"] = bars["Bid", "60min"].Close.rolling(20).mean()
    for q in p.iloc[a:b].itertuples(index=False):
        d.draw(q, bars)
    files = list(DOC.glob("M*.png"))
    print("pictures", len(files), "rows", len(p), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
