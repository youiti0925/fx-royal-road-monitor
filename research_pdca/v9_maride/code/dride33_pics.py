"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
まだ結果の絵を見ていない場面のうち、入って 6 時間後に損切りに届いていない物を全部、6 時間後までだけ描く。
その先は描かない。結果・出口は書かない。上から 4 時間足・60 分足・1 分足(Bid)。合計は出さない。
  python3 -B research_pdca/v9_maride/code/dride33_pics.py"""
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
DOC = ROOT / "docs/research/v9_maride/dride33"
M = pd.Timedelta("1min")
SEEN = ("dride29_key.csv", "dride30_key.csv", "dride32_key.csv")  # dride28 の key はない


def panel(ax, f, q, sg, width, title, zoom=False):
    n, x = len(f), np.arange(len(f))
    o, h, l, c, s = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close", "sma"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    ax.plot(x, s, color="#e09000", lw=1.3, zorder=4, label="SMA20")
    entry = picture_gate.entry_label(sg, q.late_price, q.stop_price_orig, q.g1)
    levels = [(q.late_price, "black", "-", f"{entry} {q.late_price:.3f}"),
              (q.g1, "#008a2e", "--", f"利確 {100 * sg * (q.g1 - q.late_price):.1f} pips"),
              (q.stop_price_orig, "#d00000", "--", f"損切り {q.stop_pips_orig:.1f} pips")]
    vals = [] if zoom else [v[0] for v in levels]
    lo, hi = min([l.min()] + vals), max([h.max()] + vals)
    pad = (hi - lo) * (.1 if zoom else .08)
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1)
    for k, (val, color, ls, text) in enumerate(levels):
        if zoom and k and not lo <= val <= hi:  # 図の外の利確・損切りは端に文字だけ
            up = val > hi
            name = "利確" if k == 1 else "損切り"
            ax.text(.5, .97 if up else .03, f"{name}まで {abs(val - q.late_price) * 100:.1f} p {'↑' if up else '↓'}",
                    color=color, fontsize=11, ha="center", va="top" if up else "bottom", transform=ax.transAxes,
                    bbox=dict(facecolor="white", edgecolor=color, pad=2))
            continue
        ax.axhline(val, color=color, ls=ls, lw=1.3, zorder=2)
        ax.text(1.005, (val - lo) / (hi - lo), text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    xe = at(q.late_utc)
    ax.axvline(xe, color="black", ls=":", lw=1.1, zorder=2)
    ax.plot(xe, q.late_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8, label=entry)
    ax.legend(loc="best", fontsize=9, framealpha=.8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def draw(q, bars):
    sg = 1 if q.side == "BUY" else -1
    cut = q.late_utc + pd.Timedelta("6h")
    fig = plt.figure(figsize=(16, 13), dpi=100)
    for rule, width, before, bottom, title in (
            ("4h", 240 * M, 60, .735, "4時間足(Bid)時刻は UTC"),
            ("60min", 60 * M, 72, .465, "60分足(Bid)"),
            ("1min", M, None, .035, "1分足(Bid)入る 90 分前から 6 時間後まで")):
        b = bars[rule]
        f = b[b.index + width <= cut]  # 6 時間後までに出来上がった足だけ
        if before is None:
            f = f[f.index >= q.late_utc - 90 * M]
        else:
            f = f.iloc[max(f.index.searchsorted(q.late_utc.floor(rule)) - before, 0):]
        assert f.index[-1] + width <= cut
        panel(fig.add_axes([.05, bottom, .83, .38 if rule == "1min" else .19]), f, q, sg, width, title, zoom=rule == "1min")
        ax = fig.axes[-1]
        one_r = q.late_price + sg * q.stop_pips_orig / 100
        lo, hi = ax.get_ylim()
        if lo <= one_r <= hi:
            ax.axhline(one_r, color="#606060", ls=":", lw=1.3, zorder=2)
            ax.text(.005, (one_r - lo) / (hi - lo), "+1R", color="#404040", fontsize=10, va="bottom",
                    transform=ax.transAxes)
        else:
            ax.text(.02, .97 if one_r > hi else .03, f"+1R は図の外 {'↑' if one_r > hi else '↓'}", color="#404040",
                    fontsize=10, va="top" if one_r > hi else "bottom", transform=ax.transAxes)
    ok, risk, gain, rr = picture_gate.check(sg, q.late_price, q.stop_price_orig, q.g1)
    fig.text(.05, .975, f"{q.name}  {q.side}  損切り {risk:.1f} pips / 利確 {gain:.1f} pips / {rr:.2f} 倍  "
                        f"入って 6 時間の時点", fontsize=15)
    fig.text(.05, .953, picture_gate.headline(sg, q.late_price, q.stop_price_orig, q.g1),
             fontsize=11 if ok else 14, color="black" if ok else "#d00000")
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
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["late_utc"])
    h = pd.read_csv(TAB / "dride33_horizon.csv", comment="#")[["row", "N", "alive_6"]]
    seen = set()
    for f in SEEN:
        k = pd.read_csv(TAB / f, comment="#")
        seen |= set(zip(k.row, k.N))
    t = t.merge(h, on=["row", "N"], validate="1:1")
    p = t[(t.alive_6 == 1) & np.array([(r, n) not in seen for r, n in zip(t.row, t.N)])].sort_values(["late_utc", "row"]).copy()
    p.insert(0, "name", [f"H{i + 1:02d}" for i in range(len(p))])
    m1 = load()[["BidOpen", "BidHigh", "BidLow", "BidClose"]].set_axis(["Open", "High", "Low", "Close"], axis=1)
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {r: (m1 if r == "1min" else m1.resample(r).agg(agg).dropna()).copy() for r in ("4h", "60min", "1min")}
    for b in bars.values():
        b["sma"] = b.Close.rolling(20).mean()
    for q in p.itertuples(index=False):
        draw(q, bars)
    p[["name", "row", "N", "side", "late_utc"]].to_csv(TAB / "dride33_key.csv", index=False)
    print("seen", len(seen), "rows", len(p), "pictures", len(list(DOC.glob("H*.png"))),
          "max bytes", max(f.stat().st_size for f in DOC.glob("H*.png")),
          "dup late/side", int(p.duplicated(["late_utc", "side"]).sum()))


if __name__ == "__main__":
    main()
