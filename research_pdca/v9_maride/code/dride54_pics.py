"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride54_after.py の回を、入った後まで見える絵にする(後から見る絵)。
  python -B research_pdca/v9_maride/code/dride54_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import picture_gate  # noqa: E402
import dride41_pics as base  # noqa: E402  (matplotlib の設定と load)
import dride54_after as tab  # noqa: E402

plt, Image, AGG = base.plt, base.Image, base.AGG
DOC = ROOT / "docs/research/v9_maride/dride54"
M, H, FIVE = pd.Timedelta("1min"), pd.Timedelta("1h"), pd.Timedelta("5min")


def panel(ax, f, q, title, step, marks):
    n, x = len(f), np.arange(len(f))
    o, h, l, c = (f[k].to_numpy() for k in AGG)
    col = np.where(c >= o, "#e06060", "#4070c0")
    ax.vlines(x, l, h, colors=col, lw=.8, zorder=3)
    ax.bar(x, np.maximum(np.abs(c - o), .001), .7, np.minimum(o, c), color=col, zorder=3)
    sg = 1 if q.side == "BUY" else -1
    e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
    lo, hi = min(l.min(), e, stop, tgt), max(h.max(), e, stop, tgt)
    span = hi - lo
    lo, hi = lo - span * .1, hi + span * .1
    ax.set_ylim(lo, hi)
    ax.set_xlim(-1.5, n * 1.2)
    levels = [(e, "black", "-", f"{picture_gate.entry_label(sg, e, stop, tgt)} {e:.3f}"),
              (float(q.range_top), "#a07000", ":", f"レンジ上 {float(q.range_top):.3f}"),
              (float(q.range_bot), "#a07000", ":", f"レンジ下 {float(q.range_bot):.3f}"),
              (stop, "#d00000", "--", f"損切り {stop:.3f}"),
              (tgt, "#008a2e", "--", f"利確 {tgt:.3f}")]
    shown = sorted((v for v in levels if lo <= v[0] <= hi), key=lambda v: v[0])
    places, last = [], -1
    for v in shown:
        last = max((v[0] - lo) / (hi - lo), last + .08)
        places.append(last)
    for (val, color, ls, text), place in zip(shown, places):
        ax.axhline(val, color=color, ls=ls, lw=1.2, zorder=2)
        ax.text(1.005, place, text, color=color, fontsize=10, va="center", transform=ax.transAxes)

    def at(t):
        return f.index.searchsorted(t, side="right") - 1

    at_entry = pd.Timestamp(q.entry_utc)
    i = at(at_entry - M)
    ax.plot(i, e, marker="^" if sg > 0 else "v", ms=10, color="black", ls="", zorder=8)
    ax.axvline(i + .5, color="black", lw=.9, ls=":", zorder=1)
    if marks["exit"] < f.index[-1] + step:
        ax.plot(at(marks["exit"]), float(q.out_price), marker="X", ms=11, color="#8030a0", mec="white", ls="", zorder=9)
    ax.ticklabel_format(axis="y", useOffset=False, style="plain")
    ax.set_title(title, fontsize=11, loc="left")
    return at


def draw(q, m1, data):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    x = data[q.side]
    at = pd.Timestamp(q.entry_utc)
    r, marks = tab.after(q, x)
    a = x.index.searchsorted(at)
    long = x.iloc[max(a - 60 * 24 * 60, 0):x.index.searchsorted(at + 5 * 24 * H)]
    h1 = long.resample("60min").agg(AGG).dropna()
    k = h1.index.searchsorted(at)  # 入る足の時間より後に始まる最初の足
    h1 = h1.iloc[k - 72:k + 24]
    h4 = long.resample("4h").agg(AGG).dropna()
    sma = h4.Close.rolling(20).mean()
    ends = h4.index + 4 * H  # その時までに終わった 4 時間足の平均だけ
    line = [sma.iat[p] if (p := ends.searchsorted(t + H, side="right") - 1) >= 0 else np.nan for t in h1.index]
    five = x[(x.index >= at - 3 * H) & (x.index < at + 8 * H)].resample("5min").agg(AGG).dropna()
    one = x[(x.index >= at - 30 * M) & (x.index < at + 90 * M)]

    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .655, .81, .24])
    panel(ax, h1, q, f"60分足 {s} 入る3日前から1日後。青緑の線 = 4時間足の20本平均(その時までに終わった足)", H, marks)
    ax.plot(np.arange(len(h1)), line, color="#008b8b", lw=1.6, zorder=4)
    lo, hi = ax.get_ylim()
    ax.set_ylim(min(lo, np.nanmin(line)), max(hi, np.nanmax(line)))
    ticks = list(range(0, len(h1), 12))
    ax.set_xticks(ticks, [f"{h1.index[i]:%m/%d %H}時" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .35, .81, .255])
    pos = panel(ax, five, q, f"5分足 {s} 入る3時間前から8時間後(時刻 UTC)", FIVE, marks)
    lo, hi = ax.get_ylim()
    e = float(q.entry_price)
    if marks["worst"] is not None:
        i = pos(marks["worst"])
        worst = e - sg * r["max_against_pips_8h"] * .01
        ax.set_ylim(min(lo, worst - (hi - lo) * .1), max(hi, worst + (hi - lo) * .1))
        ax.plot(i, worst, marker="o", ms=10, mfc="none", mec="#d00000", mew=2, ls="", zorder=9)
        ax.annotate(f"一番逆: 入る値段から {r['max_against_pips_8h']:.1f} pips({r['minutes_to_max_against']}分後)", (i, worst),
                    xytext=(8, -16 * sg), textcoords="offset points", color="#d00000", fontsize=10, zorder=10,
                    bbox=dict(fc="white", ec="#d00000", alpha=.85, pad=2))
    if marks["back"] is not None:
        i = pos(marks["back"])
        ax.plot(i, e, marker="D", ms=8, color="#0060ff", mec="white", ls="", zorder=9)
        ax.annotate(f"入る値段に戻った({r['minutes_to_return']}分後)", (i, e), xytext=(8, 14 * sg), textcoords="offset points",
                    color="#0060ff", fontsize=10, zorder=10, bbox=dict(fc="white", ec="#0060ff", alpha=.85, pad=2))
    ticks = [i for i, t in enumerate(five.index) if t.minute == 0]
    ax.set_xticks(ticks, [f"{five.index[i]:%H:%M}" for i in ticks], fontsize=9)

    ax = fig.add_axes([.06, .045, .81, .255])
    panel(ax, one, q, f"1分足 {s} 入る30分前から90分後(時刻 UTC)", M, marks)
    ticks = [i for i, t in enumerate(one.index) if t.minute % 10 == 0]
    ax.set_xticks(ticks, [f"{one.index[i]:%H:%M}" for i in ticks], fontsize=9)

    stop, tgt = float(q.stop_price), float(q.target_price)
    ok = picture_gate.check(sg, e, stop, tgt)[0]
    why = dict(stop="損切り", target="利確", life_end="8時間の時間切れ")[q.reason]
    fig.text(.06, .975, f"{q.name_}({q.q_name})  {'買い' if sg > 0 else '売り'}   出口: {why} {float(q.real_pips):+.1f} pips"
                        f"(差を引いた後、{r['minutes_to_exit']}分後)", fontsize=16)
    fig.text(.06, .948, picture_gate.headline(sg, e, stop, tgt) + "  [実験・AIの仮定・売買未使用]  後から見る絵(入った後が見える)。×印 = 出口",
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
    d = tab.chosen()
    qn = pd.read_csv(base.TAB / "dride53_key.csv", comment="#", dtype=str).rename(columns={"name": "q_name"})
    p = d.merge(qn, on=tab.KEY, how="left", validate="one_to_one")
    assert p.q_name.notna().all()
    p.insert(0, "name_", [f"W{i + 1:02d}" for i in range(len(p))])
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = base.load()
    data = tab.sides(m1)
    for q in p.iloc[a:b].itertuples(index=False):
        draw(q, m1, data)
    with open(base.TAB / "dride54_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-ENTRY pictures (result visible). The 40 entries of the 97 "
                 "with h4_sma20_slope_pips > 4.5, in entry_utc order. q_name = picture in dride53.\n")
        p.rename(columns={"name_": "name"})[["name"] + tab.KEY + ["q_name"]].to_csv(fh, index=False)
    files = list(DOC.glob("W*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
