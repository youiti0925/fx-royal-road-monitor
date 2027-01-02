"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方・実験。
dride60_scenes.csv の rr>=2 の場面を in_utc 順に並べ、等しい間隔で 24。入った足より右は描かない。結果の表は読まない。
  python -B research_pdca/v9_maride/code/dride60_pics.py [始め 終わり]"""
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
import dride60_scenes as sc  # noqa: E402

plt.rcParams["font.family"] = "IPAGothic"
DOC = ROOT / "docs/research/v9_maride/dride60"


def select():
    d = pd.read_csv(sc.TAB / "dride60_scenes.csv", comment="#", parse_dates=["in_utc", "signal_utc"])
    d = d[(d.status == "ok") & (d.rr >= 2)].sort_values(["in_utc", "side"]).reset_index(drop=True)
    p = d.iloc[np.linspace(0, len(d) - 1, 24).round().astype(int)].copy()
    assert not p.index.duplicated().any()
    p.insert(0, "name", [f"B{i + 1:02d}" for i in range(len(p))])
    print("pool rr>=2", len(d), "-> 24")
    return p


def panel(ax, f, q, title):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in sc.AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .002), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    lo, hi = min(l.min(), q.in_price, q.stop), max(h.max(), q.in_price, q.stop)
    lo, hi = min(lo, q.target), max(hi, q.target)
    span = hi - lo
    lo, hi = lo - span * .09, hi + span * .09
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.16)
    levels = [(q.in_price, "black", "-", f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.target)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", f"損切り {q.stop:.3f}"),
              (q.target, "#008a2e", "--", f"利確 {q.target:.3f}")]
    last = -1
    for val, color, ls, text in sorted(levels, key=lambda v: v[0]):
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        last = max((val - lo) / (hi - lo), last + .075)
        ax.text(1.004, last, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    ax.plot(n - 1, q.in_price, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    ax.axvline(n - .5, color="black", lw=.8, ls=":", zorder=1)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc)]  # 入る時より前の 1 分足だけ
    assert past.index.max() < q.in_utc
    one = sc.side_px(past, q.side)
    long = pd.concat([sc.side_px(old, q.side), one])
    h4 = long.resample("4h").agg(sc.AGG).dropna()
    sma = h4.Close.rolling(20).mean()
    h4 = h4.iloc[-120:]
    h1 = one.resample("60min").agg(sc.AGG).dropna().iloc[-72:]
    m5 = one.resample("5min").agg(sc.AGG).dropna().iloc[-72:]

    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .655, .82, .24])
    panel(ax, h4, q, f"4時間足 {s} 入るまでの20日分(120本)。青緑の線 = 20本平均")
    ax.plot(np.arange(len(h4)), sma.loc[h4.index], color="#008b8b", lw=1.5, zorder=2.5)
    ticks = list(range(0, len(h4), 12))
    ax.set_xticks(ticks, [f"{h4.index[i]:%m/%d}" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .35, .82, .255])
    panel(ax, h1, q, f"60分足 {s} 入るまでの3日分(72本)。黄色の帯 = 横ばいの6本")
    idx = np.flatnonzero((h1.index >= q.signal_utc - 7 * sc.H - pd.Timedelta("4D")) & (h1.index < q.signal_utc - sc.H))[-6:]
    assert abs(h1.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(h1.Low.iloc[idx].min() - q.box_bot) < 1e-4, q.name_
    ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
    ticks = list(range(0, len(h1), 8))
    ax.set_xticks(ticks, [f"{h1.index[i]:%m/%d %H}時" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .045, .82, .255])
    panel(ax, m5, q, f"5分足 {s} 入るまでの6時間(時刻 UTC)")
    ticks = [i for i, t in enumerate(m5.index) if t.minute == 0]
    ax.set_xticks(ticks, [f"{m5.index[i]:%H:%M}" for i in ticks], fontsize=9)

    ok = picture_gate.check(sg, q.in_price, q.stop, q.target)[0]
    fig.text(.06, .975, f"{q.name_}  {'買い' if sg > 0 else '売り'}   R {q.R_pips:.1f} pips   rr {q.rr:.2f}   "
                        f"{q.in_utc:%Y-%m-%d %H:%M} UTC", fontsize=16)
    fig.text(.06, .948, picture_gate.headline(sg, q.in_price, q.stop, q.target)
             + "  [実験・AIの仮の決め方・売買未使用]  右端 = 入る足(その先は描いていない)",
             fontsize=12, color="black" if ok else "#d00000")
    path = DOC / f"{q.name_}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name_, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1, old = sc.load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        draw(q, m1, old)
    with open(sc.TAB / "dride60_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at in_utc. rr>=2 rows of dride60_scenes.csv in in_utc "
                 "order, 24 evenly spaced. No result columns.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    files = list(DOC.glob("B*.png"))
    print("pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
