"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride29_stops.csv を入った時刻順に並べて 4 件おきに 36 回(結果では選ばない)。上 60 分足、下 5 分足。合計は出さない。
  python -B research_pdca/v9_maride/code/dride29_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts")]
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402
from dride29_stops import ROOT, TAB, load  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = ROOT / "docs/research/v9_maride/dride29"
H = pd.Timedelta("1h")
WHY = {"stop": "損切り", "target": "利確", "life_end": "期限"}
STYLE = {"k2": ("X", "#ff00ff", "2倍の損切り版"), "orig": ("o", "#1f4fd8", "元の損切り版")}


def panel(ax, f, q, sg, width, title):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.7, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    levels = [(q.late_price, "black", "-", picture_gate.entry_label(sg, q.late_price, q.stop_price_k2, q.g1)),
              (q.g1, "#008a2e", "--", f"利確 {100 * sg * (q.g1 - q.late_price):.1f} p"),
              (q.stop_price_k2, "#d00000", "--", f"損切り(2倍) {q.stop_pips_k2:.1f} p"),
              (q.stop_price_orig, "grey", "--", f"損切り(元) {q.stop_pips_orig:.1f} p")]
    a = q.a60_pips / 100
    vals = [v[0] for v in levels] + [q.late_price - sg * a]
    lo, hi = min([l.min()] + vals), max([h.max()] + vals)
    pad = (hi - lo) * .08
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .02 - 1, n + 1)
    used = []
    for val, color, ls, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=ls, lw=1.3, zorder=2)
        y = (val - lo) / (hi - lo)
        while any(abs(y - u) < .065 for u in used):
            y += .005
        used.append(y)
        ax.text(1.005, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    end = f.index[-1] + width
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    xe = at(q.late_utc)
    ax.axvline(xe, color="black", ls=":", lw=1, zorder=2)
    ax.plot(xe, q.late_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8,
            label="入る" if picture_gate.check(sg, q.late_price, q.stop_price_k2, q.g1)[0] else "見送り(入らない)")
    # 入る所の左隣に、60 分足の平均の値幅の長さ
    bx, e = xe - max(n * .012, 1), max(n * .004, .35)
    y0, y1 = q.late_price, q.late_price - sg * a
    for xs, ys in (([bx, bx], [y0, y1]), ([bx - e, bx + e], [y0, y0]), ([bx - e, bx + e], [y1, y1])):
        ax.plot(xs, ys, color="#e07800", lw=2.2, zorder=9)
    ax.text(bx - e - n * .003, (y0 + y1) / 2, f"60分足の平均の値幅 {q.a60_pips:.1f} pips", color="#a05000", fontsize=10,
            ha="right" if xe > n * .25 else "left", va="center", zorder=10,
            bbox=dict(facecolor="white", edgecolor="#e07800", pad=1.5, alpha=.85))
    if xe <= n * .25:  # 左に場所がない時は右に書く
        ax.texts[-1].set_position((xe + n * .012, (y0 + y1) / 2))
    for k, (rule, (marker, color, label)) in enumerate(STYLE.items()):
        t, price, why = (getattr(q, f"{a_}_{rule}") for a_ in ("out_utc", "out_price", "reason"))
        text = f"{label}:{WHY[why]} {round(100 * sg * (price - q.late_price), 1) + 0.0:+.1f} pips"
        if f.index[0] <= t < end:
            ax.plot(at(t), price, marker=marker, ms=15 - 5 * k, color=color, mec="black", ls="", zorder=11 + k, label=text)
        else:
            ax.plot([], [], marker=marker, ms=9, color=color, mec="black", ls="", label=f"{text}(図の外 {t:%m-%d %H:%M})")
    ax.legend(loc="best", fontsize=9, framealpha=.85)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def draw(q, name, hour, five):
    sg = 1 if q.side == "BUY" else -1
    i = hour.index.searchsorted(q.late_utc.floor("60min"))
    last = hour.index.searchsorted(max(q.out_utc_k2, q.out_utc_orig).floor("60min"))
    f60 = hour.iloc[max(i - 72, 0):min(last, i + 240) + 1]
    f5 = five[(five.index >= (q.late_utc - 3 * H).floor("5min")) & (five.index < q.late_utc + 12 * H)]
    fig = plt.figure(figsize=(16, 11), dpi=100)
    side = "Bid" if sg > 0 else "Ask"
    panel(fig.add_axes([.055, .50, .82, .39]), f60, q, sg, H, "60分足(Bid)時刻は UTC")
    panel(fig.add_axes([.055, .045, .82, .39]), f5, q, sg, pd.Timedelta("5min"), "5分足(Bid)入る 3 時間前から 12 時間後まで")
    ok, risk, gain, rr = picture_gate.check(sg, q.late_price, q.stop_price_k2, q.g1)
    fig.text(.055, .972, f"{name}  {q.side}  損切り(60分平均の2倍){risk:.1f} pips / 利確まで {gain:.1f} pips / "
                         f"{rr:.2f} 倍", fontsize=15, va="center")
    fig.text(.055, .937, f"{picture_gate.headline(sg, q.late_price, q.stop_price_k2, q.g1)}   入る値段は "
                         f"{'Ask' if sg > 0 else 'Bid'}、降りる判定は {side}", fontsize=13 if not ok else 10,
             va="center", color="black" if ok else "#d00000")
    path = DOC / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        if path.stat().st_size <= 300_000:
            break
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
    assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
    return ok


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    t = pd.read_csv(TAB / "dride29_stops.csv", comment="#",
                    parse_dates=["time_utc", "late_utc", "out_utc_k2", "out_utc_orig"])
    p = t.sort_values(["late_utc", "row"]).iloc[::4].head(36).copy()
    p.insert(0, "name", [f"Y{i + 1:02d}" for i in range(len(p))])
    m1 = load().set_index("t")
    agg = {"BidOpen": "first", "BidHigh": "max", "BidLow": "min", "BidClose": "last"}
    bars = {r: m1.resample(r).agg(agg).dropna().set_axis(["Open", "High", "Low", "Close"], axis=1)
            for r in ("60min", "5min")}
    ng = sum(not draw(q, q.name, bars["60min"], bars["5min"]) for q in p.itertuples())
    p[["name", "row", "N", "side", "late_utc"]].to_csv(TAB / "dride29_key.csv", index=False)
    got = list(DOC.glob("Y*.png"))
    print("pictures", len(got), "miokuri", ng, "max bytes", max(f.stat().st_size for f in got))


if __name__ == "__main__":
    main()
