"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride75 の入った回から乱数の種 20261231 で 24 回。入る足まで(結果は描かない・読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride75_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
DOC = p74.p60.ROOT / "docs/research/v9_maride/dride75"
GRAY = "#808080"


def select():
    d = pd.read_csv(sc.TAB / "dride75_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc", "orig_in_utc"])
    p = d[d.state == "入った"].sort_values(["in_utc", "side"]).reset_index(drop=True)
    total = len(p)
    if total > 24:
        p = p.iloc[np.sort(np.random.default_rng(20261231).choice(total, 24, replace=False))].reset_index(drop=True)
    p.insert(0, "name", [f"S{i + 1:02d}" for i in range(len(p))])
    return p, total


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc)]
    assert past.index.max() < q.in_utc
    one = sc.side_px(past, q.side)
    brk = q.signal_utc - sc.H
    f5 = one.resample("5min").agg(sc.AGG).dropna()
    f5 = f5.iloc[max(f5.index.searchsorted(q.orig_in_utc) - 60, 0):]
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.t2)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", 1.2, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}")]
    spec = (("4h", 120, pd.concat([sc.side_px(old, q.side), one]), f"4時間足 {s} 120本。紫 = 線、青緑 = 20本平均"),
            ("60min", 120, one, f"60分足 {s} 120本。黄色 = 抜けた6本の箱、紫 = 線、青緑 = 20本平均"),
            ("5min", None, None, f"5分足 {s}。元の入る60本前から新しい入る足まで。黄色 = 箱、灰色の三角 = 元の入る所、灰色の点線 = 越えるのを待った高値(売りは安値)"))
    boxes = ([.06, .665, .80, .23], [.06, .375, .80, .235], [.06, .045, .80, .275])
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((rule, n, data, title), pos) in enumerate(zip(spec, boxes)):
        ax = fig.add_axes(pos)
        if i < 2:
            f = data.resample(rule).agg(sc.AGG).dropna()
            f["sma"] = f.Close.rolling(20).mean()
            f = f.iloc[-n:]
            p74.panel(ax, f, levels)
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
            if i == 1:
                idx = np.flatnonzero(f.index < brk)[-6:]
                assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
                ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        else:
            f = f5
            p74.panel(ax, f, levels)
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            ax.axhline(q.ref_high_low, color=GRAY, ls=":", lw=1.4, zorder=2)
            ax.axvline(f.index.searchsorted(q.orig_in_utc) - .5, color=GRAY, lw=.8, ls=":", zorder=1)
        ko = f.index.searchsorted(q.orig_in_utc - sc.M, side="right") - 1
        ax.plot(ko, q.orig_in_price, marker=mk, ms=11, color=GRAY, ls="", zorder=7)
        ax.plot(len(f) - 1, q.in_price, marker=mk, ms=10, color="black", ls="", zorder=8)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)
    ok, risk, gain, rr = picture_gate.check(sg, q.in_price, q.stop, q.t2)
    fig.text(.06, .968, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}   損切り {risk} pips / 利確 {gain} pips / "
             f"線からの離れ {q.line_to_entry_pips:+.1f} pips / 待った {int(q.wait_min)} 分", fontsize=15)
    fig.text(.06, .94, picture_gate.headline(sg, q.in_price, q.stop, q.t2), fontsize=13)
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
    m1, old = sc.load()
    for i in range(len(p)):
        draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride75_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 24 of the entries, seed 20261231, time order. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    R = p.R_pips.astype(float)
    print("entered", total, "| key", len(p), p.side.value_counts().to_dict(), "| pictures", len(list(DOC.glob("S*.png"))))
    print("stop<5", p.name[R < 5].tolist(), "| stop>20", p.name[R > 20].tolist())
    print("line>=20", p.name[p.line_to_entry_pips >= 20].tolist(), "| stop inside box", p.name[p.stop_vs_line_pips < 0].tolist())
    print("wait>=180", p.name[p.wait_min >= 180].tolist(), "| wait<=10", p.name[p.wait_min <= 10].tolist(), "| push<=0", p.name[p.push_pips <= 0].tolist())


if __name__ == "__main__":
    main()
