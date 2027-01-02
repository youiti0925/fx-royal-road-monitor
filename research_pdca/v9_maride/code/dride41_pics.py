"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride41_entries.csv の rng_rule=40 で rr>=2 の別々の入りを、入る時刻順に k 個おき(最大 48 枚)に取り、RandomState(41) で混ぜる。
未来を隠した絵: 足は entry_utc より前の 1 分足だけから作る。出口・結果の列は読み込まない。日付は書かない。
  python -B research_pdca/v9_maride/code/dride41_pics.py [始め 終わり]"""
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
from dride33_horizon import load  # noqa: E402  (>=2024-02-01 は読んですぐ捨てる)

plt.rcParams["font.family"] = "IPAGothic"
TAB = ROOT / "research_pdca/v9_maride/tables"
DOC = ROOT / "docs/research/v9_maride/dride41"
AGG = {"Open": "first", "High": "max", "Low": "min", "Close": "last"}
# 出口・結果の列はここに入れない
COLS = ["row", "N", "scene_side", "side", "rng_rule", "entry_utc", "entry_price", "stop_price", "stop_pips",
        "target_price", "target_pips", "rr", "range_top", "range_bot", "line"]


def select():
    t = pd.read_csv(TAB / "dride41_entries.csv", comment="#", usecols=COLS, parse_dates=["entry_utc"])
    t = t[t.rng_rule == 40].sort_values(["entry_utc", "row", "N"]).drop_duplicates(["side", "entry_utc", "stop_price"])
    ok = [r.target_pips > 0 and picture_gate.check(1 if r.side == "BUY" else -1, r.entry_price, r.stop_price,
                                                   r.target_price)[0] for r in t.itertuples()]
    t = t[ok]
    k = max(-(-len(t) // 48), 1)
    p = t.iloc[::k]
    p = p.iloc[np.random.RandomState(41).permutation(len(p))].copy()
    p.insert(0, "name", [f"F{i + 1:02d}" for i in range(len(p))])
    print("distinct rr>=2", len(t), "every", k, "->", len(p))
    return p


def panel(ax, f, q, title):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    lo = min(l.min(), q.entry_price, q.stop_price, q.target_price)
    hi = max(h.max(), q.entry_price, q.stop_price, q.target_price)
    span = hi - lo
    lo, hi = lo - span * .1, hi + span * .1
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 4 / 3)
    enter = picture_gate.entry_label(sg, q.entry_price, q.stop_price, q.target_price)
    levels = [(q.entry_price, "black", "-", f"{enter} {q.entry_price:.3f}"),
              (q.line, "#8030a0", "-.", f"場面の線 {q.line:.3f}"),
              (q.range_top, "#a07000", ":", f"レンジ上 {q.range_top:.3f}"),
              (q.range_bot, "#a07000", ":", f"レンジ下 {q.range_bot:.3f}"),
              (q.stop_price, "#d00000", "--", f"損切り {q.stop_price:.3f}"),
              (q.target_price, "#008a2e", "--", f"利確 {q.target_price:.3f}")]
    shown = sorted((v for v in levels if lo <= v[0] <= hi), key=lambda v: v[0])
    places, last = [], -1
    for v in shown:                                   # 右の字が重ならないように上へずらす
        last = max((v[0] - lo) / (hi - lo), last + .075)
        places.append(last)
    over = max(places[-1] - 1, 0)
    for i in range(len(places) - 1, -1, -1):
        places[i] = min(places[i], (places[i] - over) if i == len(places) - 1 else places[i + 1] - .075)
    for (val, color, ls, text), place in zip(shown, places):
        ax.axhline(val, color=color, ls=ls, lw=1.3, zorder=2)
        ax.text(1.005, place, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
    ax.plot(n - 1, q.entry_price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=8)
    ax.axvline(n - .5, color="black", lw=.8, ls=":", zorder=1)
    if not lo <= q.line <= hi:
        title += f"  (場面の線 {q.line:.3f} はこの枠の外)"
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")


def draw(q, m1):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = m1.iloc[m1.index.searchsorted(q.entry_utc - pd.Timedelta("12D")):m1.index.searchsorted(q.entry_utc)]
    assert past.index.max() < q.entry_utc
    one = past[[s + k for k in AGG]].set_axis(list(AGG), axis=1)
    h1 = one.resample("60min").agg(AGG).dropna().iloc[-72:]
    five = one.resample("5min").agg(AGG).dropna().iloc[-72:]
    one = one.iloc[-60:]
    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .655, .82, .24])
    panel(ax, h1, q, f"60分足 {s} 入るまでの3日(72本)")
    ticks = [i for i in (len(h1) - 1 - d for d in (71, 48, 24, 0)) if i >= 0]
    ax.set_xticks(ticks, ["入る時" if i == len(h1) - 1 else f"-{round((len(h1) - 1 - i) / 24)}日" for i in ticks])
    for rect, f, step, title in (([.06, .35, .82, .255], five, 6, f"5分足 {s} 入るまでの6時間(時刻 UTC)"),
                                 ([.06, .045, .82, .255], one, 5, f"1分足 {s} 入るまでの60分(時刻 UTC)")):
        ax = fig.add_axes(rect)
        panel(ax, f, q, title)
        minutes = 30 if step == 6 else 10
        ticks = [i for i, t in enumerate(f.index) if t.minute % minutes == 0][::1 if step == 5 else 1]
        ax.set_xticks(ticks, [f"{f.index[i]:%H:%M}" for i in ticks], fontsize=9)
    ok = picture_gate.check(sg, q.entry_price, q.stop_price, q.target_price)[0]
    fig.text(.06, .975, f"{q.name_}  {'買い' if sg > 0 else '売り'}   損切り {q.stop_pips:.1f} pips   "
                        f"利確 {q.target_pips:.1f} pips   倍率 {q.rr:.2f}", fontsize=16)
    fig.text(.06, .948, picture_gate.headline(sg, q.entry_price, q.stop_price, q.target_price)
             + "  [実験・AIの仮定・売買未使用]  右端 = 入る足(その先は描いていない)",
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
    m1 = load()
    for q in p.rename(columns={"name": "name_"}).iloc[a:b].itertuples(index=False):
        draw(q, m1)
    with open(TAB / "dride41_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictures cut at entry_utc. rng_rule=40, rr>=2, distinct "
                 "(side+entry_utc+stop_price) entries of dride41_entries.csv in entry_utc order, every k-th (at most 48), "
                 "shuffled with RandomState(41). Join on row,N,rng_rule,side,entry_utc.\n")
        p[["name", "row", "N", "scene_side", "side", "rng_rule", "entry_utc"]].to_csv(fh, index=False)
    files = list(DOC.glob("F*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
