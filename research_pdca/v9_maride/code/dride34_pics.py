"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride34 の列の見本 6 枚(時間順に等間隔)。入る時点(late_utc)までに出来上がった足だけを描く。結果は描かない。
  python3 -B research_pdca/v9_maride/code/dride34_pics.py"""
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
from dride34_columns import COLS, H1, H4, TAB, bars, columns, load, scenes  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = ROOT / "docs/research/v9_maride/dride34"


def panel(ax, f, q, sg, band, title):
    x = np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in "ohlc")
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    ax.plot(x, f.sma, color="#e09000", lw=1.3, zorder=4, label="SMA20")
    if band:
        ax.plot(x, f.up, color="#7050a0", lw=.9, label="Bollinger ±2σ")
        ax.plot(x, f.dn, color="#7050a0", lw=.9)
    entry = picture_gate.entry_label(sg, q.late_price, q.stop_price_orig, q.g1)
    levels = [(q.late_price, "black", "-", f"{entry} {q.late_price:.3f}"),
              (q.g1, "#008a2e", "--", f"利確 {100 * sg * (q.g1 - q.late_price):.1f} pips"),
              (q.stop_price_orig, "#d00000", "--", f"損切り {q.stop_pips_orig:.1f} pips")]
    extra = [f.up.min(), f.up.max(), f.dn.min(), f.dn.max()] if band else []
    lo = np.nanmin([l.min()] + [v[0] for v in levels] + extra)
    hi = np.nanmax([h.max()] + [v[0] for v in levels] + extra)
    pad = (hi - lo) * .06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, len(f) + 1)
    for val, color, ls, text in levels:
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, (val - lo + pad) / (hi - lo + 2 * pad), text, color=color, fontsize=9, va="center",
                transform=ax.transAxes)
    ax.plot(len(f), q.late_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    ax.legend(loc="best", fontsize=8, framealpha=.8)
    ticks = list(range(0, len(f), 10))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=10, loc="left")


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    sc, m1 = scenes().sort_values(["late_utc", "row", "N"]).reset_index(drop=True), load()
    b4, b60 = bars(m1, "4h"), bars(m1, "1h")
    for k, i in enumerate(np.linspace(0, len(sc) - 1, 6).round().astype(int), 1):
        q = next(sc.iloc[[i]].itertuples(index=False))
        sg = 1 if q.side == "BUY" else -1
        v = columns(q, b4, b60)
        fig = plt.figure(figsize=(15, 10), dpi=90)
        for b, width, bottom, band, name in ((b4, H4, .48, False, "4時間足"), (b60, H1, .045, True, "60分足")):
            f = b[b.index + width <= q.late_utc].iloc[-60:]
            assert f.index[-1] + width <= q.late_utc
            panel(fig.add_axes([.05, bottom, .83, .33]), f, q, sg, band,
                  f"{name}(Bid, UTC) 最後の足 {f.index[-1]:%m-%d %H:%M} 始まり / {f.index[-1] + width:%m-%d %H:%M} 終わり")
        ok, risk, gain, rr = picture_gate.check(sg, q.late_price, q.stop_price_orig, q.g1)
        fig.text(.05, .975, picture_gate.headline(sg, q.late_price, q.stop_price_orig, q.g1),
                 fontsize=12 if ok else 14, color="black" if ok else "#d00000")
        fig.text(.05, .952, f"C{k:02d} row={q.row} N={q.N} {q.side} late_utc={q.late_utc:%Y-%m-%d %H:%M}(実験・観測専用)",
                 fontsize=12)
        vals = [f"{c}={'' if v[c] is None else v[c]}" for c in COLS]
        fig.text(.05, .888, "   ".join(vals[:5]) + "\n" + "   ".join(vals[5:]), fontsize=11, linespacing=1.6)
        path = DOC / f"C{k:02d}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
            if path.stat().st_size <= 300_000:
                break
        assert path.stat().st_size <= 300_000
        print(path.name, q.row, q.N, q.side, q.late_utc, path.stat().st_size)


if __name__ == "__main__":
    main()
