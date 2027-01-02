"""r58 の見本 6 枚(時刻順に均等。結果では選ばない)。上 4 時間足、下 60 分足。late_utc より後は描かない。
題の数字は late_utc の時点(_a)だけ(_b は後の時刻なので出さない)。実験 / 観測専用 / 売買未使用 / AI の仮定。
  python -B research_pdca/bb_playbook/code/r58_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
sys.path.insert(0, str(CODE.parents[2] / "scripts"))
import matplotlib                                                            # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                              # noqa: E402
import numpy as np                                                           # noqa: E402
import pandas as pd                                                          # noqa: E402
from PIL import Image                                                        # noqa: E402
import picture_gate                                                          # noqa: E402
from r58_columns import load, bars, columns, scenes, fmt, ROOT, H1, H4       # noqa: E402

DOC = ROOT / "docs/research/bb_playbook/r58"


def panel(ax, f, s, sg, step, title, band):
    n = len(f)
    x = np.arange(n)
    col = np.where(f.c >= f.o, "#1a9850", "#d73027")
    ax.vlines(x, f.l, f.h, color=col, lw=1)
    ax.bar(x, np.maximum((f.c - f.o).abs(), 0.003), bottom=np.minimum(f.o, f.c), color=col, width=0.6)
    ax.plot(x, f.sma, color="#e08000", lw=1.2)
    if band:
        ax.plot(x, f.up, color="#3060c0", lw=1)
        ax.plot(x, f.dn, color="#3060c0", lw=1)
    for val, color, style, text in (
            (s.late_price, "#0050d0", "-",
             f"{picture_gate.entry_label(sg, s.late_price, s.stop_price_orig, s.target)} {s.late_price:.3f}"),
            (s.stop_price_orig, "#d00000", "--", f"損切り {s.stop_price_orig:.3f}"),
            (s.target, "#008a2e", "--", f"利確 {s.target:.3f}")):
        ax.axhline(val, color=color, ls=style, lw=1.2)
        ax.text(n + 0.3, val, text, color=color, fontsize=9, va="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.set_xlim(-1, n * 1.15)
    ticks = list(range(0, n, max(n // 8, 1)))
    ax.set_xticks(ticks, [f"{f.index[i]:%m-%d %H:%M}" for i in ticks], fontsize=8)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(f"{title}  最後の足 {f.index[-1]:%m-%d %H:%M} 始まり(終わり {f.index[-1] + step:%m-%d %H:%M})", fontsize=10)


def main():
    plt.rcParams["font.family"] = "IPAGothic"
    DOC.mkdir(parents=True, exist_ok=True)
    m1 = load()
    h1, h4 = bars(m1, "1h"), bars(m1, "4h")
    sc = scenes().sort_values(["late_utc", "row"], kind="stable").reset_index(drop=True)
    for k, i in enumerate(np.linspace(0, len(sc) - 1, 6).round().astype(int), 1):
        s = next(sc.iloc[[i]].itertuples(index=False))
        sg, t = 1 if s.side.lower() == "buy" else -1, pd.Timestamp(s.late_utc)
        r = columns(t, s.late_price, sg, s.stop_pips_orig, h1, h4)
        a, b = h1[h1.index + H1 <= t].iloc[-72:], h4[h4.index + H4 <= t].iloc[-60:]
        assert a.index[-1] + H1 <= t and b.index[-1] + H4 <= t
        fig, (a4, a1) = plt.subplots(2, 1, figsize=(14, 10), dpi=100)
        items = [f"{key}={fmt(key, v) or '-'}" for key, v in r.items()]
        fig.suptitle(f"C{k:02d}  row {s.row} N {s.N}  {s.side.upper()}  late_utc {s.late_utc} UTC  実験 / 売買未使用  後は描いていない\n"
                     f"{picture_gate.headline(sg, s.late_price, s.stop_price_orig, s.target)}\n"
                     + "  ".join(items[:4]) + "\n" + "  ".join(items[4:]) + f"  (stop {s.stop_pips_orig} pips)", fontsize=10)
        panel(a4, b, s, sg, H4, "4時間足 Bid + SMA20", False)
        panel(a1, a, s, sg, H1, "60分足 Bid + ボリンジャー(20, 2σ)", True)
        fig.tight_layout()
        path = DOC / f"C{k:02d}.png"
        fig.savefig(path)
        plt.close(fig)
        for colors in (256, 128, 64, 32):
            if path.stat().st_size <= 300_000:
                break
            Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        assert path.stat().st_size <= 300_000
        print(path.name, path.stat().st_size, "late", t, "last 60m end", a.index[-1] + H1, "last 4h end", b.index[-1] + H4)


if __name__ == "__main__":
    main()
