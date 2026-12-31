"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride86 の a(A001〜)と入り直し(Q001〜)を入る所まで描く。結果は描かない。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride86_pics.py a|q 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

import dride85_pics as p85  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride86_scenes as s86  # noqa: E402

sc, plt, Image, PURPLE, p74, p82 = p85.sc, p85.plt, p85.Image, p85.PURPLE, p85.p74, p85.p82
M, H = sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride86"


def draw_a(no, q, main):
    sg = 1 if q["side"] == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, e = q["in_utc"], q["in_price"]
    past = main.iloc[:main.index.searchsorted(t)]
    assert past.index.max() < t
    one = sc.side_px(past, q["side"])
    h_all = one.resample("60min").agg(sc.AGG).dropna()
    h1 = h_all.iloc[-96:]
    f5 = one.iloc[-6000:].resample("5min").agg(sc.AGG).dropna().iloc[-72:]
    f1 = one.iloc[one.index.searchsorted(t - 90 * M):]
    ok = q["state"] == "置ける"
    levels = [(e, "black", "-", 1.2, f"{picture_gate.entry_label(sg, e, q['stop'], q['t2']) if ok else '見送り'} {e:.3f}"),
              (q["stop"], "#d00000", ":", 1.8, f"損切り {q['stop']:.3f}"),
              (q["t2"], "#008a2e", "-", 1.3, f"利確2倍 {q['t2']:.3f}"),
              (q["line"], PURPLE, "-", 1.2, f"箱の端 {q['line']:.3f}")]
    L = q["L"]
    spec = ((h1, f"60分足 {s} 入る足まで(最後は途中)。黄色 = 箱 {L}本"), (f5, f"5分足 {s} 入る前6時間"), (f1, f"1分足 {s} 入る前90分"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .655, .78, .235], [.06, .355, .78, .25], [.06, .045, .78, .26]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        p82.relabel(ax, levels)
        if i == 0:
            box = h_all[h_all.index < q["signal_utc"] - H]
            assert abs(box.High.iloc[-L:].max() - q["box_top"]) < 1e-4 and abs(box.Low.iloc[-L:].min() - q["box_bot"]) < 1e-4
            z = int((f.index < q["signal_utc"] - H).sum())
            ax.fill_between([z - L - .5, z - .5], q["box_bot"], q["box_top"], color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q["box_bot"], q["box_top"], color="#ffd000", alpha=.2, zorder=1)
        ax.plot(len(f) - 1, e, marker="^" if sg > 0 else "v", ms=11, color="black", ls="", zorder=10)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{no}({q['name']})  {'買い' if sg > 0 else '売り'}   入る値段 {e:.3f}({t:%Y-%m-%d %H:%M} UTC)   箱 {q['box']}本", fontsize=15)
    if q["R_pips"] > 0:
        _, risk, gain, _ = picture_gate.check(sg, e, q["stop"], q["t2"])
        text = f"損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, e, q['stop'], q['t2'])}"
    else:
        text = "損切りが入る値段の反対側にない"
    if not ok:
        text = f"見送り(損切り幅 {q['R_pips']} pips が 3 pips 未満)。" + text
    fig.text(.06, .945, text, fontsize=13, color="black" if ok else "#d00000")
    fig.text(.06, .92, "▲▼ = 入る所(右端 = 入る足)。黄色 = 抜けた箱", fontsize=10)
    save(fig, DOC / f"{no}.png")


def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    kind, a0, z = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    DOC.mkdir(parents=True, exist_ok=True)
    if kind == "a":
        rows, m1, _, _ = s86.a_trades()
        for i in range(a0, min(z, len(rows))):
            draw_a(f"A{i + 1:03d}", rows[i], m1)
        total, pat = len(rows), "A*.png"
    else:
        b = s86.build()
        p85.DOC = DOC  # 絵の作りは dride85 の P と同じ
        rows = s86.pictures(b)
        for q in rows[a0:z]:
            p85.draw(q, b["stopped"][q["name"]], b["m1"], b["prior"])
        total, pat = len(rows), "Q*.png"
    files = list(DOC.glob(pat))
    print(kind, "planned", total, "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
