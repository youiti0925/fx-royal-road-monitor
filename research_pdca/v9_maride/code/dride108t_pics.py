"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。AI の仮の決め方。王道の検証ではない。
dride108t_pick.csv の 24 時刻(表は設計役が作った物。書き換えない)の、T より前の足だけの絵。結果の列は読まない。
線は表の side の向きだけ:入る = entry、損切り 20 pips、利確 40 pips。判定は scripts/picture_gate。
直前 24 時間 = 時計の 24 時間の高値・安値。直前 3 日 = T より前の最後の 4,320 本(3 営業日。alldata の pos3d と同じ)。
1 時間足の段 = T より前に閉じた足の最後の 120 本(5 日分)。
  python -B research_pdca/v9_maride/code/dride108t_pics.py 1 6"""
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
NAME = "dride108t_pick.csv"
DOC = sc.ROOT / "docs/research/v9_maride/dride108t"
RED, BLUE, GRAY, BROWN = "#d62020", "#1f5fbf", "#6a3fb5", "#8a5a00"


def draw(name, T, side, bid, entry, one):
    past = one[one.index < T]
    h1 = past[past.index >= T - 40 * 24 * H].resample("60min").agg(sc.AGG).dropna()
    h1 = h1[h1.index + H <= T].iloc[-120:]
    f5 = past[past.index >= T - 4 * H].resample("5min").agg(sc.AGG).dropna()
    f1 = past[past.index >= T - 60 * M]
    day, three = past[past.index >= T - 24 * H], past.iloc[-4320:]
    sg = 1 if side == "買い" else -1
    stop, two = round(entry - sg * .20, 3), round(entry + sg * .40, 3)
    color = RED if sg > 0 else BLUE
    trade = [(entry, "black", "-", 1.2, f"{side} 入る({'Ask' if sg > 0 else 'Bid'}){entry:.3f}"), (stop, color, (0, (5, 3)), 1.4, f"{side} 損切り {stop:.3f}"), (two, color, (0, (1, 3)), 1.8, f"{side} 利確 {two:.3f}")]
    ext = [(float(day.High.max()), GRAY, ":", 1.6, f"24時間の高値 {day.High.max():.3f}"), (float(day.Low.min()), GRAY, ":", 1.6, f"24時間の安値 {day.Low.min():.3f}"),
           (float(three.High.max()), BROWN, ":", 1.6, f"3日の高値 {three.High.max():.3f}"), (float(three.Low.min()), BROWN, ":", 1.6, f"3日の安値 {three.Low.min():.3f}")]
    fig, axes = plt.subplots(3, 1, figsize=(15, 15), dpi=90)
    fig.subplots_adjust(left=.03, right=.80, top=.9, bottom=.035, hspace=.2)
    p93.candles(axes[0], h1, None, bid, bid, 12, "%m/%d %H:%M")
    p93.candles(axes[1], f5, None, bid, bid, 6, "%H:%M")
    p93.candles(axes[2], f1, None, bid, bid, 10, "%H:%M")
    for i, ax in enumerate(axes):
        ax.patches[0].remove()  # candles が帯の代わりに今の Bid に引く薄い線は消す(帯は無い)
        lines = trade + (ext if i == 0 else [])
        y0, y1 = ax.get_ylim()
        y0, y1 = min([y0] + [v[0] for v in lines]), max([y1] + [v[0] for v in lines])
        y0, y1 = y0 - (y1 - y0) * .04, y1 + (y1 - y0) * .04
        ax.set_ylim(y0, y1)
        show = sorted(lines, key=lambda v: v[0])
        pos = []
        for v in show:
            pos.append(max((v[0] - y0) / (y1 - y0), (pos[-1] if pos else -1) + .065))
        top = .98
        for n in range(len(pos) - 1, -1, -1):
            pos[n] = min(pos[n], top)
            top = pos[n] - .065
        for (val, c, ls, lw, text), y in zip(show, pos):
            ax.axhline(val, color=c, ls=ls, lw=lw, zorder=2)
            ax.text(1.058, y, text, color=c, fontsize=10, va="center", transform=ax.transAxes)
    for ax, title in zip(axes, (f"1時間足 前{len(h1)}本(5日分。T より前に閉じた足まで)", "5分足 前4時間(右端が T)", "1分足 前60分(右端が T)")):
        ax.set_title(title + "  日本時間・Bid", fontsize=11, loc="left")
    J = T + 9 * H
    fig.text(.03, .975, f"{name}  {J:%Y-%m-%d %H:%M}(日本時間・{'月火水木金土日'[J.weekday()]})  {side}", fontsize=15)
    fig.text(.03, .955, "T より前の足だけ(この後の値段は描いていない)。" + ("" if sg > 0 else "売りの損切り・利確は Ask で判定する。"), fontsize=11, color="#a00000")
    fig.text(.03, .935, f"{side}:" + picture_gate.headline(sg, entry, stop, two), fontsize=11.5, color=color)
    buf = io.BytesIO()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    over = [t.get_text() for t in list(fig.texts) + [t for ax in axes for t in ax.texts] if t.get_window_extent(rend).x1 > fig.bbox.x1 - 2]
    assert not over, f"字が右にはみ出る: {name} {over}"
    fig.savefig(buf)
    plt.close(fig)
    for n in (256, 128, 64, 32):
        buf.seek(0)
        small = io.BytesIO()
        Image.open(buf).convert("RGB").quantize(n).save(small, format="PNG", optimize=True)
        if len(small.getvalue()) <= 300_000:
            break
    assert len(small.getvalue()) <= 300_000
    return small.getvalue(), len(h1), len(three)


def main():
    _m1, one, _hours = g.s104.b.data()
    assert one.index.max() < sc.END
    p = pd.read_csv(sc.TAB / NAME, comment="#", parse_dates=["time_utc"])
    DOC.mkdir(parents=True, exist_ok=True)
    rows = p.iloc[int(sys.argv[1]) - 1:int(sys.argv[2])]
    same, short = 0, []
    for r in rows.itertuples():
        a = (r.name, r.time_utc, r.side, r.price_bid, r.entry)
        png, n1, n3 = draw(*a, one)
        same += png == draw(*a, one[one.index < r.time_utc])[0]  # 後の足を消して作り直す
        if n1 < 120 or n3 < 4320:
            short.append((r.name, n1, n3))
        (DOC / f"{r.name}.png").write_bytes(png)
    files = list(DOC.glob("T*.png"))
    print("cut test same", same, "/", len(rows), "| pictures", len(files), "max KB", max(f.stat().st_size for f in files) // 1000, "| short", short)


if __name__ == "__main__":
    main()
