"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride67 で絵が無かった 42 回を時刻順に。右端 = 入る足(結果は描かない・読まない)。損切り 3 本を描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride68_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride66_scenes as s66  # noqa: E402
import dride67_scenes as s67  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride68"
STOPS = (("A", "#d00000", "--", 1.2), ("B", "#ff8c00", "-.", 1.6), ("C", "#7b3f00", ":", 2.0))


def select():
    d = pd.read_csv(sc.TAB / "dride68_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc_new"])
    k = pd.read_csv(sc.TAB / "dride67_key.csv", comment="#", parse_dates=["in_utc_new"])
    m = d.merge(k[["side", "in_utc_new"]], on=["side", "in_utc_new"], how="left", indicator=True)
    p = m[m._merge == "left_only"].sort_values(["in_utc_new", "side"]).reset_index(drop=True)
    assert len(p) == 42
    p.insert(0, "name", [f"L{i + 1:02d}" for i in range(len(p))])
    return p


def panel(ax, f, q, sg, title):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    stops = [q[f"stop_{s[0]}"] for s in STOPS]
    lo = min(l.min(), q.in_price, q.target, *stops)
    hi = max(h.max(), q.in_price, q.target, *stops)
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.16)
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop_A, q.target)} {q.in_price:.3f}"),
              (q.target, "#008a2e", "--", 1.2, f"利確 {q.target:.3f}")]
    levels += [(q[f"stop_{s}"], color, ls, lw, f"損切り{s} {q[f'stop_{s}']:.3f} ({q[f'R_{s}']:.1f}p)") for s, color, ls, lw in STOPS]
    levels.sort(key=lambda v: v[0])
    ys, last = [], -1
    for val, *_ in levels:
        last = max((val - lo) / (hi - lo), last + .08)
        ys.append(last)
    top = 1.0
    for i in range(len(ys) - 1, -1, -1):
        ys[i] = min(ys[i], top)
        top = ys[i] - .08
    for (val, color, ls, lw, text), y in zip(levels, ys):
        ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2.6 if text.startswith("損切り") else 2)
        ax.text(1.004, y, text, color=color, fontsize=9, va="center", transform=ax.transAxes)
    ax.plot(n - 1, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    ax.axvline(n - .5, color="black", lw=.8, ls=":", zorder=1)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, main, old, touch):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc_new)]
    assert past.index.max() < q.in_utc_new
    one = sc.side_px(past, q.side)
    frames = []
    for rule, n, data in (("4h", 120, pd.concat([sc.side_px(old, q.side), one])), ("60min", 72, one), ("5min", None, one)):
        f = data.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        frames.append(f.iloc[-n:] if n else f[f.index >= q.signal_utc - 3 * sc.H])

    fig = plt.figure(figsize=(15, 14), dpi=90)
    titles = (f"4時間足 {s} 入るまでの20日分。青緑の線 = 20本平均",
              f"60分足 {s} 入るまでの3日分。黄色の帯 = 抜けた6本の箱、青緑 = 20本平均",
              f"5分足 {s} 合図の足の2時間前から入る足まで(UTC)。黄色 = 箱、緑がかった線 = 箱の上下の端、紫の丸 = 触れた足、紫の点線 = 合図の足の始まり")
    boxes = ([.06, .655, .78, .23], [.06, .35, .78, .25], [.06, .045, .78, .25])
    for i, (f, title, pos) in enumerate(zip(frames, titles, boxes)):
        ax = fig.add_axes(pos)
        panel(ax, f, q, sg, title)
        lo, hi = ax.get_ylim()
        ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
        ax.set_ylim(lo, hi)
        if i == 1:
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        if i == 2:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            ax.axvline(f.index.searchsorted(q.signal_utc - sc.H) - .5, color="#8030a0", lw=1.3, ls=":", zorder=2)
            for level, label in ((q.box_top, "箱の上"), (q.box_bot, "箱の下")):
                ax.axhline(level, color="#8a8a20", lw=1.0, zorder=2)
                ax.text(.5, level, f"{label} {level:.3f}", color="#606010", fontsize=9, va="bottom", clip_on=True)
            k = f.index.get_loc(touch)
            ax.plot(k, f.Low.iloc[k] if sg > 0 else f.High.iloc[k], marker="o", ms=12, mfc="none", mec="#8030a0", mew=2, zorder=5)
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)

    checks = {x: picture_gate.check(sg, q.in_price, q[f"stop_{x}"], q.target) for x, *_ in STOPS}
    if not any(v[0] for v in checks.values()):
        fig.text(.06, .987, "見送り(3 通りとも利確が損切りの 2 倍に足りない)", color="#d00000", fontsize=17)
    fig.text(.06, .966, f"{q['name']}  {'買い' if sg > 0 else '売り'}   R_A / R_B / R_C = {q.R_A:.1f} / {q.R_B:.1f} / {q.R_C:.1f} pips   "
                        f"rr = {q.rr_A:.2f} / {q.rr_B:.2f} / {q.rr_C:.2f}   合図から {int(q.minutes_from_signal)} 分   "
                        f"抜けた後に進んだ幅 {q.run_after_break_pips:.1f} pips   {q.in_utc_new:%Y-%m-%d %H:%M} UTC", fontsize=12)
    fig.text(.06, .944, "  ".join(f"{x}: {picture_gate.headline(sg, q.in_price, q[f'stop_{x}'], q.target)}" for x, *_ in STOPS[:2]), fontsize=10.5)
    fig.text(.06, .926, f"C: {picture_gate.headline(sg, q.in_price, q.stop_C, q.target)}   [実験・AIの仮の決め方・売買未使用]  右端 = 入る足(その先は描いていない)", fontsize=10.5)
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
    bars = {s: sc.side_px(m1, s).resample("5min").agg(sc.AGG).dropna() for s in ("BUY", "SELL")}
    src = {(x.side, x.signal_utc): x for x in s66.scenes().itertuples(index=False)}
    for i in range(first - 1, last):
        q = p.iloc[i]
        r, touch = s67.find(src[(q.side, q.signal_utc)], bars[q.side], m1.AskClose, m1.BidClose)
        assert r["in_utc_new"] == q.in_utc_new
        draw(q, m1, old, touch)
    with open(sc.TAB / "dride68_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. The 42 dride67 state=入る rows that had no K picture. No outcomes.\n")
        p[["name", "side", "in_utc_new"]].to_csv(fh, index=False)
    print("pictures", len(list(DOC.glob("L*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("L*.png")))


if __name__ == "__main__":
    main()
