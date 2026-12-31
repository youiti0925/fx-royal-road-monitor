"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride59 の 139 回を in_utc 順に 6 つおき(1, 7, 13, … 番目)に 24 回。5 分足と 60 分足。後から見る絵(結果が見える)。
  python -B research_pdca/v9_maride/code/dride59_pics.py [始め 終わり]"""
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
from matplotlib.lines import Line2D  # noqa: E402
from PIL import Image  # noqa: E402

import picture_gate  # noqa: E402
import dride59_exits as ex  # noqa: E402

st = ex.st
plt.rcParams["font.family"] = "IPAGothic"
DOC = ROOT / "docs/research/v9_maride/dride59"
M = ex.M
STYLE = {"X0": ("X", "#202020", 21, "X0 元のまま"), "E60": ("s", "#ff8c00", 13, "E60 60分内の5分終値が逆0.5R"),
         "E60R": ("o", "#0090d0", 9, "E60R 降りて入り直し(小さい△=入り直し)"), "F60": ("D", "#8030a0", 6, "F60 60分動かず")}
WHY = {"stop": "損切り", "target": "利確", "life_end": "期限", "cut": "早く降りる", "no_move": "動かず", "half_stop": "半分の損切り"}


def word(r):
    return ("降りて入り直し→" + WHY[r[4:]]) if r.startswith("cut+") else WHY[r]


def panel(ax, f, dur, q, res, title):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in st.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.7, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    e, stop, tgt = q.in_price, q.stop_price, q.target_price
    R = abs(e - stop)
    pts = [res[v]["price"] for v in STYLE if f.index[0] <= res[v]["at"] < f.index[-1] + dur]
    lo, hi = min([l.min(), e, stop] + pts), max([h.max(), e, stop] + pts)
    if abs(tgt - e) <= 1.5 * (hi - lo):
        lo, hi = min(lo, tgt), max(hi, tgt)
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.17)
    levels = [(e, "black", "-", 1.2, f"{picture_gate.entry_label(sg, e, stop, tgt)} {e:.3f}"),
              (stop, "#d00000", "--", 1.2, f"損切り {stop:.3f}"),
              (tgt, "#008a2e", "--", 1.2, f"利確 {tgt:.3f}"),
              (e - sg * .5 * R, "#c06000", ":", 1.3, "逆 0.5R"),
              (e + sg * .5 * R, "#508050", ":", 1.3, "向き 0.5R")]
    last = -1
    for val, color, ls, lw, text in sorted(levels, key=lambda v: v[0]):
        if not lo <= val <= hi:
            title += f"  ({text} は枠の外)"
            continue
        ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
        last = max((val - lo) / (hi - lo), last + .065)
        ax.text(1.004, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)

    def pos(t):
        if not f.index[0] <= t < f.index[-1] + dur:
            return None
        i = f.index.searchsorted(t, side="right") - 1
        return i - .5 + min((t - f.index[i]) / dur, 1)

    i = pos(q.in_utc)
    ax.axvline(i, color="black", lw=.9, ls=":", zorder=4)
    ax.plot(i, e, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    out = []
    for k, (v, (marker, color, ms, _)) in enumerate(STYLE.items()):
        j = pos(res[v]["at"] + M)
        if j is None:
            out.append(v)
        else:
            ax.plot(j, res[v]["price"], marker=marker, ms=ms, color=color, mec="white", ls="", zorder=9 + k)
    r = res["E60R"]
    if r["n_re"]:
        j = pos(ex_T[r["re_i"]] + M)
        if j is not None:
            ax.plot(j, r["re_price"], marker="^" if sg > 0 else "v", ms=9, color="#0090d0", mec="black", ls="", zorder=14)
    if out:
        title += f"  (出口が枠の外: {'・'.join(out)})"
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


ex_T = None


def draw(q, D, bars):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    res = ex.trade(q, D)
    m5, h1 = bars[sg]
    end = max(res[v]["at"] for v in STYLE)
    i = m5.index.searchsorted(q.in_utc, side="right") - 1
    j = m5.index.searchsorted(min(end + pd.Timedelta("2h"), q.in_utc + pd.Timedelta("12h")), side="right")
    five = m5.iloc[max(i - 36, 0):max(j, i + 25)]
    i = h1.index.searchsorted(q.in_utc, side="right") - 1
    hour = h1.iloc[max(i - 48, 0):max(h1.index.searchsorted(end, side="right") + 1, i + 13)]

    fig = plt.figure(figsize=(15, 11.5), dpi=90)
    ax = fig.add_axes([.06, .445, .81, .39])
    panel(ax, five, pd.Timedelta("5min"), q, res, f"5分足 {s} 入る3時間前から(時刻 UTC)")
    step = max(len(five) // 12, 1)
    ax.set_xticks(range(0, len(five), step), [f"{t:%H:%M}" for t in five.index[::step]], fontsize=9)
    ax = fig.add_axes([.06, .05, .81, .34])
    panel(ax, hour, pd.Timedelta("1h"), q, res, f"60分足 {s} 入る2日分前から出口まで")
    step = max(len(hour) // 10, 1)
    ax.set_xticks(range(0, len(hour), step), [f"{t:%m/%d %H}時" for t in hour.index[::step]], fontsize=8)

    ok = picture_gate.check(sg, q.in_price, q.stop_price, q.target_price)[0]
    fig.text(.06, .972, f"{q.name}  {'買い' if sg > 0 else '売り'}({q.attempt}回目)  R {abs(q.in_price - q.stop_price) / ex.PIP:.1f} pips"
                        f"   入る {q.in_utc:%Y-%m-%d %H:%M} UTC", fontsize=15)
    a = "   ".join(f"{v} {res[v]['pips']:+.1f}({word(res[v]['reason'])})" for v in ("X0", "E60", "E60R", "F60"))
    b = "   ".join(f"{v} {res[v]['pips']:+.1f}({word(res[v]['reason'])})" for v in ("E30", "E120", "E60T"))
    fig.text(.06, .942, a, fontsize=12)
    fig.text(.06, .918, "印なし: " + b, fontsize=11, color="#404040")
    fig.text(.06, .893, picture_gate.headline(sg, q.in_price, q.stop_price, q.target_price)
             + "  [実験・AIの仮定・売買未使用]  後から見る絵(結果が見える)。pips は差を引いた後",
             fontsize=11, color="black" if ok else "#d00000")
    fig.legend(handles=[Line2D([], [], marker=m, color=c, ls="", ms=9, label=t) for m, c, _, t in STYLE.values()],
               loc="upper left", bbox_to_anchor=(.055, .885), ncol=4, fontsize=10, frameon=False)
    path = DOC / f"{q.name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)


def main():
    global ex_T
    DOC.mkdir(parents=True, exist_ok=True)
    d = ex.trades().sort_values(["in_utc", "row", "attempt"]).iloc[::6].reset_index(drop=True)
    assert len(d) == 24
    d.insert(0, "name", [f"Q{i + 1:02d}" for i in range(len(d))])
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(d))
    D = ex.Data()
    ex_T = D.T
    bars = {sg: tuple(one.resample(v).agg(st.AGG).dropna() for v in ("5min", "60min")) for sg, one in st.sides(D.m1).items()}
    for q in d.iloc[a:b].itertuples(index=False):
        draw(q, D, bars)
    with open(st.TAB / "dride59_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-ENTRY pictures (result visible). The 139 rows in in_utc "
                 "order, every 6th from the first (24).\n")
        d[["name"] + st.KEY].to_csv(fh, index=False)
    files = list(DOC.glob("Q*.png"))
    print("selected", len(d), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
