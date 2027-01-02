"""実験。観測専用 / READY通知不可 / 売買未使用。王道の検証ではない(AI の仮定の決まり)。
第 64 回の絵:2 時間以内に損切り(fast_stop=1)6 回と、それ以外(fast_stop=0)6 回。入る時刻順の並びから等間隔に取る。
入った後 2 時間(1分足は 30 分)の値動きも描く。列の値は入る時刻までの足だけで作った物。
  python -B research_pdca/bb_playbook/code/r64_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import draw as D                                                             # noqa: E402
import picture_gate                                                          # noqa: E402
from r64_columns import table, COLS, MI                                      # noqa: E402
from r53_stops import ROOT, CUT                                              # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402

plt, Image = D.plt, D.Image
DOC = ROOT / "docs" / "research" / "bb_playbook" / "r64"


def panel(ax, f, minutes, q, sg, ext, title):
    n = len(f)
    x = np.arange(n)
    D.candles(ax, x, f.o.values, f.h.values, f.l.values, f.c.values, "#1a9850", "#d73027")
    lo, hi = min(f.l.min(), q.entry_price, q.stop_price), max(f.h.max(), q.entry_price, q.stop_price)
    pad = (hi - lo) * .07
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-n * .02 - 1, n * 1.2)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target)
    broken = "破った 12本高値" if sg > 0 else "破った 12本安値"
    lines = [(q.entry_price, "#0050d0", "-", f"{enter} {q.entry_price:.3f}"),
             (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
             (ext, "#7030a0", "-.", f"{broken} {ext:.3f}")]
    gap = (hi - lo + 2 * pad) * .055                      # 右の字が重ならないようにずらす
    ys = [v for v, *_ in lines]
    order = np.argsort(ys)
    for a, b in zip(order, order[1:]):
        ys[b] = max(ys[b], ys[a] + gap)
    for y, (val, color, style, text) in zip(ys, lines):
        ax.axhline(val, color=color, ls=style, lw=1.1, zorder=2)
        ax.text(n * 1.005, y, text, color=color, fontsize=9, va="center", zorder=7,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    k = int((f.index + minutes * MI <= q.t).sum()) - .5   # 入る時刻の縦線(足と足の間)
    ax.axvline(k, color="#0050d0", lw=1.2, ls=":", zorder=4)
    ax.plot(k, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="#0050d0", mec="black", ls="", zorder=8)
    ticks = list(range(0, n, max(n // 10, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    fr, d, o, _ = table()
    d = d.merge(o[["row", "N", "attempt", "fast_stop"]], on=["row", "N", "attempt"], validate="one_to_one")
    s = []
    for flag in (1, 0):
        g = d[d.fast_stop == flag].sort_values(["t", "row"], kind="stable")
        s.append(g.iloc[np.linspace(0, len(g) - 1, 6).round().astype(int)])
    s = pd.concat(s)
    vals = o.set_index(["row", "N", "attempt"])
    for num, q in enumerate(s.itertuples(index=False), 1):
        name, sg = f"F{num:02d}", 1 if q.side.lower() == "buy" else -1
        one, five, _ = fr[sg]
        v = vals.loc[(q.row, q.N, q.attempt)]
        f5 = five[(five.index >= q.t - 180 * MI) & (five.index < min(q.t + 120 * MI, CUT))]
        f1 = one[(one.index >= q.t - 30 * MI) & (one.index < min(q.t + 30 * MI, CUT))]
        prev12 = five.loc[:q.t - 10 * MI].iloc[-12:]
        ext = float(prev12.h.max() if sg > 0 else prev12.l.min())
        word = "Bid" if sg > 0 else "Ask"
        state = "2 時間以内に損切り" if q.fast_stop else "2 時間後も持っている"
        assert q.fast_stop or q.alive_120 == 1, ("title", q.row, q.N)
        fig = plt.figure(figsize=(16, 12), dpi=100)
        ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target)[0]
        fig.text(.04, .980, f"{name}  {state}   {q.side.upper()}({'買い' if sg > 0 else '売り'})  "
                            f"{picture_gate.headline(sg, q.entry_price, q.stop_price, q.target)}",
                 fontsize=15, va="center", color="black" if ok else "#d00000")
        fig.text(.04, .953, f"実験 / 売買未使用   入る {q.t:%Y-%m-%d %H:%M} UTC(縦の点線・青の三角)   "
                            f"row {q.row} / N {q.N} / {q.attempt} 回目   点線より右は入った後", fontsize=11, va="center")
        axes = [fig.add_axes([.055, y, .715, .39]) for y in (.525, .065)]
        panel(axes[0], f5, 5, q, sg, ext, f"5分足 {word}  3 時間前から 2 時間後まで")
        panel(axes[1], f1, 1, q, sg, ext, f"1分足 {word}  30 分前から 30 分後まで")
        text = [f"{c} = {'(なし)' if pd.isna(v[c]) else f'{v[c]:g}'}".replace(
            "minutes_since_prev_entry_same_row", "min_since_prev_entry") for c in COLS]
        fig.text(.79, .91, "入った時の値(＋が有利)\n\n" + "\n".join(text), fontsize=11, va="top", linespacing=1.8,
                 bbox=dict(facecolor="#f4f4f4", edgecolor="#888888", pad=8))
        path = DOC / f"{name}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000, (name, path.stat().st_size)
        print(name, q.row, q.N, q.attempt, q.side, q.entry_utc, q.fast_stop, path.stat().st_size)


if __name__ == "__main__":
    main()
