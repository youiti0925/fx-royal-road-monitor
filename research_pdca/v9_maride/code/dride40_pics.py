"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride40_entries.csv の入りのうち rr>=2 の別々の物(向き・入る時刻・損切り)を入る時刻順に 3 つに 1 つ(先頭から)、最大 48 枚。
未来を隠した絵: 足は entry_utc より前の 1 分足だけから作る。出口・結果の列は読み込まない。
60 分足(Bid)・5 分足・1 分足(5 分足と 1 分足は BUY=Bid / SELL=Ask)。
  python -B research_pdca/v9_maride/code/dride40_pics.py [始め 終わり]"""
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
from dride33_horizon import load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride40"
M = pd.Timedelta("1min")
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
# 出口・結果の列はここに入れない
COLS = ["row", "N", "side", "attempt", "signal_utc", "L", "pull_utc", "pull_depth_pips", "minutes_signal_to_entry",
        "entry_utc", "entry_price", "stop_price", "stop_pips", "target", "target_pips", "rr", "chase_pips"]
SAME = ["side", "entry_utc", "stop_price"]


def select():
    t = pd.read_csv(TAB / "dride40_entries.csv", comment="#", usecols=COLS,
                    parse_dates=["signal_utc", "pull_utc", "entry_utc"])
    t = t[t.entry_utc.notna() & (t.rr >= 2)]
    t = t.sort_values(["entry_utc", "row", "N", "attempt"]).drop_duplicates(SAME)
    p = t.iloc[::3]
    print("distinct rr>=2", len(t), "every 3rd", len(p), "drawn at most 48")
    p = p.iloc[:48].copy()
    p.insert(0, "name", [f"E{i + 1:02d}" for i in range(len(p))])
    return p


def panel(ax, f, width, q, sg, title, sma=False):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    if sma:
        ax.plot(x, f["sma"].to_numpy(), color="#e09000", lw=1.3, zorder=4, label="SMA20")
        ax.legend(loc="best", fontsize=9)
    lo = min(l.min(), q.entry_price, q.stop_price)
    hi = max(h.max(), q.entry_price, q.stop_price)
    span = hi - lo
    lo, hi = lo - span * .12, hi + span * .12
    ax.set_ylim(lo, hi)
    ax.set_xlim(-n * .01 - 1, n + 1.5)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    levels = [(q.entry_price, "black", "-", f"{enter} {q.entry_price:.3f}"),
              (q.L, "#8030a0", "-.", f"線L {q.L:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}")]
    if lo <= q.target <= hi:
        levels.append((q.target, "#008a2e", "--", f"利確 {q.target:.3f}"))
    shown = sorted((v for v in levels if lo <= v[0] <= hi), key=lambda v: v[0])
    places, last = [], -1
    for v in shown:                                   # 右の字が重ならないように上へずらす
        last = max((v[0] - lo) / (hi - lo), last + .065)
        places.append(last)
    for (val, color, ls, text), place in zip(shown, places):
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, place, text, color=color, fontsize=10, va="center", transform=ax.transAxes)

    # 合図の足と押し(戻り)の足。幅の中にある足だけ色を付けて矢印
    pull = "押し安値" if sg > 0 else "戻り高値"
    for start, label, color, above in ((q.signal_utc - 5 * M, "合図", "#b07000", sg > 0),
                                       (q.pull_utc, pull, "#007070", sg < 0)):
        hit = np.flatnonzero((f.index < start + 5 * M) & (f.index + width > start))
        if not len(hit):
            continue
        a, b = hit[0], hit[-1]
        ax.axvspan(a - .5, b + .5, color=color, alpha=.16, zorder=0)
        k = a + int(np.argmax(h[a:b + 1]) if above else np.argmin(l[a:b + 1]))
        ax.annotate(label, xy=(k, h[k] if above else l[k]), xytext=(0, 30 if above else -30),
                    textcoords="offset points", ha="center", va="center", color=color, fontsize=11, zorder=9,
                    arrowprops=dict(arrowstyle="->", color=color, lw=1.5),
                    bbox=dict(fc="white", ec=color, alpha=.85), annotation_clip=False)
    # 入る印は右端(入る時刻)
    ax.axvline(n - .5, color="black", lw=1, ls=":", zorder=4)
    ax.plot(n - .5, q.entry_price, marker="^" if sg > 0 else "v", ms=12, color="black", ls="", zorder=8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, m1):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = m1.iloc[m1.index.searchsorted(q.entry_utc - pd.Timedelta("20D")):m1.index.searchsorted(q.entry_utc)]
    assert past.index.max() < q.entry_utc

    def bars(side, rule):
        one = past[[side + k for k in AGG]].set_axis(list(AGG), axis=1)
        return one if rule == "1min" else one.resample(rule).agg(AGG).dropna()

    h1 = bars("Bid", "60min")
    h1["sma"] = h1.Close.rolling(20).mean()
    h1 = h1.iloc[-120:]
    five = bars(s, "5min")
    five = five[five.index >= min(q.entry_utc - pd.Timedelta("4h"), q.signal_utc - 35 * M)]
    one = bars(s, "1min")
    one = one[one.index >= q.entry_utc - 90 * M]
    end = f"右端 = 入る時刻 {q.entry_utc:%m-%d %H:%M}(その先は描いていない)"
    fig = plt.figure(figsize=(16, 15), dpi=100)
    panel(fig.add_axes([.05, .645, .84, .24]), h1, 60 * M, q, sg,
          f"60分足 Bid 約5日(120本)+ SMA20(右端の足は入る時刻まで)  {end}", sma=True)
    panel(fig.add_axes([.05, .345, .84, .255]), five, 5 * M, q, sg, f"5分足 {s}  {end}")
    panel(fig.add_axes([.05, .035, .84, .265]), one, M, q, sg, f"1分足 {s} 直近90分  {end}")

    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
    fig.text(.05, .975, f"{q.name_}  {q.side}({'買い' if sg > 0 else '売り'})", fontsize=16)
    fig.text(.05, .953, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target) + "  [実験・AIの仮定・売買未使用]",
             fontsize=12 if ok else 15, color="black" if ok else "#d00000")
    fig.text(.05, .917, f"合図 {q.signal_utc:%m-%d %H:%M} → {int(q.minutes_signal_to_entry)} 分後に入る(UTC)  "
                        f"押し(戻り)の深さ {q.pull_depth_pips:.1f} pips  線Lから {q.chase_pips:+.1f} pips", fontsize=11)
    fig.text(.63, .953, f"損切り {q.stop_pips:.1f} pips\n利確まで {q.target_pips:.1f} pips(利確 {q.target:.3f})\n"
                        f"倍率(利確÷損切り){q.rr:.2f}", fontsize=13, va="center",
             bbox=dict(fc="white", ec="#404040"))
    path = DOC / f"{q.name_}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name_, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        draw(q, m1)
    with open(TAB / "dride40_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. Every 3rd (offset 0) distinct entry "
                 "(side+entry_utc+stop_price, entry_utc order) of dride40_entries.csv with rr>=2, first 48.\n")
        p[["name", "row", "N", "attempt", "side", "entry_utc"]].to_csv(fh, index=False)
    files = list(DOC.glob("E*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
