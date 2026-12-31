"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride80 の場面を入る時まで描く(入った後は描かない・結果は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride80_pics.py [最初 最後]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
DOC = sc.ROOT / "docs/research/v9_maride/dride80"


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, e = q.in_utc, q.in_price
    past = main.iloc[:main.index.searchsorted(t)]
    assert past.index.max() < t
    one = sc.side_px(past, q.side)
    h1 = one.resample("60min").agg(sc.AGG).dropna()
    h1 = h1.iloc[-120:]
    f5 = one.resample("5min").agg(sc.AGG).dropna().iloc[-60:]
    f1 = one.iloc[one.index.searchsorted(t - 30 * sc.M):]
    # 日足 SMA20: 各 60 分足の日より前の、終わった 20 日
    long = pd.concat([sc.side_px(old, q.side), one])
    day = long.Close.groupby(sc.ny_day(long.index)).last()
    day = day[day.index.dayofweek < 5]
    dsma = day.rolling(20).mean()
    sma = dsma.to_numpy()[dsma.index.searchsorted(sc.ny_day(h1.index)) - 1]
    levels = [(e, "black", "-", 1.2, f"{picture_gate.entry_label(sg, e, q.stop, q.t2)} {e:.3f}"),
              (q.stop, "#d00000", "--", 1.3, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線(箱の端) {q.line:.3f}")]
    other = q.box_bot if sg > 0 else q.box_top
    lengths = [n for n in (4, 8, 12) if q[f"box{n}"]]
    spec = ((h1, f"60分足 {s} 5日分(120本。最後の足は途中)。黄色 = 抜けた{q.box_len}本の箱、青緑 = 日足の20本平均"),
            (f5, f"5分足 {s} 入る前60本。黄色 = 箱の値段の幅、三角 = 入る所"),
            (f1, f"1分足 {s} 入る前30分"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .665, .80, .23], [.06, .36, .80, .25], [.06, .045, .80, .265]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        if i == 0:
            lo, hi = ax.get_ylim()
            span = hi - lo
            if sma.min() > lo - span * .6 and sma.max() < hi + span * .6:
                ax.set_ylim(min(lo, sma.min() - span * .05), max(hi, sma.max() + span * .05))
                # 線の名前の高さを新しい軸に合わせて描き直す
                lo2, hi2 = ax.get_ylim()
                last = -1
                for txt, v in zip(sorted(ax.texts, key=lambda a: a.get_position()[1]), sorted(levels, key=lambda v: v[0])):
                    last = max(min((v[0] - lo2) / (hi2 - lo2), .95), last + .075)
                    txt.set_position((1.004, last))
            else:
                title += f"(図の外{'下' if sma[-1] < lo else '上'}: 入る時 {sma[-1]:.3f})"
            keep = ax.get_ylim()
            ax.plot(np.arange(len(f)), sma, color="#008b8b", lw=1.6, zorder=2.5)
            ax.set_ylim(keep)
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-q.box_len:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
            ax.hlines(other, idx[0] - .5, idx[-1] + .5, color="#b08900", lw=1.2, zorder=2)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
        ax.plot(len(f) - 1, e, marker=mk, ms=11, color="black", ls="", zorder=8)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    ok, risk, gain, _ = picture_gate.check(sg, e, q.stop, q.t2)
    fig.text(.06, .972, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {e:.3f}({t:%Y-%m-%d %H:%M} UTC)   損切り {risk} pips / 利確 {gain} pips", fontsize=15)
    second = picture_gate.headline(sg, e, q.stop, q.t2) if risk >= 3 else f"見送り: 損切り幅 {risk} pips は 3 pips 未満(記録)"
    fig.text(.06, .948, second, fontsize=12, color="black" if risk >= 3 else "#d00000")
    fig.text(.06, .925, f"出た箱の長さ: {'・'.join(f'{n}本' for n in lengths)}(描いた箱は {q.box_len}本)   入った値段は線から {q.past_line_pips:+.1f} pips", fontsize=12)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride80_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    p = d[d.drawn == 1].reset_index(drop=True)
    m1, old = sc.load()
    # 描く箱の長さ = 残した合図(出た中で箱の端が表と合う長さ)
    h = {s: sc.side_px(m1, s).resample("60min").agg(sc.AGG).dropna() for s in ("BUY", "SELL")}

    def box_len(q):
        f = h[q.side]
        f = f[f.index < q.signal_utc - sc.H]
        return next(n for n in (4, 8, 12) if q[f"box{n}"] and abs(f.High.iloc[-n:].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[-n:].min() - q.box_bot) < 1e-4)

    p["box_len"] = [box_len(q) for _, q in p.iterrows()]
    a, z = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(p))
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(p))):
        draw(p.iloc[i], m1, old)
    print("to draw", len(p), "| pictures", len(list(DOC.glob("*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("*.png")) // 1000)
    print("not drawn:", d.name[d.drawn == 0].tolist(), "| first six", p.name[:6].tolist())


if __name__ == "__main__":
    main()
