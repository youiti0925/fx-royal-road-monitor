"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride71_scenes の絵。右端 = 入る足(結果は描かない・読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride71_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride71"


def even(d, n):
    return d.iloc[np.linspace(0, len(d) - 1, n).round().astype(int)]


def select():
    d = pd.read_csv(sc.TAB / "dride71_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    if len(d) > 48:
        buy, sell = d[d.side == "BUY"], d[d.side == "SELL"]
        nb = min(len(buy), max(24, 48 - len(sell)))
        d = pd.concat([even(buy, nb), even(sell, 48 - nb)])
    p = d.sort_values(["in_utc", "side"]).reset_index(drop=True)
    p.insert(0, "name", [f"N{i + 1:02d}" for i in range(len(p))])
    return p


def panel(ax, f, q, sg):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    lo, hi = min(l.min(), q.in_price, q.stop, q.t2), max(h.max(), q.in_price, q.stop, q.t2)
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.16)
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.t2)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", 1.2, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.target, "#008a2e", ":", 1.8, f"遠い利確 {q.target:.3f}")]
    last = -1
    for val, color, ls, lw, text in sorted(levels, key=lambda v: v[0]):
        inside = lo <= val <= hi
        if inside:
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
        else:
            text += " (枠の外)"
        last = max(min(max((val - lo) / (hi - lo), 0), .95), last + .075)
        ax.text(1.004, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    ax.plot(n - 1, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    ax.axvline(n - .5, color="black", lw=.8, ls=":", zorder=1)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc)]
    assert past.index.max() < q.in_utc
    one = sc.side_px(past, q.side)
    fig = plt.figure(figsize=(15, 14), dpi=90)
    spec = (("4h", 120, pd.concat([sc.side_px(old, q.side), one]), f"4時間足 {s} 120本。青緑の線 = 20本平均"),
            ("60min", 120, one, f"60分足 {s} 120本。黄色の帯 = 抜けた6本の箱、青緑 = 20本平均"),
            ("5min", 96, one, f"5分足 {s} 96本。黄色 = 箱"))
    boxes = ([.06, .665, .80, .235], [.06, .36, .80, .255], [.06, .045, .80, .265])
    for i, ((rule, n, data, title), pos) in enumerate(zip(spec, boxes)):
        f = data.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        f = f.iloc[-n:]
        ax = fig.add_axes(pos)
        panel(ax, f, q, sg)
        ax.set_title(title, fontsize=11, loc="left")
        if i < 2:
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
        if i == 1:
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        if i == 2:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)
    far = round(100 * sg * (q.target - q.in_price), 1)
    risk = picture_gate.check(sg, q.in_price, q.stop, q.t2)[1]
    fig.text(.06, .968, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}", fontsize=16)
    fig.text(.06, .94, picture_gate.headline(sg, q.in_price, q.stop, q.t2)
             + (f"   遠い利確 {far} pips = {far / risk:.1f}倍" if far > 0 else "   遠い利確は入る値段の手前"), fontsize=13)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    first, last = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(p))
    m1, old = sc.load()
    for i in range(first - 1, min(last, len(p))):
        draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride71_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictured rows of dride71_scenes.csv. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    edge = np.where(p.side == "BUY", p.box_top, p.box_bot)
    sg = np.where(p.side == "BUY", 1, -1)
    R = 100 * sg * (p.in_price - p.stop)
    print("key", len(p), p.side.value_counts().to_dict(), "| pictures", len(list(DOC.glob("N*.png"))))
    print("entry in box", p.name[sg * (p.in_price - edge) <= 0].tolist())
    print("stop<10", p.name[R.round(1) < 10].tolist())
    print("tfar rr<2", p.name[p.state != "ok"].tolist())
    print("tfar behind entry", p.name[sg * (p.target - p.in_price) <= 0].tolist())


if __name__ == "__main__":
    main()
