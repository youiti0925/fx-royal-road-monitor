"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv の stop_pips_orig >= 30 かつ rr_orig >= 2 を全部(勝ち負けで選ばない)、元の損切り版だけ描く。
上から 4 時間足・60 分足・1 分足(Bid)。合計は出さない。
  python -B research_pdca/v9_maride/code/dride30_pics.py"""
import glob
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride30"
M = pd.Timedelta("1min")
WHY = {"stop": "損切り", "target": "利確", "life_end": "期限"}
END = pd.Timestamp("2024-02-01")


def load():
    parts = []
    for f in sorted(glob.glob(str(ROOT / "data/ohlc/fxcm_m1/USDJPY_m1_202[234]*.csv.gz"))):
        d = pd.read_csv(f, usecols=["DateTime", "BidOpen", "BidHigh", "BidLow", "BidClose"])
        d["t"] = pd.to_datetime(d.pop("DateTime"), format="%m/%d/%Y %H:%M:%S.%f")
        parts.append(d[d.t < END])
    d = pd.concat(parts).drop_duplicates("t").set_index("t").sort_index()
    return d.set_axis(["Open", "High", "Low", "Close"], axis=1)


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
    text = f"出る:{WHY[q.reason_orig]}"
    if f.index[0] <= q.out_utc_orig < f.index[-1] + width:
        ax.plot(at(q.out_utc_orig), q.out_price_orig, marker="X", ms=12, color="#1f4fd8", mec="black", ls="",
                zorder=9, label=text)
    else:
        ax.plot([], [], marker="X", color="#1f4fd8", ls="", label=f"{text}(図の外 {q.out_utc_orig:%m-%d %H:%M})")
    ax.legend(loc="best", fontsize=9, framealpha=.8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def draw(q, bars):
    sg = 1 if q.side == "BUY" else -1
    fig = plt.figure(figsize=(16, 13), dpi=100)
    for rule, width, before, after, bottom, title in (
            ("4h", 240 * M, 60, 60, .735, "4時間足(Bid)時刻は UTC"),
            ("60min", 60 * M, 72, 120, .465, "60分足(Bid)"),
            ("1min", M, None, None, .035, "1分足(Bid)入る 90 分前から 180 分後まで")):
        b = bars[rule]
        if before is None:
            f = b[(b.index >= q.late_utc - 90 * M) & (b.index <= q.late_utc + 180 * M)]
        else:
            i = b.index.searchsorted(q.late_utc.floor(rule))
            j = b.index.searchsorted(q.out_utc_orig.floor(rule), side="right")
            f = b.iloc[max(i - before, 0):min(j, i + after + 1)]
        panel(fig.add_axes([.05, bottom, .83, .38 if rule == "1min" else .19]), f, q, sg, width, title, zoom=rule == "1min")
    ok, risk, gain, rr = picture_gate.check(sg, q.late_price, q.stop_price_orig, q.g1)
    pips = 100 * sg * (q.out_price_orig - q.late_price)
    hours = (q.out_utc_orig - q.late_utc) / pd.Timedelta("1h")
    fig.text(.05, .975, f"{q.name}  {q.side}  損切り {risk:.1f} pips / 利確 {gain:.1f} pips / {rr:.2f} 倍  結果:"
                        f"{WHY[q.reason_orig]} {pips:+.1f} pips  入ってから出るまで {hours:.1f} 時間", fontsize=15)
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
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#", parse_dates=["late_utc", "out_utc_orig"])
    p = t[(t.stop_pips_orig >= 30) & (t.rr_orig >= 2)].sort_values(["late_utc", "row"]).copy()
    p.insert(0, "name", [f"Z{i + 1:02d}" for i in range(len(p))])
    m1 = load()
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {r: (m1 if r == "1min" else m1.resample(r).agg(agg).dropna()).copy() for r in ("4h", "60min", "1min")}
    for b in bars.values():
        b["sma"] = b.Close.rolling(20).mean()
    for q in p.itertuples(index=False):
        draw(q, bars)
    p[["name", "row", "N", "side", "late_utc", "reason_orig"]].to_csv(TAB / "dride30_key.csv", index=False)
    print("rows", len(p), "pictures", len(list(DOC.glob("Z*.png"))),
          "max bytes", max(f.stat().st_size for f in DOC.glob("Z*.png")))


if __name__ == "__main__":
    main()
