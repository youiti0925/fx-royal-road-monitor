"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride78 の th=0 で入る場面を、入る時(元の 15 分後)まで描く。入った後の足は描かない。結果は読まない。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride78_pics.py [最初 最後]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
DOC = sc.ROOT / "docs/research/v9_maride/dride78"


def draw(q, main):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, t0 = q.in_utc, q.orig_in_utc
    past = main.iloc[:main.index.searchsorted(t)]  # 入る時より後の足は渡さない
    assert past.index.max() < t
    one = sc.side_px(past, q.side)
    h1 = one.resample("60min").agg(sc.AGG).dropna().iloc[-120:]
    f5 = one.resample("5min").agg(sc.AGG).dropna()
    f5 = f5.iloc[max(f5.index.searchsorted(t0) - 60, 0):]
    f1 = one.iloc[one.index.searchsorted(t - 45 * sc.M):]
    e = q.entry_price
    ok = q.s1_R_pips >= 3
    levels = [(q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}"),
              (e, "black", "-", 1.2, f"{'入る' if ok else '見送り(幅が3pips未満)'} {e:.3f}"),
              (q.s1_stop, "#d00000", "--", 1.4, f"損切りs1 {q.s1_stop:.3f}"),
              (q.s2_stop, "#f09090", ":", 1.6, f"損切りs2(元) {q.s2_stop:.3f}")]
    if q.s1_R_pips > 0:
        levels.append((q.s1_target, "#008a2e", "-", 1.3, f"利確2倍(s1) {q.s1_target:.3f}"))
    spec = ((h1, f"60分足 {s} 120本(入る時まで。最後の足は途中)。黄色 = 抜けた6本の箱、紫 = 線"),
            (f5, f"5分足 {s}。元の入る60本前から、入る時(15分後)まで。小さい丸 = 元の入る所、三角 = 15分後に入る所"),
            (f1, f"1分足 {s}。入る45分前から入る時まで"))
    boxes = ([.06, .665, .80, .23], [.06, .36, .80, .25], [.06, .045, .80, .265])
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((f, title), pos) in enumerate(zip(spec, boxes)):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        if i == 0:
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            j = f.index.searchsorted(t0) - 1
            ax.plot(j, q.orig_in_price, marker="o", ms=7, mfc="none", mec="black", mew=1.5, ls="", zorder=9)
        ax.plot(len(f) - 1, e, marker=mk, ms=11, color="black", ls="", zorder=8)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    head = f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {e:.3f}({t:%Y-%m-%d %H:%M} UTC)   "
    if q.s1_R_pips > 0:
        gate = picture_gate.headline(sg, e, q.s1_stop, q.s1_target)
        _, risk, gain, _ = picture_gate.check(sg, e, q.s1_stop, q.s1_target)
        head += f"損切り(s1) {risk} pips / 利確 {gain} pips"
    else:
        gate = "損切りが入る値段の反対側にない"
        head += "損切り(s1) 置けない"
    fig.text(.06, .972, head, fontsize=15)
    second = f"s1: {gate}" if ok else f"見送り: s1 の損切り幅 {q.s1_R_pips} pips は 3 pips 未満で置けない(記録)"
    fig.text(.06, .948, second, fontsize=12, color="black" if ok else "#d00000")
    where = "箱の中" if q.line_to_entry_pips < 0 else "箱の外"
    fig.text(.06, .925, f"15分で進んだ {q.prog_pips:+.1f} pips・線から {q.line_to_entry_pips:+.1f} pips({where})・with_daily={q.with_daily}"
             f"(日足の向き {'合う' if q.with_daily else '合わない'})・s2(元の損切り)の幅 {q.s2_R_pips} pips", fontsize=12)
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride78_scenes.csv", comment="#", parse_dates=["signal_utc", "orig_in_utc", "in_utc"])
    d = d[d.th0 == "入る"].sort_values(["with_daily", "name"], ascending=[False, True]).reset_index(drop=True)
    assert len(d) <= 90
    a, z = (int(x) for x in sys.argv[1:3]) if len(sys.argv) > 2 else (0, len(d))
    m1, _ = sc.load()
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(d))):
        draw(d.iloc[i], m1)
    with open(sc.TAB / "dride78_key.csv", "w", encoding="utf-8") as fh:
        d[["name", "side", "in_utc", "with_daily"]].to_csv(fh, index=False)
    print("entries", len(d), "| pictures", len(list(DOC.glob("*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("*.png")) // 1000,
          "| 見送りs1", d.name[d.s1_R_pips < 3].tolist())
    print(" ".join(d.name))


if __name__ == "__main__":
    main()
