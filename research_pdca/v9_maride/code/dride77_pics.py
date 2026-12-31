"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
77 場面から乱数の種 20270102 で 24 場面(選ばない)。入った 15 分後まで(その後は描かない・結果表は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride77_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
DOC = p74.p60.ROOT / "docs/research/v9_maride/dride77"


def select():
    d = pd.read_csv(sc.TAB / "dride77_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc"])
    d = d.sort_values(["in_utc", "side"]).reset_index(drop=True)
    p = d.iloc[np.sort(np.random.default_rng(20270102).choice(len(d), 24, replace=False))].reset_index(drop=True)
    p.insert(0, "name", [f"T{i + 1:02d}" for i in range(len(p))])
    return p


def draw(q, main):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t = q.in_utc
    end = t + 15 * sc.M
    past = main.iloc[:main.index.searchsorted(end)]
    assert past.index.max() < end
    one = sc.side_px(past, q.side)
    h1 = one.iloc[:one.index.searchsorted(t)].resample("60min").agg(sc.AGG).dropna()
    h1["sma"] = h1.Close.rolling(20).mean()
    h1 = h1.iloc[-120:]
    f5 = one.resample("5min").agg(sc.AGG).dropna()
    k = f5.index.searchsorted(t)
    f5 = f5.iloc[max(k - 60, 0):]
    f1 = one.iloc[one.index.searchsorted(t - 30 * sc.M):]
    levels = [(q.in_price, "black", "-", 1.2, f"{picture_gate.entry_label(sg, q.in_price, q.stop, q.t2)} {q.in_price:.3f}"),
              (q.stop, "#d00000", "--", 1.2, f"損切り {q.stop:.3f}"),
              (q.t2, "#008a2e", "-", 1.3, f"利確2倍 {q.t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}")]
    spec = ((h1, f"60分足 {s} 120本(入る前まで)。黄色 = 抜けた6本の箱、紫 = 線、青緑 = 20本平均"),
            (f5, f"5分足 {s}。元の入る60本前から、入った15分後まで。黄色 = 箱、三角 = 入る所、点線 = 5分後と15分後(丸 = その時の値段)"),
            (f1, f"1分足 {s}。入る30分前から、入った15分後まで"))
    boxes = ([.06, .665, .80, .23], [.06, .36, .80, .25], [.06, .045, .80, .265])
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((f, title), pos) in enumerate(zip(spec, boxes)):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        if i == 0:
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
            idx = np.flatnonzero(f.index < q.signal_utc - sc.H)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
            ax.plot(len(f) - 1, q.in_price, marker=mk, ms=10, color="black", ls="", zorder=8)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            ke = f.index.searchsorted(t) - 1
            ax.plot(ke, q.in_price, marker=mk, ms=11, color="black", ls="", zorder=8)
            for n, price, color in ((5, q.px5, "#e07800"), (15, q.px15, "#00699c")):
                j = f.index.searchsorted(t + n * sc.M - sc.M, side="right") - 1
                ax.axvline(j, color=color, lw=1, ls=":", zorder=2)
                ax.plot(j, price, marker="o", ms=10, mfc="none", mec=color, mew=2, ls="", zorder=9)
                ax.annotate(f"{n}分後", (j, ax.get_ylim()[1]), xytext=(0, -9 if n == 15 else -24), textcoords="offset points",
                            ha="center", fontsize=10, color=color, zorder=9)
        ax.set_title(title, fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    ok, risk, gain, rr = picture_gate.check(sg, q.in_price, q.stop, q.t2)
    w = q.w5_state if pd.isna(q.w5_rr) else f"{q.w5_state}(損切り {q.w5_risk_pips} / 利確 {q.w5_gain_pips} pips = {q.w5_rr:.2f}倍)"
    fig.text(.06, .972, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}   損切り {risk} pips / 利確 {gain} pips / "
             f"5分後 {q.prog5_pips:+.1f} pips / 15分後 {q.prog15_pips:+.1f} pips", fontsize=15)
    fig.text(.06, .948, f"元の入り方: {picture_gate.headline(sg, q.in_price, q.stop, q.t2)}", fontsize=12)
    fig.text(.06, .925, f"w5(5分待って入る): {w}", fontsize=12, color="#d00000" if q.w5_state == "見送り" else "black")
    path = DOC / f"{q['name']}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    DOC.mkdir(parents=True, exist_ok=True)
    p = select()
    m1, _ = sc.load()
    for i in range(len(p)):
        draw(p.iloc[i], m1)
    with open(sc.TAB / "dride77_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. 24 of 77 scenes, seed 20270102, time order. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    print("pictures", len(list(DOC.glob("T*.png"))), "max KB", max(f.stat().st_size for f in DOC.glob("T*.png")) // 1000, p.side.value_counts().to_dict())


if __name__ == "__main__":
    main()
