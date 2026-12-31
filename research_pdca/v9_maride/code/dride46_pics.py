"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride44_exits.csv の 128 回全部を入る時刻順に L001..L128 として描く(出口まで。勝ち負け・取れた pips は字にしない)。
上 = 5分足、中 = 1分足、下 = 60分足と SMA20。色は dride45 と同じ(赤 = 上げ、青 = 下げ)。
  python -B research_pdca/v9_maride/code/dride46_pics.py [始め 終わり]   (範囲を付けると試し。scratch に書く)"""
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
from dride33_horizon import END, load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride46"
WORK = Path("/tmp/claude-0/s/297670254253/scratchpad/d46w")
KEY = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc"]
M = pd.Timedelta("1min")
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
WHY = {"stop": "出口: 損切り", "target": "出口: 利確", "life_end": "出口: 8時間切れ"}


def panel(ax, f, dur, q, title, sma=None):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    lo, hi = min(l.min(), q.entry_price, q.stop_price), max(h.max(), q.entry_price, q.stop_price)
    if sma is not None:                               # SMA20 の線が枠から出ないように
        lo, hi = min(lo, sma.min()), max(hi, sma.max())
    span = hi - lo
    if lo - span * .8 <= q.target_price <= hi + span * .8:
        lo, hi = min(lo, q.target_price), max(hi, q.target_price)
    span = hi - lo
    lo, hi = lo - span * .1, hi + span * .1
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 7 / 6)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target_price)
    levels = [(q.entry_price, "black", "-", f"{enter} {q.entry_price:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
              (q.target_price, "#008a2e", "--", f"利確 {q.target_price:.3f}")]
    shown = sorted((v for v in levels if lo <= v[0] <= hi), key=lambda v: v[0])
    places, last = [], -1
    for v in shown:                                   # 右の字が重ならないように上へずらす
        last = max((v[0] - lo) / (hi - lo), last + .08)
        places.append(last)
    for i in range(len(places) - 1, -1, -1):
        places[i] = min(places[i], 1.0 if i == len(places) - 1 else places[i + 1] - .08)
    for (val, color, ls, text), place in zip(shown, places):
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, place, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    if sma is not None:
        ax.plot(x, sma.to_numpy(), color="#e08000", lw=1.3, zorder=4, label="SMA20")
        ax.legend(loc="upper left", fontsize=9)
    if not lo <= q.target_price <= hi:
        way = "上" if q.target_price > hi else "下"
        title += f"  (利確 {q.target_price:.3f} は枠の{way}。入る値段から {abs(q.target_price - q.entry_price) * 100:.1f} pips)"

    def at_bar(t):
        i = f.index.searchsorted(t, side="right") - 1
        return i if i >= 0 and t < f.index[i] + pd.Timedelta(dur) else None

    i = at_bar(q.entry_utc - M)                       # 入る値段を決めた 1 分足を含む足
    if i is not None:
        pos = i + (q.entry_utc - f.index[i]) / pd.Timedelta(dur) - .5
        ax.axvline(pos, color="black", lw=1, ls=":", zorder=5)
        ax.plot(pos, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8)
    j = at_bar(q.orig_out_utc)
    if j is not None:
        ax.plot(j, q.orig_out_price, marker="X", ms=12, mfc="#ffd000", mec="black", ls="", zorder=9)
        ax.annotate(WHY[q.orig_reason], (j, q.orig_out_price), xytext=(8, 10), textcoords="offset points",
                    fontsize=10, zorder=10, bbox=dict(fc="white", ec="black", alpha=.85))
    else:
        title += f"  ({WHY[q.orig_reason]} はこの枠の外)"
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def clock(ax, f, minutes):
    ticks = [i for i, t in enumerate(f.index) if (t.hour * 60 + t.minute) % minutes == 0]
    ax.set_xticks(ticks, [f"{f.index[i]:%H:%M}" for i in ticks], fontsize=9)


def draw(q, m1, path):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    at, end = q.entry_utc, q.orig_out_utc
    part = m1.iloc[m1.index.searchsorted(at - pd.Timedelta("20D")):m1.index.searchsorted(at + pd.Timedelta("7D"))]
    one = part[[s + k for k in AGG]].set_axis(list(AGG), axis=1)
    stop5 = max(end + M + pd.Timedelta("60min"), at + pd.Timedelta("120min"))
    five = one[(one.index >= at - pd.Timedelta("3h")) & (one.index < stop5)].resample("5min").agg(AGG).dropna()
    fine = one[(one.index >= at - pd.Timedelta("30min")) & (one.index < at + pd.Timedelta("60min"))]
    h1 = one.resample("60min").agg(AGG).dropna()
    sma = h1.Close.rolling(20).mean()
    k = h1.index.searchsorted(at - M, side="right") - 1
    h1, sma = h1.iloc[k - 72:k + 25], sma.iloc[k - 72:k + 25]

    fig = plt.figure(figsize=(15, 15), dpi=90)
    ax = fig.add_axes([.06, .665, .81, .25])
    panel(ax, five, "5min", q, f"5分足 {s}(入る3時間前から。時刻 UTC)")
    clock(ax, five, 60 if len(five) > 60 else 30)
    ax = fig.add_axes([.06, .355, .81, .265])
    panel(ax, fine, "1min", q, f"1分足 {s}(入る30分前から60分後まで。時刻 UTC)")
    clock(ax, fine, 10)
    ax = fig.add_axes([.06, .04, .81, .265])
    panel(ax, h1, "60min", q, f"60分足 {s} と SMA20(入る前72本・後24本。週末は詰める)", sma=sma)
    i = h1.index.searchsorted(at - M, side="right") - 1
    ticks = [i + d for d in (-72, -48, -24, 0, 24) if 0 <= i + d < len(h1)]
    ax.set_xticks(ticks, ["入る時" if t == i else f"{(t - i) // 24:+d}日" for t in ticks])
    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target_price)[0]
    fig.text(.06, .972, f"{q.name_}  {'買い' if sg > 0 else '売り'}   損切り {q.stop_pips:.1f} pips   "
                        f"利確 {abs(q.target_price - q.entry_price) * 100:.1f} pips   倍率 {q.rr:.2f}", fontsize=16)
    fig.text(.06, .948, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target_price)
             + "  [実験・AIの仮定・売買未使用]  点線 = 入った時 / 黄色の X = 出口",
             fontsize=12, color="black" if ok else "#d00000")
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name_, path.stat().st_size)


def main():
    t0 = time.time()
    test = len(sys.argv) > 2
    WORK.mkdir(parents=True, exist_ok=True)
    out = WORK if test else DOC
    out.mkdir(parents=True, exist_ok=True)
    log = open(WORK / "progress.log", "a", encoding="utf-8")
    d = pd.read_csv(TAB / "dride44_exits.csv", comment="#", parse_dates=["entry_utc", "orig_out_utc"])
    assert len(d) == 128
    d = d.sort_values(["entry_utc", "row", "N", "side"], kind="stable").reset_index(drop=True)
    d.insert(0, "name_", [f"L{i + 1:03d}" for i in range(len(d))])
    a, b = (int(v) for v in sys.argv[1:3]) if test else (0, len(d))
    m1 = load()
    assert m1.index.max() < END
    print(f"pics: loaded {time.time() - t0:.1f}s", file=log, flush=True)
    for n, q in enumerate(d.iloc[a:b].itertuples(index=False), 1):
        draw(q, m1, out / f"{q.name_}.png")
        if n % 8 == 0 or n == b - a:
            print(f"pics: {n}/{b - a} {time.time() - t0:.1f}s", file=log, flush=True)
    with open((WORK if test else TAB) / "dride46_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. L001..L128 = the 128 rows of dride44_exits.csv in entry_utc "
                 "order; pictures dride46 show bars after entry (up to the exit and later). Join on row,N,rng_rule,side,entry_utc.\n")
        d[["name_"] + KEY].rename(columns={"name_": "name"}).to_csv(fh, index=False)
    files = list(out.glob("L*.png"))
    print("pictures", len(files), "max bytes", max(f.stat().st_size for f in files), f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
