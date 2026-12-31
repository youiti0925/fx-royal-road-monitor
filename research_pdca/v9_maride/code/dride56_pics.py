"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮定。
dride56 の 321 回を entry_utc 順に並べて 13 行おきに 24 回(結果では選ばない)。dride55_pics と同じ 3 段に、
1 倍・1.5 倍・2 倍の線と X0・B10・T5・H10 の出口の印を足した、後から見る絵。
  python -B research_pdca/v9_maride/code/dride56_pics.py [始め 終わり]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import dride54_pics as p54  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride56_exits as tab  # noqa: E402

plt, Image, AGG = p54.plt, p54.Image, p54.AGG
DOC = p54.ROOT / "docs/research/v9_maride/dride56"
M, H, FIVE = p54.M, p54.H, p54.FIVE
NEVER = pd.Timestamp("2100-01-01")  # panel の元の出口の印は使わない
STYLE = {"X0": ("X", "#202020", 15, "X0 元のまま"), "B10": ("s", "#ff8c00", 11, "B10 1倍で建値へ"),
         "T5": ("^", "#8030a0", 10, "T5 5分の山谷へ追う"), "H10": ("o", "#0090d0", 8, "H10 半分降り(小さい丸=1倍の半分)")}


def extras(ax, pos, f, q, res, step):
    sg = 1 if q.side == "BUY" else -1
    e, R = float(q.entry_price), float(q.stop_pips) * .01
    for k in (1.0, 1.5, 2.0):
        y = e + sg * k * R
        ax.axhline(y, color="#60a060", lw=.8, ls=(0, (2, 4)), zorder=1.5)
        ax.text(.004, y, f"{k:g}倍", color="#407040", fontsize=9, va="bottom", transform=ax.get_yaxis_transform(), zorder=7)

    def mark(when, price, name, size=None):
        marker, color, ms, _ = STYLE[name]
        if f.index[0] <= when < f.index[-1] + step:
            ax.plot(pos(when), price, marker=marker, ms=size or ms, color=color, mec="white", ls="", zorder=9 + (name != "X0"))

    for name in STYLE:
        mark(res[name]["at"], res[name]["price"], name)
    if "half_price" in res["H10"]:
        mark(res["H10"]["half_at"], res["H10"]["half_price"], "H10", 6)


def draw(q, m1, data):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    at = pd.Timestamp(q.entry_utc)
    res, info = tab.trade(q, data)
    x = m1[[s + k for k in AGG]].set_axis(list(AGG), axis=1)
    a = x.index.searchsorted(at)
    long = x.iloc[max(a - 60 * 24 * 60, 0):x.index.searchsorted(at + 5 * 24 * H)]
    h1 = long.resample("60min").agg(AGG).dropna()
    k = h1.index.searchsorted(at)
    h1 = h1.iloc[k - 72:k + 24]
    h4 = long.resample("4h").agg(AGG).dropna()
    sma = h4.Close.rolling(20).mean()
    ends = h4.index + 4 * H
    line = [sma.iat[p] if (p := ends.searchsorted(t + H, side="right") - 1) >= 0 else np.nan for t in h1.index]
    five = x[(x.index >= at - 3 * H) & (x.index < at + 8 * H)].resample("5min").agg(AGG).dropna()
    one = x[(x.index >= at - 30 * M) & (x.index < at + 90 * M)]
    marks = dict(exit=NEVER)

    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .645, .81, .235])
    p54.panel(ax, h1, q, f"60分足 {s} 入る3日前から1日後。青緑の線 = 4時間足の20本平均", H, marks)
    ax.plot(np.arange(len(h1)), line, color="#008b8b", lw=1.6, zorder=4)
    lo, hi = ax.get_ylim()
    ax.set_ylim(min(lo, np.nanmin(line)), max(hi, np.nanmax(line)))
    ticks = list(range(0, len(h1), 12))
    ax.set_xticks(ticks, [f"{h1.index[i]:%m/%d %H}時" for i in ticks], fontsize=8)

    ax = fig.add_axes([.06, .345, .81, .25])
    pos = p54.panel(ax, five, q, f"5分足 {s} 入る3時間前から8時間後(時刻 UTC)。点線 = 損切り幅の 1・1.5・2 倍", FIVE, marks)
    extras(ax, pos, five, q, res, FIVE)
    ticks = [i for i, t in enumerate(five.index) if t.minute == 0]
    ax.set_xticks(ticks, [f"{five.index[i]:%H:%M}" for i in ticks], fontsize=9)

    ax = fig.add_axes([.06, .045, .81, .25])
    pos = p54.panel(ax, one, q, f"1分足 {s} 入る30分前から90分後(時刻 UTC。これより後の出口は上の5分足)", M, marks)
    extras(ax, pos, one, q, res, M)
    ticks = [i for i, t in enumerate(one.index) if t.minute % 10 == 0]
    ax.set_xticks(ticks, [f"{one.index[i]:%H:%M}" for i in ticks], fontsize=9)

    e, stop, tgt = float(q.entry_price), float(q.stop_price), float(q.target_price)
    ok = picture_gate.check(sg, e, stop, tgt)[0]
    why = {"stop": "損切り", "target": "利確", "life_end": "時間切れ", "be_stop": "建値", "trail_stop": "追った損切り"}

    def word(r):
        return ("半分1倍+" + why[r[3:]]) if r.startswith("1R+") else why[r]

    fig.text(.06, .977, f"{q.name}  {'買い' if sg > 0 else '売り'}   損切り幅 {float(q.stop_pips):.1f} pips", fontsize=16)
    fig.text(.06, .953, "   ".join(f"{v} {res[v]['pips']:+.1f}({word(res[v]['reason'])}・{res[v]['min']}分)" for v in STYLE),
             fontsize=12)
    fig.text(.06, .931, picture_gate.headline(sg, e, stop, tgt) + "  [実験・AIの仮定・売買未使用]  後から見る絵。pips は差を引いた後",
             fontsize=11, color="black" if ok else "#d00000")
    fig.legend(handles=[Line2D([], [], marker=m, color=c, ls="", ms=9, label=t) for m, c, _, t in STYLE.values()],
               loc="upper left", bbox_to_anchor=(.055, .925), ncol=4, fontsize=10, frameon=False)
    path = DOC / f"{q.name}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000, (q.name, path.stat().st_size)


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    d = tab.all321()
    d = d.assign(t=pd.to_datetime(d.entry_utc), r=d.row.astype(int)).sort_values(["t", "r", "N"]).drop(columns=["t", "r"])
    t = pd.read_csv(tab.TAB / "dride41_entries.csv", comment="#", usecols=tab.KEY + ["range_top", "range_bot"], dtype=str)
    p = d.iloc[::13].iloc[:24].merge(t, on=tab.KEY, how="left", validate="one_to_one")
    p.insert(0, "name", [f"P{i + 1:02d}" for i in range(len(p))])
    a, b = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    m1 = p54.base.load()
    data = tab.prepare(m1)
    for q in p.iloc[a:b].itertuples(index=False):
        draw(q, m1, data)
    with open(tab.TAB / "dride56_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. AFTER-ENTRY pictures (result visible). The 321 rows in entry_utc "
                 "order, every 13th from the first, first 24 (not chosen by result).\n")
        p[["name"] + tab.KEY].to_csv(fh, index=False)
    files = list(DOC.glob("P*.png"))
    print("selected", len(p), "pictures", len(files), "max bytes", max(f.stat().st_size for f in files))


if __name__ == "__main__":
    main()
