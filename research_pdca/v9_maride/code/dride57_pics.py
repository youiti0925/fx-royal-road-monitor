"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride26 の 139 回を in_utc 順に全部描く(後から見る絵。結果が見える)。4 時間足・60 分足・5 分足の 3 段。
  python -B research_pdca/v9_maride/code/dride57_pics.py [始め 終わり]"""
import sys
import time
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
import dride57_state as st  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = ROOT / "docs/research/v9_maride/dride57"
M = pd.Timedelta("1min")
WHY = dict(stop="損切り", target="利確", life_end="期限(10日)")


def panel(ax, f, dur, q, title, must_target):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in st.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.7, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    lo, hi = min(l.min(), q.in_price, q.stop_price), max(h.max(), q.in_price, q.stop_price)
    if must_target or abs(q.target_price - q.in_price) <= 1.5 * (hi - lo):
        lo, hi = min(lo, q.target_price), max(hi, q.target_price)
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.17)
    levels = [(q.in_price, "black", "-", f"{picture_gate.entry_label(sg, q.in_price, q.stop_price, q.target_price)} {q.in_price:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
              (q.target_price, "#008a2e", "--", f"利確 {q.target_price:.3f}")]
    last = -1
    for val, color, ls, text in sorted(levels, key=lambda v: v[0]):
        if not lo <= val <= hi:
            title += f"  ({text} は枠の外)"
            continue
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        last = max((val - lo) / (hi - lo), last + .08)
        ax.text(1.004, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)

    def pos(t):
        """時刻 -> 横の位置(足の中の割合まで)。枠の外は None。"""
        if not f.index[0] <= t < f.index[-1] + dur:
            return None
        i = f.index.searchsorted(t, side="right") - 1
        return i - .5 + min((t - f.index[i]) / dur, 1)

    i = pos(q.in_utc)
    ax.axvline(i, color="black", lw=.9, ls=":", zorder=4)
    ax.plot(i, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    j = pos(q.out_utc_base)
    if j is None:
        title += "  (出口はこの枠より後)"
    else:
        ax.plot(j, q.out_price_base, marker="X", ms=12, color="#c000c0", mec="white", ls="", zorder=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def window(f, q, before, last_utc, extra=0):
    """入る足の before 本前から、last_utc を含む足の extra 本後まで。"""
    i = f.index.searchsorted(q.in_utc, side="right") - 1
    j = f.index.searchsorted(last_utc, side="right") - 1
    return f.iloc[max(i - before, 0):j + 1 + extra]


def draw(q, bars):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    h4, h1, m5, sma = bars[sg]
    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .655, .81, .24])
    f = window(h4, q, 120, q.out_utc_base, 12)
    panel(ax, f, pd.Timedelta("4h"), q, f"4時間足 {s} 入る20日分前から出口の2日分後まで。青緑の線 = 20本平均", True)
    ax.plot(np.arange(len(f)), sma.loc[f.index], color="#008b8b", lw=1.5, zorder=2.5)
    lo, hi = ax.get_ylim()
    ax.set_ylim(min(lo, sma.loc[f.index].min()), max(hi, sma.loc[f.index].max()))
    ticks = list(range(0, len(f), max(len(f) // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%y-%m/%d}" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .35, .81, .255])
    i = h1.index.searchsorted(q.in_utc, side="right") - 1
    stop_at = min(q.out_utc_base, h1.index[min(i + 72, len(h1) - 1)])
    f = window(h1, q, 72, stop_at)
    panel(ax, f, pd.Timedelta("1h"), q, f"60分足 {s} 入る3日分前から出口まで(長い時は入った後3日分まで)", True)
    ticks = list(range(0, len(f), max(len(f) // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m/%d %H}時" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .045, .81, .255])
    i = m5.index.searchsorted(q.in_utc, side="right") - 1
    f = m5.iloc[max(i - 72, 0):i + 145]
    panel(ax, f, pd.Timedelta("5min"), q, f"5分足 {s} 入る6時間前から12時間後(時刻 UTC)", False)
    ticks = [k for k, t in enumerate(f.index) if t.minute == 0 and t.hour % 2 == 0]
    ax.set_xticks(ticks, [f"{f.index[k]:%H:%M}" for k in ticks], fontsize=9)

    held = q.base_min
    held = f"{held}分" if held < 120 else f"{held / 60:.1f}時間" if held < 48 * 60 else f"{held / 1440:.1f}日(暦)"
    pips = f"{q.base_real_pips:+.1f} pips"
    if q.entry_spread_added_pips:
        pips += f"(dride26の数え方 {q.base_pips_dride26:+.1f})"
    ok = picture_gate.check(sg, q.in_price, q.stop_price, q.target_price)[0]
    fig.text(.06, .975, f"{q.name}  {'買い' if sg > 0 else '売り'}({q.attempt}回目)  R {q.R_pips:.1f} pips   "
                        f"base: {pips}  理由 {WHY[q.reason_base]}  持った時間 {held}   4時間足の傾き {q.h4_sma20_slope_pips:+.1f} pips",
             fontsize=14)
    fig.text(.06, .948, picture_gate.headline(sg, q.in_price, q.stop_price, q.target_price)
             + f"  [実験・AIの仮定・売買未使用]  後から見る絵(結果が見える)。×印 = base の出口。入る {q.in_utc:%Y-%m-%d %H:%M} UTC",
             fontsize=11, color="black" if ok else "#d00000")
    path = DOC / f"{q.name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)


def main():
    t0 = time.time()
    DOC.mkdir(parents=True, exist_ok=True)
    s = pd.read_csv(st.TAB / "dride57_state.csv", comment="#", parse_dates=["in_utc"])
    d = st.trades().merge(s.drop(columns=["R_pips", "reason_base"]), on=st.KEY, validate="one_to_one")
    d = d.sort_values(["in_utc", "row", "attempt"]).reset_index(drop=True)
    assert len(d) == 139
    d.insert(0, "name", [f"S{i + 1:03d}" for i in range(len(d))])
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(d))
    m1 = st.load()
    bars = {}
    for sg, one in st.sides(m1).items():
        h4, h1, m5 = (one.resample(v).agg(st.AGG).dropna() for v in ("4h", "60min", "5min"))
        bars[sg] = (h4, h1, m5, h4.Close.rolling(20).mean())
    with open(st.WORK / "progress.log", "a", encoding="utf-8") as log:
        for i, q in enumerate(d.iloc[a:b].itertuples(index=False)):
            draw(q, bars)
            if (i + 1) % 10 == 0 or i + 1 == len(d.iloc[a:b]):
                print(f"pics: {a + i + 1}/{len(d)} {time.time() - t0:.1f}s", file=log, flush=True)
    with open(st.TAB / "dride57_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-ENTRY pictures (result visible). All 139 rows of dride26_exits.csv in in_utc order.\n")
        d[["name"] + st.KEY].to_csv(fh, index=False)
    short = sum(not picture_gate.check(1 if r.side == "BUY" else -1, r.in_price, r.stop_price, r.target_price)[0] for r in d.itertuples())
    files = list(DOC.glob("S*.png"))
    print("pictures", len(files), "max bytes", max(f.stat().st_size for f in files), "rr<2 (見送り)", short, f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
