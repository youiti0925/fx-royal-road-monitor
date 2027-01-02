"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
g で降りた回から乱数の種 20261231 で 24 回(勝ち負けで選ばない)。5 分足は降りた足(入り直しがあればその足)まで、それより先は描かない。
損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride74_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride74"
PURPLE, ORANGE = "#8a2be2", "#e07800"


def select():
    r = pd.read_csv(sc.TAB / "dride74_result.csv", comment="#", parse_dates=["in_utc", "g_exit_utc", "h_reentry_utc"])
    s = pd.read_csv(sc.TAB / "dride74_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    keep = ["side", "in_utc", "g_reason", "g_pips", "g_minutes", "g_exit_utc", "h_reentry_utc", "h_reentry_price", "h_stop"]
    p = s.merge(r[keep], on=["side", "in_utc"])
    p = p[p.g_reason == "box"].sort_values(["in_utc", "side"]).reset_index(drop=True)
    total = len(p)
    if total > 24:
        p = p.iloc[np.sort(np.random.default_rng(20261231).choice(total, 24, replace=False))].reset_index(drop=True)
    p.insert(0, "name", [f"R{i + 1:02d}" for i in range(len(p))])
    return p, total


def panel(ax, f, levels):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    lo, hi = min([l.min()] + [v[0] for v in levels]), max([h.max()] + [v[0] for v in levels])
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.16)
    last = -1
    for val, color, ls, lw, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
        last = max(min((val - lo) / (hi - lo), .95), last + .075)
        ax.text(1.004, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")


def mark(ax, f, when, text, high, step=20, color=PURPLE):
    i = f.index.searchsorted(when, side="right") - 1
    y = f.High.iat[i] if high else f.Low.iat[i]
    ax.annotate(text, (i, y), xytext=(0, step if high else -step), textcoords="offset points", ha="center", va="center",
                fontsize=12, color=color, arrowprops=dict(arrowstyle="->", color=color, lw=1), zorder=9)


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    again = pd.notna(q.h_reentry_utc)
    stop_at = q.h_reentry_utc if again else q.g_exit_utc
    before = sc.side_px(main.iloc[:main.index.searchsorted(q.in_utc)], q.side)
    after = sc.side_px(main.iloc[:main.index.searchsorted(stop_at)], q.side)
    assert after.index.max() < stop_at
    f5 = after.resample("5min").agg(sc.AGG).dropna()
    f5 = f5.iloc[max(f5.index.searchsorted(q.in_utc) - 60, 0):]
    brk = q.signal_utc - sc.H
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.t2)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", 1.2, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}")]
    extra = [(q.h_stop, ORANGE, "--", 1.2, f"再の損切り {q.h_stop:.3f}")] if again else []
    spec = (("4h", 120, pd.concat([sc.side_px(old, q.side), before]), f"4時間足 {s} 120本(入る前まで)。紫 = 線、青緑 = 20本平均"),
            ("60min", 120, before, f"60分足 {s} 120本(入る前まで)。黄色 = 抜けた6本の箱、紫 = 線、青緑 = 20本平均"),
            ("5min", None, None, f"5分足 {s}。入る60本前から {'入り直した足' if again else '降りた足'}まで。黄色 = 箱。降 = g で降りた足、再 = 入り直した足"))
    boxes = ([.06, .665, .80, .23], [.06, .375, .80, .235], [.06, .045, .80, .275])
    fig = plt.figure(figsize=(15, 14), dpi=90)
    for i, ((rule, n, data, title), pos) in enumerate(zip(spec, boxes)):
        ax = fig.add_axes(pos)
        if i < 2:
            f = data.resample(rule).agg(sc.AGG).dropna()
            f["sma"] = f.Close.rolling(20).mean()
            f = f.iloc[-n:]
            panel(ax, f, levels)
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
            ax.plot(len(f) - 1, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
            if i == 1:
                idx = np.flatnonzero(f.index < brk)[-6:]
                assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
                ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        else:
            f = f5
            panel(ax, f, levels + extra)
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            k = f.index.searchsorted(q.in_utc) - 1
            ax.plot(k, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
            ax.axvline(k + .5, color="black", lw=.8, ls=":", zorder=1)
            exit_bar = q.g_exit_utc - sc.FIVE
            ax.plot(f.index.searchsorted(exit_bar), f.Close.at[exit_bar], marker="x", ms=10, mew=2.5, color="black", ls="", zorder=8)
            mark(ax, f, exit_bar, "降", sg < 0)
            if again:
                bar = q.h_reentry_utc - sc.FIVE
                ax.plot(f.index.searchsorted(bar), q.h_reentry_price, marker="^" if sg > 0 else "v", ms=10, color=ORANGE, ls="", zorder=8)
                mark(ax, f, bar, "再", sg > 0, color=ORANGE)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)
    fig.text(.06, .968, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}   入って {int(q.g_minutes)} 分で降りた、"
             f"降りた時 {q.g_pips:+.1f} pips、入り直し {'あり' if again else 'なし'}", fontsize=15)
    text = picture_gate.headline(sg, q.in_price, q.stop, q.t2)
    if again:
        r2 = sg * (q.h_reentry_price - q.h_stop)
        text += "   再: " + picture_gate.headline(sg, q.h_reentry_price, q.h_stop, round(q.h_reentry_price + sg * 2 * r2, 5))
    fig.text(.06, .94, text, fontsize=13)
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
    p, total = select()
    first, last = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(p))
    m1, old = sc.load()
    for i in range(first - 1, min(last, len(p))):
        draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride74_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 24 of the box exits, seed 20261231, time order. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    print("box exits", total, "| key", len(p), p.side.value_counts().to_dict(), "| pictures", len(list(DOC.glob("R*.png"))))
    print("entry inside box", p.name[p.entry_to_line_pips <= 0].tolist(), "| exit<=10min", p.name[p.g_minutes <= 10].tolist())
    print("re-entry", int(p.h_reentry_utc.notna().sum()), "| stop<5", p.name[p.R_pips < 5].tolist())


if __name__ == "__main__":
    main()
