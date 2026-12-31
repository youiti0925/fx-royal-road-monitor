"""実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride89 の場面を入る所まで描く(結果は描かない・計算しない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride89_pics.py 最初 最後"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride82_pics as p82  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE, p74 = p82.sc, p82.plt, p82.Image, p82.PURPLE, p82.p74
PIP, M, H = sc.PIP, sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride89"


def draw(q, main):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, price = q.in_utc, q.in_price
    past = main.iloc[:main.index.searchsorted(t)]
    assert past.index.max() < t
    one = sc.side_px(past, q.side)
    all_tf = one.resample(f"{q.tf}min").agg(sc.AGG).dropna()
    top = all_tf.iloc[-72:]
    f5 = one.iloc[one.index.searchsorted(t - 3 * H):].resample("5min").agg(sc.AGG).dropna()
    level = math.floor(price + 1e-9) + 1 if sg > 0 else math.ceil(price - 1e-9) - 1
    t2 = round(price + 2 * (price - q.stop), 5)
    ok = q.state == "置ける"
    label = picture_gate.entry_label(sg, price, q.stop, t2) if ok else "見送り"
    levels = [(price, "black", "-", 1.2, f"{label} {price:.3f}"),
              (q.stop, "#d00000", ":", 1.8, f"損切り {q.stop:.3f}"),
              (t2, "#008a2e", "-", 1.3, f"利確2倍 {t2:.3f}"),
              (q.line, PURPLE, "-", 1.2, f"箱の端 {q.line:.3f}"),
              (level, "#8a6d3b", "-.", 1.2, f"次の大台 {level:.3f}")]
    spec = ((top, f"{q.tf}分足 {s} 入る前72本(最後は入る所まで)。黄色 = 箱 {q.n_box}本"), (f5, f"5分足 {s} 入る前3時間"))
    fig = plt.figure(figsize=(15, 12), dpi=90)
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .50, .80, .37], [.06, .05, .80, .39]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        p82.relabel(ax, levels)
        if i == 0:
            start = q.signal_utc - q.tf * M  # 合図の足の始まり
            box = all_tf[all_tf.index < start].iloc[-q.n_box:]
            assert abs(box.High.max() - q.box_top) < 1e-4 and abs(box.Low.min() - q.box_bot) < 1e-4
            z = int((f.index < start).sum())
            ax.fill_between([z - q.n_box - .5, z - .5], q.box_bot, q.box_top, color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.2, zorder=1)
        ax.plot(len(f) - 1, price, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=10)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {price:.3f}({t:%Y-%m-%d %H:%M} UTC)   箱の足 {q.tf}分・{q.n_box}本(出た物: {q.fired})" + ("   見た場面" if q.seen87 == 1 else ""), fontsize=14)
    if q.R_pips > 0:
        _, risk, gain, _ = picture_gate.check(sg, price, q.stop, t2)
        text = f"損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, price, q.stop, t2)}"
    else:
        text = "損切りが入る値段の反対側にない"
    fig.text(.06, .945, ("" if ok else "見送り(損切り幅が 3 pips 未満)。") + text, fontsize=14, color="black" if ok else "#d00000")
    fig.text(.06, .918, f"▲▼ = 入る所(右端)。箱の端を越えた幅 {q.past_pips:+.1f} pips", fontsize=11)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride89_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    m1, _ = sc.load()
    assert m1.index.max() < sc.END
    a, z = int(sys.argv[1]), int(sys.argv[2])
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(d))):
        draw(d.iloc[i], m1)
    files = list(DOC.glob("U*.png"))
    print("planned", len(d), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
