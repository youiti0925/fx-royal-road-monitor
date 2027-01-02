"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride62c の 24 回の、入った後まで描く絵(結果が見える。後から見る用)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride63_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride63_path as pt  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride63"
D = pd.Timedelta("1D")


def panel(ax, f, step, q, a, b, title, mfe_at):
    sg = 1 if q.side == "BUY" else -1
    f = f[(f.index + step > a) & (f.index < b)]
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.7, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    ax.plot(x, f.sma.to_numpy(), color="#008b8b", lw=1.2, zorder=2.5)
    lo, hi = min(l.min(), q.stop_new, q.in_price_new), max(h.max(), q.stop_new, q.in_price_new)
    span = hi - lo
    if lo - .5 * span <= q.target <= hi + .5 * span:  # 利確が遠すぎる時は値動きが潰れるので枠の外にして文字で書く
        lo, hi = min(lo, q.target), max(hi, q.target)
    lo, hi = lo - (hi - lo) * .08, hi + (hi - lo) * .08
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.13)
    inside = lo < q.target < hi
    levels = [(q.in_price_new, "black", "-", f"{picture_gate.entry_label(sg, q.in_price_new, q.stop_new, q.target)} {q.in_price_new:.3f}"),
              (q.stop_new, "#d00000", "--", f"損切り {q.stop_new:.3f}"),
              (q.target, "#008a2e", "--", f"利確 {q.target:.3f}" + ("" if inside else "(枠の外)"))]
    last = -1
    for val, color, ls, text in sorted(levels, key=lambda v: v[0]):
        if lo < val < hi:
            ax.axhline(val, color=color, ls=ls, lw=1.1, zorder=2)
        last = max(min((val - lo) / (hi - lo), .97), last + .075, .02)
        ax.text(1.004, last, text, color=color, fontsize=9.5, va="center", transform=ax.transAxes)

    def at(t):
        return int(f.index.searchsorted(t, side="right")) - 1

    i = at(q.in_utc_new - sc.M)  # 確かめの足(終わり = 入る時刻)
    ax.axvline(i + .5, color="black", lw=.8, ls=":", zorder=1)
    ax.plot(i, q.in_price_new, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8)
    out_px = q.in_price_new + sg * q.pips * sc.PIP
    if q.out_utc < b:
        ax.plot(at(q.out_utc), out_px, marker="X", ms=12, color="#c000c0", mec="white", ls="", zorder=9)
    else:
        title += "(降りた所は枠の外)"
    if mfe_at is not None and mfe_at[0] < b:
        ax.plot(at(mfe_at[0]), mfe_at[1], marker="o", ms=9, mfc="none", mec="#ff8000", mew=2, ls="", zorder=9)
    step_t = max(n // 10, 1)
    ax.set_xticks(range(0, n, step_t), [f"{t:%m/%d %H:%M}" for t in f.index[::step_t]], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, one, m5, h1):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    p = pt.path(q, one, m5, h1)
    mfe_at = None
    if p["mfe_minutes"] != "":
        mfe_at = (q.in_utc_new + p["mfe_minutes"] * sc.M - sc.M, q.in_price_new + sg * p["mfe_R"] * p["R_pips"] * sc.PIP)
    fig = plt.figure(figsize=(15, 11), dpi=90)
    ax = fig.add_axes([.06, .52, .82, .37])
    panel(ax, m5, sc.FIVE, q, q.in_utc_new - 2 * sc.H, min(q.out_utc + 2 * sc.H, q.in_utc_new + 2 * D),
          f"5分足 {s}。青緑 = 20本平均、▲ 入る、× 降りた所、橙の丸 = 一番進んだ所", mfe_at)
    ax = fig.add_axes([.06, .06, .82, .37])
    panel(ax, h1, sc.H, q, q.in_utc_new - D, min(q.out_utc + 12 * sc.H, q.in_utc_new + 10 * D),
          f"60分足 {s}。青緑 = 20本平均", mfe_at)
    ok = picture_gate.check(sg, q.in_price_new, q.stop_new, q.target)[0]
    fig.text(.06, .967, f"{q.name_}  {'買い' if sg > 0 else '売り'}   R {p['R_pips']:.1f} pips   結果 {q.reason} {q.pips:+.1f} pips   "
                        f"一番進んだ {q.mfe_over_R:.2f}倍   {int(q.minutes)}分   結果が見える絵(後から見る用)", fontsize=15)
    fig.text(.06, .935, picture_gate.headline(sg, q.in_price_new, q.stop_new, q.target)
             + f"  [実験・AIの仮の決め方・売買未使用]  入る {q.in_utc_new:%Y-%m-%d %H:%M} UTC", fontsize=11.5,
             color="black" if ok else "#d00000")
    path = DOC / f"{q.name_}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    fr = {s: pt.bars(m1, s) for s in ("BUY", "SELL")}
    for q in pt.trades().rename(columns={"name": "name_"}).itertuples(index=False):
        draw(q, *fr[q.side])
    print("pictures", len(list(DOC.glob("G*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("G*.png")))


if __name__ == "__main__":
    main()
