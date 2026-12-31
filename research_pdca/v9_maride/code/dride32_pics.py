"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride32_path.csv のうち 60 分足の SMA20 の側と傾きが両方プラスの場面を、入った時刻順に 3 つおきに描く(勝ち負けで選ばない)。
上から 4 時間足・60 分足・1 分足(Bid)。合計は出さない。
  python3 -B research_pdca/v9_maride/code/dride32_pics.py"""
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
from dride32_path import load  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride32"
M = pd.Timedelta("1min")
WHY = {"stop": "損切り", "target": "利確", "life_end": "期限", "ma60": "60分SMA割れ"}


def panel(ax, f, q, sg, width, title, zoom=False):
    n, x = len(f), np.arange(len(f))
    o, h, l, c, s = (f[k].to_numpy() for k in ("Open", "High", "Low", "Close", "sma"))
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    ax.plot(x, s, color="#e09000", lw=1.3, zorder=4, label="SMA20")
    entry = picture_gate.entry_label(sg, q.late_price, q.stop_price_orig, q.g1)
    r = sg * q.stop_pips_orig / 100
    levels = [(q.late_price, "black", "-", "入る", f"{entry} {q.late_price:.3f}"),
              (q.g1, "#008a2e", "--", "利確", f"利確 {100 * sg * (q.g1 - q.late_price):.1f} pips"),
              (q.stop_price_orig, "#d00000", "--", "損切り", f"損切り {q.stop_pips_orig:.1f} pips"),
              (q.late_price + r, "#7030a0", ":", "+1R", f"+1R {q.stop_pips_orig:.1f}"),
              (q.late_price + 2 * r, "#7030a0", ":", "+2R", f"+2R {2 * q.stop_pips_orig:.1f}")]
    vals = [] if zoom else [v[0] for v in levels]
    lo, hi = min([l.min()] + vals), max([h.max()] + vals)
    pad = (hi - lo) * (.1 if zoom else .08)
    lo, hi = lo - pad, hi + pad
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1)
    edge = {True: [], False: []}  # 図の外の線は端に文字だけ
    for val, color, ls, name, text in levels:
        if zoom and not lo <= val <= hi:
            edge[val > hi].append(f"{name}まで {abs(val - q.late_price) * 100:.1f} p")
            continue
        ax.axhline(val, color=color, ls=ls, lw=1.3, zorder=2)
        ax.text(1.005, (val - lo) / (hi - lo), text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    for up, names in edge.items():
        if names:
            ax.text(.5, .97 if up else .03, " / ".join(names) + (" ↑" if up else " ↓"), fontsize=11, ha="center",
                    va="top" if up else "bottom", transform=ax.transAxes, bbox=dict(facecolor="white", pad=2))
    at = lambda t: max(f.index.searchsorted(t, side="right") - 1, 0)
    xe = at(q.late_utc)
    ax.axvline(xe, color="black", ls=":", lw=1.1, zorder=2)
    ax.plot(xe, q.late_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8, label=entry)

    def mark(t, price, marker, color, text):
        if f.index[0] <= t < f.index[-1] + width:
            ax.plot(at(t), price, marker=marker, ms=12, color=color, mec="black", ls="", zorder=9, label=text)
        else:
            ax.plot([], [], marker=marker, color=color, ls="", label=f"{text}(図の外 {t:%m-%d %H:%M})")

    if pd.notna(q.mfe_utc):
        mark(q.mfe_utc, q.late_price + sg * q.mfe_pips / 100, "*", "#ffd000", "一番伸びた所")
    if q.hit_stop:
        mark(q.end_utc, q.stop_price_orig, "X", "#d00000", "損切りに当たる")
    else:
        mark(q.end_utc, q.ma60_exit_price if q.ma60_exit_kind == "life_end" else q.end_price, "X", "#1f4fd8", "期限")
    if q.ma60_exit_kind == "ma60":
        mark(q.ma60_exit_utc - M, q.ma60_exit_price, "D", "#00b0b0", "60分SMA割れで出る")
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
            j = b.index.searchsorted(q.end_utc.floor(rule), side="right")
            f = b.iloc[max(i - before, 0):min(j, i + after + 1)]
        panel(fig.add_axes([.05, bottom, .83, .38 if rule == "1min" else .19]), f, q, sg, width, title, zoom=rule == "1min")
    ok, risk, gain, rr = picture_gate.check(sg, q.late_price, q.stop_price_orig, q.g1)
    t1, t2 = (("届かず" if pd.isna(v) else f"{v:.1f} 時間") for v in (q.t_1R_hours, q.t_2R_hours))
    pips = 100 * sg * (q.out_price_orig - q.late_price)
    last = f"{WHY[q.reason_orig]} {pips:+.1f} pips"
    swing = f"{WHY[q.ma60_exit_kind]} {100 * sg * (q.ma60_exit_fill - q.late_price):+.1f} pips"
    fig.text(.05, .977, f"{q.name}  {q.side}  損切り {risk:.1f} pips / 利確 {gain:.1f} pips / {rr:.2f} 倍  "
                        f"一番の伸び {q.mfe_R:.2f}R  1R まで {t1} / 2R まで {t2}", fontsize=15)
    fig.text(.05, .960, f"結果(利確あり):{last}   / 1R の後 60分SMA で降りる形:{swing}", fontsize=12)
    fig.text(.05, .945, picture_gate.headline(sg, q.late_price, q.stop_price_orig, q.g1),
             fontsize=11 if ok else 13, color="black" if ok else "#d00000")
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
    t = pd.read_csv(TAB / "dride32_path.csv", comment="#", parse_dates=["late_utc", "end_utc", "mfe_utc", "ma60_exit_utc"])
    src = pd.read_csv(TAB / "dride29_stops.csv", comment="#")
    t = t.merge(src[["row", "N", "stop_price_orig", "out_price_orig", "reason_orig"]], on=["row", "N"], validate="1:1")
    p = t[(t.ma60_side_pips > 0) & (t.ma60_slope_pips > 0)].sort_values(["late_utc", "row", "N"]).iloc[::3].copy()
    p.insert(0, "name", [f"P{i + 1:02d}" for i in range(len(p))])
    m1 = load()
    p["end_price"] = m1.BidClose.reindex(p.end_utc).to_numpy()
    m1 = m1[["BidOpen", "BidHigh", "BidLow", "BidClose"]].set_axis(["Open", "High", "Low", "Close"], axis=1)
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
    bars = {r: (m1 if r == "1min" else m1.resample(r).agg(agg).dropna()).copy() for r in ("4h", "60min", "1min")}
    for b in bars.values():
        b["sma"] = b.Close.rolling(20).mean()
    for q in p.itertuples(index=False):
        draw(q, bars)
    p[["name", "row", "N", "side", "late_utc"]].to_csv(TAB / "dride32_key.csv", index=False)
    print("pictures", len(p), len(list(DOC.glob("P*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("P*.png")))


if __name__ == "__main__":
    main()
