"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。AI の仮の決め方。王道の検証ではない。
dride108_pick.csv の 24 時刻の、入った後まで描いた絵(先の答えは push 済み)。線の判定は scripts/picture_gate。合計・勝率は出さない。
買いは Ask で入り Bid で判定、売りは Bid で入り Ask で判定。損切り 10 pips・利確 20 pips、T から 24 時間。同じ 1 分足は損切り。
  python -B research_pdca/v9_maride/code/dride108_result_pics.py check
  python -B research_pdca/v9_maride/code/dride108_result_pics.py pics 4 4"""
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride108_pics as d  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402

g, sc, H, M, p93, picture_gate = d.g, d.sc, d.H, d.M, d.p93, d.picture_gate
DOC = sc.ROOT / "docs/research/v9_maride/dride108r"
RED, BLUE = "#d62020", "#1f5fbf"


def trades(r):
    return (("買い", 1, r.ask, round(r.ask - .10, 3), round(r.ask + .20, 3), RED),
            ("売り", -1, r.price_bid, round(r.price_bid + .10, 3), round(r.price_bid - .20, 3), BLUE))


def outcome(m1, T, sg, stop, two):
    w = m1[(m1.index >= T) & (m1.index < T + 24 * H)]
    hi, lo = (w.BidHigh, w.BidLow) if sg > 0 else (w.AskHigh, w.AskLow)
    hs = (lo <= stop + 1e-8) if sg > 0 else (hi >= stop - 1e-8)
    ht = (hi >= two - 1e-8) if sg > 0 else (lo <= two + 1e-8)
    any_ = hs | ht
    if not any_.any():
        return "none", None, None
    t = any_.idxmax()
    return ("loss", t, stop) if hs.loc[t] else ("win", t, two)


def results(p, m1):
    return {r.name: [outcome(m1, r.time_utc, sg, stop, two) for _s, sg, _e, stop, two, _c in trades(r)] for r in p.itertuples()}


def check(p, m1):
    t = pd.read_csv(sc.TAB / "alldata_5m.csv.gz", usecols=["time_utc", "side", "s10_result", "s10_min"], parse_dates=["time_utc"])
    t = t[t.time_utc.isin(p.time_utc)].set_index(["time_utc", "side"])
    res, bad, n = results(p, m1), [], 0
    for r in p.itertuples():
        for (side, *_), (kind, at, _price) in zip(trades(r), res[r.name]):
            x = t.loc[(r.time_utc, side)]
            mins = None if at is None else int((at - r.time_utc) / M)
            n += 1
            if x.s10_result != kind or (mins is not None and int(x.s10_min) != mins):
                bad.append((r.name, side, kind, mins, x.s10_result, x.s10_min))
    print("checked", n, "| mismatches", len(bad), bad)


def draw(r, m1, one):
    T = r.time_utc
    f5 = one[(one.index >= T - 4 * H) & (one.index < T + 24 * H)].resample("5min").agg(sc.AGG).dropna()
    f1 = one[(one.index >= T - 60 * M) & (one.index < T + 240 * M)]
    fig, axes = plt.subplots(2, 1, figsize=(15, 11), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.855, bottom=.04, hspace=.18)
    p93.candles(axes[0], f5, T, r.price_bid, r.price_bid, 24, "%m/%d %H:%M")
    p93.candles(axes[1], f1, T, r.price_bid, r.price_bid, 30, "%H:%M")
    lines, got = [], []
    for side, sg, entry, stop, two, color in trades(r):
        lines += [(entry, color, "-", 1.1, f"{side} 入る({'Ask' if sg > 0 else 'Bid'}){entry:.3f}"), (stop, color, (0, (5, 3)), 1.2, f"{side} 損切り {stop:.3f}"), (two, color, (0, (1, 3)), 1.5, f"{side} 利確 {two:.3f}")]
        got.append((side, sg, color, *outcome(m1, T, sg, stop, two)))
    for ax, f, unit in zip(axes, (f5, f1), (5 * M, M)):
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in lines]), max([y1] + [v[0] for v in lines])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        show = sorted(lines, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .055))
        top = .98
        for n in range(len(pos) - 1, -1, -1):
            pos[n] = min(pos[n], top)
            top = pos[n] - .055
        for (val, color, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=color, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=color, fontsize=10, va="center", transform=ax.transAxes)
        for side, sg, color, kind, at, price in got:
            if at is None or at > f.index[-1] + unit - M:  # 絵の右端より後は印を描かない
                continue
            x = f.index.searchsorted(at, side="right") - 1
            if kind == "win":
                ax.plot(x, price, "o", ms=14, mfc="none", mec=color, mew=2.6, zorder=8)
            else:
                ax.plot(x, price, "x", ms=13, color=color, mew=3, zorder=8)
            ax.annotate(f"{side} {'利確' if kind == 'win' else '損切り'}", (x, price), xytext=(8, 14 if sg > 0 else -18), textcoords="offset points", color=color, fontsize=10, zorder=9,
                        ha="right" if x > len(f) * .88 else "left", bbox=dict(facecolor="white", alpha=.85, edgecolor=color))
    axes[0].set_title("5分足 T の前4時間 + 後24時間(点線 = T)  日本時間・Bid", fontsize=11, loc="left")
    axes[1].set_title("1分足 T の前60分 + 後240分(点線 = T。240分より後の印は上の段だけ)  日本時間・Bid", fontsize=11, loc="left")
    J = T + 9 * H
    says = []
    for side, sg, color, kind, at, price in got:
        says.append(f"{side} = " + ("届かず(24時間)" if at is None else f"{'勝ち' if kind == 'win' else '負け'}・{int((at - T) / M)} 分後"))
    fig.text(.03, .975, f"{r.name}   T = {J:%Y-%m-%d %H:%M}(日本時間・{'月火水木金土日'[J.weekday()]})   {says[0]}   |   {says[1]}", fontsize=13.5)
    fig.text(.03, .953, "入った後まで描いた絵。損切り 10 pips・利確 20 pips。売りは Ask で判定(絵の足は Bid なので、売りの印は足より少しずれる)。", fontsize=11, color="#a00000")
    for n, (side, sg, entry, stop, two, color) in enumerate(trades(r)):
        fig.text(.03, .931 - .021 * n, f"{side}({'赤' if sg > 0 else '青'}):" + picture_gate.headline(sg, entry, stop, two), fontsize=11.5, color=color)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    over = [t.get_text() for t in list(fig.texts) + [t for ax in axes for t in ax.texts] if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {r.name} {over}"
    fig.savefig(buf)
    plt.close(fig)
    for n in (256, 128, 64, 32):
        buf.seek(0)
        small = io.BytesIO()
        Image.open(buf).convert("RGB").quantize(n).save(small, format="PNG", optimize=True)
        if len(small.getvalue()) <= 300_000:
            break
    assert len(small.getvalue()) <= 300_000
    return small.getvalue()


def main():
    m1, one, _hours = g.s104.b.data()
    assert m1.index.max() < sc.END
    p = pd.read_csv(sc.TAB / d.NAME, parse_dates=["time_utc"])
    if sys.argv[1] == "check":
        check(p, m1)
        return
    DOC.mkdir(parents=True, exist_ok=True)
    for r in p.iloc[int(sys.argv[2]) - 1:int(sys.argv[3])].itertuples():
        (DOC / f"{r.name}.png").write_bytes(draw(r, m1, one))
    files = list(DOC.glob("N*.png"))
    print("pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
