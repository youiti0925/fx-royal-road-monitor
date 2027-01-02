"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
91 回を時刻順に等間隔で 24 回(選ばない)。降り方 4 案の降りた所まで描く(結果が見える絵)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride64_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride63_pics as p63  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride64_cols as col  # noqa: E402

sc, plt, Image = p63.sc, p63.plt, p63.Image
DOC = p63.p60.ROOT / "docs/research/v9_maride/dride64"
D = p63.D
MARKS = (("B", "s", "#0050ff", 17), ("C", "D", "#00a040", 11), ("D", "o", "#ff8000", 22))
AG = {"agree": "合う", "against": "逆", "flat": "平ら"}


def add_marks(ax, f, step, a, b, t):
    f = f[(f.index + step > a) & (f.index < b)]
    for name, marker, color, size in MARKS:
        if t[f"{name}_reason"].startswith("sma") and t[f"{name}_out_utc"] <= b:
            i = int(f.index.searchsorted(t[f"{name}_out_utc"] - sc.M, side="right")) - 1
            ax.plot(i, t[f"{name}_price"], marker=marker, ms=size, mfc="none", mec=color, mew=2, ls="", zorder=10)


def draw(name, q, t, fr):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    v = pd.Series(dict(side=q.side, in_utc_new=q.in_utc, in_price_new=q.in_price, stop_new=q.stop, target=q.target,
                       out_utc=t.A_out_utc, pips=t.A_pips))
    fig = plt.figure(figsize=(15, 11), dpi=90)
    legend = "紫× A元のまま、青□ B、緑◇ C、橙○ D(Aと同じ案は印なし)"
    for box, tag, step, a, b, title in (
            ([.06, .50, .82, .34], "m5", sc.FIVE, q.in_utc - 2 * sc.H, min(t.A_out_utc + 2 * sc.H, q.in_utc + 2 * D),
             f"5分足 {s}。青緑 = 20本平均。{legend}"),
            ([.06, .05, .82, .37], "h1", sc.H, q.in_utc - D, min(t.A_out_utc + 12 * sc.H, q.in_utc + 10 * D),
             f"60分足 {s}。青緑 = 20本平均")):
        ax = fig.add_axes(box)
        p63.panel(ax, fr[tag], step, v, a, b, title, None)
        add_marks(ax, fr[tag], step, a, b, t)
    ok = picture_gate.check(sg, q.in_price, q.stop, q.target)[0]
    fig.text(.06, .967, f"{name}({q['name']})  {'買い' if sg > 0 else '売り'}   R {t.R_pips:.1f} pips   結果が見える絵", fontsize=15)
    exits = "   ".join(f"{k} {t[k + '_pips']:+.1f}({t[k + '_reason']})" for k in "ABCD")
    fig.text(.06, .935, exits + " pips", fontsize=13)
    fig.text(.06, .907, f"入る時  5分平均: 傾き{AG[t.m5_slope]} {t.m5_slope_pips:+.1f} / 値段は平均の{'上' if t.m5_price_side == 'above' else '下'}({AG[t.m5_side]})"
                        f"    60分平均: 傾き{AG[t.h1_slope]} {t.h1_slope_pips:+.1f} / 値段は平均の{'上' if t.h1_price_side == 'above' else '下'}({AG[t.h1_side]})", fontsize=12)
    fig.text(.06, .880, picture_gate.headline(sg, q.in_price, q.stop, q.target)
             + f"  [実験・AIの仮の決め方・売買未使用]  入る {q.in_utc:%Y-%m-%d %H:%M} UTC", fontsize=11,
             color="black" if ok else "#d00000")
    path = DOC / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    d, t, fr = col.build()
    pick = np.linspace(0, len(d) - 1, 24).round().astype(int)
    assert len(set(pick)) == 24
    for n, i in enumerate(pick):
        draw(f"H{n + 1:02d}", d.iloc[i], t.iloc[i], fr[d.side.iat[i]])
    print("pictures", len(list(DOC.glob("H*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("H*.png")))


if __name__ == "__main__":
    main()
