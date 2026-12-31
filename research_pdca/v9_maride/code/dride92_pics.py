"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride92_pick の回(Y)を dride90_pics2 と同じ形で入る足まで描く(結果は描かない・計算しない)。入る時刻までに閉じた 4時間足 直近6本の高値・安値を 1 行足した。
  python -B research_pdca/v9_maride/code/dride92_pics.py 最初 最後"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride82_pics as p82  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE, p74 = p82.sc, p82.plt, p82.Image, p82.PURPLE, p82.p74
M, H = sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride92"


def draw(q, main, hist):
    sg = 1 if q.side == "BUY" else -1
    brk = "BUY" if q["break"] == "up" else "SELL"
    s = "Bid" if brk == "BUY" else "Ask"  # 箱と同じ値段の列
    t, price, tf, L = q.in_utc, q.in_price, int(q.tf), int(q.n_box)
    past = main.iloc[:main.index.searchsorted(t)]
    assert past.index.max() < t
    one = sc.side_px(past, brk)
    all_tf = one.resample(f"{tf}min").agg(sc.AGG).dropna()
    top = all_tf.iloc[-72:]
    f5 = one.iloc[one.index.searchsorted(t - 3 * H):].resample("5min").agg(sc.AGG).dropna()
    level = math.floor(price + 1e-9) + 1 if sg > 0 else math.ceil(price - 1e-9) - 1
    levels = [(price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, price, q.stop, q.t2)} {price:.3f}"),
              (q.stop, "#d00000", ":", 1.8, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.box_top, PURPLE, "-", 1.2, f"箱の上 {q.box_top:.3f}"),
              (q.box_bot, PURPLE, "--", 1.2, f"箱の下 {q.box_bot:.3f}"),
              (level, "#8a6d3b", "-.", 1.2, f"次の大台 {level:.3f}")]
    start = q.signal_utc - tf * M  # 合図の足の始まり
    spec = ((top, f"{tf}分足 {s} 入る前72本(最後は入る足まで)。黄色 = 箱 {L}本"), (f5, f"5分足 {s} 入る前3時間。灰の縦線 = 抜けの足が閉じた所"))
    fig = plt.figure(figsize=(15, 12), dpi=90)
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .50, .80, .37], [.06, .05, .80, .39]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        p82.relabel(ax, levels)
        if i == 0:
            box = all_tf[all_tf.index < start].iloc[-L:]
            assert abs(box.High.max() - q.box_top) < 1e-4 and abs(box.Low.min() - q.box_bot) < 1e-4
            z = int((f.index < start).sum())
            ax.fill_between([z - L - .5, z - .5], q.box_bot, q.box_top, color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.2, zorder=1)
            ax.axvline(int((f.index < q.signal_utc).sum()) - .5, color="#888888", lw=1, ls="--", zorder=1.5)
        ax.plot(len(f) - 1, price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=10)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(math.ceil(len(f) / 10), 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    _, risk, gain, _ = picture_gate.check(sg, price, q.stop, q.t2)
    fig.text(.06, .972, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {price:.3f}({t:%Y-%m-%d %H:%M} UTC)   箱の足 {tf}分・{L}本   {'上' if brk == 'BUY' else '下'}へ抜けた時刻 {q.signal_utc:%m/%d %H:%M}", fontsize=14)
    fig.text(.06, .945, f"抜けた先 {q.exc_pips} pips、戻るまで 5分足 {int(q.bars_back)} 本   箱の反対の端まで = 損切り幅の {q.far_edge_R} 倍   抜けの向きと同じ: 日足 {q.d1_with}・4時間足 {q.h4_with}・60分足 {q.h1_with}", fontsize=13)
    h4 = sc.side_px(hist[(hist.index >= t - 30 * 24 * H) & (hist.index < t)], s).resample("4h").agg(sc.AGG).dropna()
    h4 = h4[h4.index + 4 * H <= t].iloc[-6:]  # 入る時刻より前に閉じた足だけ
    fig.text(.06, .895, f"4時間足 直近{len(h4)}本({s}・閉じた足、{h4.index[0]:%m/%d %H:%M}〜{h4.index[-1] + 4 * H:%m/%d %H:%M} UTC) 高値 {h4.High.max():.3f} / 安値 {h4.Low.min():.3f}", fontsize=11)
    fig.text(.06, .918, f"損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, price, q.stop, q.t2)}   ▲▼ = 入る所(右端)", fontsize=11)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride92_pick.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    a, z = int(sys.argv[1]), int(sys.argv[2])
    m1, old = sc.load()
    assert m1.index.max() < sc.END
    hist = pd.concat([old, m1]).sort_index()
    hist = hist[~hist.index.duplicated(keep="last")]
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(d))):
        draw(d.iloc[i], m1, hist)
    files = list(DOC.glob("Y*.png"))
    print("planned", len(d), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
