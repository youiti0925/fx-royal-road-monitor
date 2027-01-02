"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride70 の state=ok を時刻順に等間隔で 48。右端 = 入る足(結果は描かない・読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride70_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride70"


def select():
    d = pd.read_csv(sc.TAB / "dride70_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    d = d[d.state == "ok"].sort_values(["in_utc", "side"]).reset_index(drop=True)
    p = d.iloc[np.linspace(0, len(d) - 1, min(48, len(d))).round().astype(int)].reset_index(drop=True)
    p.insert(0, "name", [f"M{i + 1:02d}" for i in range(len(p))])
    return p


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
    boxes = ([.06, .665, .82, .235], [.06, .36, .82, .255], [.06, .045, .82, .265])
    for i, ((rule, n, data, title), pos) in enumerate(zip(spec, boxes)):
        f = data.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        f = f.iloc[-n:]
        ax = fig.add_axes(pos)
        p60.panel(ax, f, q, title)
        if i < 2:
            lo, hi = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lo, hi)
        if i == 1:
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        if i == 2:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)
    fig.text(.06, .968, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}", fontsize=16)
    fig.text(.06, .94, picture_gate.headline(sg, q.in_price, q.stop, q.target), fontsize=13)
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
    for i in range(first - 1, last):
        draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride70_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictured state=ok rows of dride70_scenes.csv. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    print("pictures", len(list(DOC.glob("M*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("M*.png")))


if __name__ == "__main__":
    main()
