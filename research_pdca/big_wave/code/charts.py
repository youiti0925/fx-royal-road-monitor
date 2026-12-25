"""全部の場面(1回目の入り。選ばない)の見本の絵。判断の時より後の足は描かない。
上: 4時間足(山と谷の名前、斜めの線と端の点とタッチ、落とした線は薄く、転換の線の3つの時点、帯)
下: 15分足(型の点、ネック、抜けた足、入る所、損切り、利確、判断の足の形)
使い方: python charts.py --out <フォルダ>"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
import run16 as R
import record as Rc
import lines as L
import directions as D

FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
font_manager.fontManager.addfont(FONT)
plt.rcParams["font.family"] = font_manager.FontProperties(fname=FONT).get_name()


def bars_plot(ax, d, first):
    for i in range(first, len(d)):
        o, h, l, c = d.o.iat[i], d.h.iat[i], d.l.iat[i], d.c.iat[i]
        col = "#c0392b" if c >= o else "#2c5f8a"
        ax.vlines(i, l, h, color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-3), color=col))
    ax.set_xlim(first - 2, len(d) + 14)
    pos = np.linspace(first, len(d) - 1, 6).astype(int)
    ax.set_xticks(pos, [pd.Timestamp(d.t.iat[i]).strftime("%m/%d %H:%M") for i in pos], fontsize=8)


def wave_panel(ax, book, r, x):
    """4時間足。値段は実際の値。"""
    s = 1 if r.side == "long" else -1
    T = np.datetime64(pd.Timestamp(r.time))
    d, m = book.view(1, "H4", T), book.view(s, "H4", T)
    n = len(d)
    want = [n - 120]
    for role in ("support", "resistance"):
        if x["lines"][role]["final"] is not None:
            want.append(x["lines"][role]["final"]["a"] - 3)
    first = max(0, min(want + [int(r.wave_start_h4) - 5]), n - L.PERIOD - 5)
    bars_plot(ax, d, first)
    ax.axhspan(*sorted(s * np.array(x["zone"])), color="#f6c945", alpha=0.15)
    ax.set_ylim(d.l.iloc[first:].min() - 0.5, d.h.iloc[first:].max() + 0.5)
    for i, price, name in x["swings"]["H4"]:
        if i >= first:
            ax.annotate(name, (i, price), fontsize=9, ha="center", va="bottom" if price >= d.c.iat[i] else "top")
    # 売りは座標が反対なので、名前を実際の値段の上下に合わせる
    names = ("安値を結ぶ斜め線", "高値を結ぶ斜め線")[::s]
    for role, col, ja in (("support", "#1e8449", names[0]), ("resistance", "#7d3c98", names[1])):
        info = x["lines"][role]
        for c in info["all"]:
            ax.plot([c["a"], n - 1], [s * c["ya"], s * L.at(c, n - 1)], color=col, alpha=0.12, lw=0.8)
        line = info["final"]
        if line is not None:
            ax.plot([line["a"], n - 1], [s * line["ya"], s * L.at(line, n - 1)], color=col, lw=1.8, label=ja)
            price = m.l if role == "support" else m.h
            for e in (line["a"], line["b"]):
                ax.plot(e, s * price.iat[e], "o", ms=9, mfc="none", color=col)
            for t in line["touches"]:
                ax.plot(t, s * price.iat[t], "x", ms=8, color=col)
    for z in x["flips"]:
        ax.axhspan(*sorted((s * z["lo"], s * z["hi"])), color="#888888", alpha=0.3)
        for key, name in (("a", "①"), ("b", "①"), ("m", "②抜け"), ("r", "③反対の役目")):
            if z[key] >= first:
                ax.annotate(name, (z[key], s * z["hi"]), fontsize=10, color="black")
    if ax.get_legend_handles_labels()[0]:
        ax.legend(fontsize=9, loc="best")
    ax.set_title("4時間足(黄色=戻りの帯。丸=線の端の2点、×=タッチ、薄い線=落とした線)", fontsize=11)


def entry_panel(ax, book, r, x):
    T = np.datetime64(pd.Timestamp(r.time))
    d = book.view(1, "M15", T)
    points = [int(p) for p in (r.test1_i, r.low_i, r.low2_i) if p >= 0]
    first = max(0, min(points + [int(r.brk_i)]) - 40)
    bars_plot(ax, d, first)
    price = d.l if r.side == "long" else d.h
    for p in points:
        ax.plot(p, price.iat[p], "o", ms=10, mfc="none", color="black")
    for value, name, col, style in ((r.neck, "ネック", "black", "--"), (r.entry, "入る", "#d35400", "-"),
                                    (r.stop3, "損切り", "#c0392b", "-"), (r.g1, "利確", "#1e8449", "-")):
        ax.axhline(value, color=col, ls=style, lw=1.2)
        ax.text(len(d) + 1, value, f"{name} {value:.3f}", color=col, fontsize=10, va="bottom")
    ax.annotate("抜けた足", (int(r.brk_i), d.c.iat[int(r.brk_i)]), xytext=(-70, 25), textcoords="offset points",
                fontsize=10, arrowprops=dict(arrowstyle="->"))
    ax.annotate(f"判断の足: {x['candle']}", (len(d) - 1, r.entry), xytext=(-150, -35), textcoords="offset points",
                fontsize=10, arrowprops=dict(arrowstyle="->"))
    low, high = d.l.iloc[first:].min(), d.h.iloc[first:].max()
    ax.set_ylim(min(low, r.stop3, r.g1) - 0.2, max(high, r.stop3, r.g1) + 0.2)
    ax.set_title("15分足(丸=型の試し)。右端が判断の時。この後の足は描いていない", fontsize=11)


def dow_figure(book, r, x, path):  # CORE K13
    """4つの足の山と谷(向きを決めるのに使った物)と向き。判断の時までに閉じた足だけ。"""
    T = np.datetime64(pd.Timestamp(r.time))
    fig, axes = plt.subplots(4, 1, figsize=(12, 14), dpi=80)
    for ax, (tf, ja) in zip(axes, (("W", "週足"), ("D", "日足"), ("H4", "4時間足"), ("H1", "1時間足"))):
        d = book.view(1, tf, T)
        swings = x["swings"][tf]
        first = max(0, min([len(d) - 60] + [i - 3 for i, _, _ in swings]))
        bars_plot(ax, d, first)
        for i, price, name in swings:
            ax.plot(i, price, ".", color="black")
            ax.annotate(name, (i, price), fontsize=9, ha="center", va="bottom" if name in ("H", "HH", "LH") else "top")
        ax.set_title(f"{ja}: 向き {D.JA[x['dirs'][tf]]}(HH=高値が上がった LH=下がった HL=安値が上がった LL=下がった)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    out = Path(ap.parse_args().out) / "charts"
    out.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        book, _, d = Rc.load()
    for r in R.firsts(d).itertuples():
        x = Rc.one(book, r)
        fig, (a, b) = plt.subplots(2, 1, figsize=(12, 11), dpi=100)
        wave_panel(a, book, r, x)
        entry_panel(b, book, r, x)
        side = "買い" if r.side == "long" else "売り"
        fig.suptitle(f"場面{r.scene} {side} {r.time[:16]}(世界標準時)", fontsize=14)
        fig.tight_layout()
        fig.savefig(out / f"s{r.scene:02d}.png")
        plt.close(fig)
        dow_figure(book, r, x, out / f"s{r.scene:02d}_dow.png")
    print("charts", len(list(out.glob("*.png"))))


if __name__ == "__main__":
    main()
