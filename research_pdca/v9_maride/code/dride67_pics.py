"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride67 の state=入る を時刻順に等間隔で 24。右端 = 入る足(結果は描かない・読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride67_pics.py"""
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
DOC = p60.ROOT / "docs/research/v9_maride/dride67"


def select():
    d = pd.read_csv(sc.TAB / "dride67_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc_new"])
    d = d[d.state == "入る"].sort_values(["in_utc_new", "side"]).reset_index(drop=True)
    p = d.iloc[np.linspace(0, len(d) - 1, min(24, len(d))).round().astype(int)]
    p = p.merge(s66.scenes()[["side", "signal_utc", "box_dist_atr", "target"]].rename(columns={"target": "t0", "box_dist_atr": "d0"}), on=["side", "signal_utc"], how="left", validate="one_to_one")
    assert (p.target - p.t0).abs().max() < 1e-4
    p.insert(0, "name", [f"K{i + 1:02d}" for i in range(len(p))])
    return p


def draw(name, q, main, old, touch):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc_new)]
    assert past.index.max() < q.in_utc_new
    one = sc.side_px(past, q.side)
    v = pd.Series(dict(side=q.side, in_price=q.in_price, stop=q.stop, target=q.target))
    frames = []
    for rule, n, data in (("4h", 120, pd.concat([sc.side_px(old, q.side), one])), ("60min", 72, one), ("5min", None, one)):
        f = data.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        frames.append(f.iloc[-n:] if n else f[f.index >= q.signal_utc - 3 * sc.H])

    fig = plt.figure(figsize=(15, 14), dpi=90)
    titles = (f"4時間足 {s} 入るまでの20日分。青緑の線 = 20本平均",
              f"60分足 {s} 入るまでの3日分。黄色の帯 = 抜けた6本の箱、青緑 = 20本平均",
              f"5分足 {s} 合図の足の2時間前から入る足まで(UTC)。黄色 = 箱、橙の線 = 箱の上下の端、橙の丸 = 触れた足、紫の点線 = 合図の足の始まり")
    boxes = ([.06, .655, .82, .235], [.06, .35, .82, .255], [.06, .045, .82, .255])
    for i, (f, title, pos) in enumerate(zip(frames, titles, boxes)):
        ax = fig.add_axes(pos)
        p60.panel(ax, f, v, title)
        lo, hi = ax.get_ylim()
        ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
        ax.set_ylim(lo, hi)
        if i == 1:
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, name
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        if i == 2:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            ax.axvline(f.index.searchsorted(q.signal_utc - sc.H) - .5, color="#8030a0", lw=1.3, ls=":", zorder=2)
            for level, label in ((q.box_top, "箱の上"), (q.box_bot, "箱の下")):
                ax.axhline(level, color="#d07000", lw=1.1, zorder=2)
                ax.text(.5, level, f"{label} {level:.3f}", color="#a05000", fontsize=9, va="bottom", clip_on=True)
            k = f.index.get_loc(touch)
            y = f.Low.iloc[k] if sg > 0 else f.High.iloc[k]
            ax.plot(k, y, marker="o", ms=12, mfc="none", mec="#e07000", mew=2, zorder=5)
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)

    ok = picture_gate.check(sg, q.in_price, q.stop, q.target)[0]
    assert ok
    fig.text(.06, .975, f"{name}  {'買い' if sg > 0 else '売り'}(箱の端まで戻ってから入る形)   R {q.R_pips:.1f} pips   rr {q.rr:.2f}   "
                        f"合図から {int(q.minutes_from_signal)} 分   {q.in_utc_new:%Y-%m-%d %H:%M} UTC", fontsize=15)
    fig.text(.06, .948, picture_gate.headline(sg, q.in_price, q.stop, q.target)
             + "  [実験・AIの仮の決め方・売買未使用]  右端 = 入る足(その先は描いていない)", fontsize=12)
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
    p = select()
    m1, old = sc.load()
    for i in range(len(p)):
        q = p.iloc[i]
        sg_bars = sc.side_px(m1, q.side).resample("5min").agg(sc.AGG).dropna()
        src = next(x for x in s66.scenes().itertuples(index=False) if x.side == q.side and x.signal_utc == q.signal_utc)
        r, touch = s67.find(src, sg_bars, m1.AskClose, m1.BidClose)
        assert r["in_utc_new"] == q.in_utc_new
        draw(q["name"], q, m1, old, touch)
    with open(sc.TAB / "dride67_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictured state=入る rows of dride67_scenes.csv. No outcomes.\n")
        p[["name", "side", "in_utc_new"]].to_csv(fh, index=False)
    print("pictures", len(list(DOC.glob("K*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("K*.png")))


if __name__ == "__main__":
    main()
