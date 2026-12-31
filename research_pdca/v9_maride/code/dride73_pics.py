"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride73 の入った回の絵(入る足まで。結果は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride73_pics.py [first last]"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride71_pics as p71  # noqa: E402
import picture_gate  # noqa: E402

sc, plt, Image = p71.sc, p71.plt, p71.Image
DOC = p71.p60.ROOT / "docs/research/v9_maride/dride73"
PURPLE = "#8a2be2"


def select():
    d = pd.read_csv(sc.TAB / "dride73_scenes.csv", comment="#", parse_dates=["signal_utc", "touch_utc", "in_utc"])
    p = d[d.state == "入った"].sort_values(["in_utc", "side"]).reset_index(drop=True)
    p.insert(0, "name", [f"Q{i + 1:02d}" for i in range(len(p))])
    p["target"] = p.far_target
    return p


def mark(ax, f, when, text, high, step=18):
    """when を含む足に印。high=True は高値の上、False は安値の下。"""
    i = f.index.searchsorted(when, side="right") - 1
    if i < 0 or when < f.index[0]:
        return False
    y = f.High.iat[i] if high else f.Low.iat[i]
    ax.annotate(text, (i, y), xytext=(0, step if high else -step), textcoords="offset points", ha="center", va="center",
                fontsize=11, color=PURPLE, fontweight="bold", arrowprops=dict(arrowstyle="->", color=PURPLE, lw=1), zorder=9)
    return True


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc)]
    assert past.index.max() < q.in_utc
    one = sc.side_px(past, q.side)
    brk, ret = q.signal_utc - sc.H, q.in_utc - sc.FIVE
    f5 = one.resample("5min").agg(sc.AGG).dropna()
    need = len(f5) - f5.index.searchsorted(brk - pd.Timedelta("2h"))
    n5 = int(min(max(need, 60), 200))
    spec = (("4h", 120, pd.concat([sc.side_px(old, q.side), one]), f"4時間足 {s} 120本。紫 = 線(箱の端)、青緑 = 20本平均"),
            ("60min", 120, one, f"60分足 {s} 120本。黄色 = 抜けた6本の箱、紫 = 線、青緑 = 20本平均"),
            ("5min", n5, one, f"5分足 {s} {n5}本。黄色 = 箱、紫 = 線。抜=抜けた60分足 触=触れた足 返=返した足"
             + ("(抜けた足は左の枠の外)" if need > 200 and f5.index[-n5] > brk else "")))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    boxes = ([.06, .655, .80, .235], [.06, .355, .80, .25], [.06, .045, .80, .26])
    for i, ((rule, n, data, title), pos) in enumerate(zip(spec, boxes)):
        f = data.resample(rule).agg(sc.AGG).dropna()
        f["sma"] = f.Close.rolling(20).mean()
        f = f.iloc[-n:]
        ax = fig.add_axes(pos)
        p71.panel(ax, f, q, sg)
        ax.axhline(q.line, color=PURPLE, lw=1.6, zorder=1.8)
        ax.set_title(title, fontsize=11, loc="left")
        if i < 2:
            lim = ax.get_ylim()
            ax.plot(np.arange(len(f)), f.sma.to_numpy(), color="#008b8b", lw=1.4, zorder=2.5)
            ax.set_ylim(lim)
        if i == 0:
            mark(ax, f, brk, "抜", sg > 0)
        if i == 1:
            idx = np.flatnonzero(f.index < brk)[-6:]
            assert abs(f.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(f.Low.iloc[idx].min() - q.box_bot) < 1e-4, q["name"]
            ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
            mark(ax, f, brk, "抜", sg > 0, 20)
            mark(ax, f, q.touch_utc, "触", sg < 0, 20)
            mark(ax, f, ret, "返", sg > 0, 38)
        if i == 2:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
            a, b = f.index.searchsorted(brk), f.index.searchsorted(q.signal_utc)
            if b > a:
                ax.axvspan(a - .5, b - .5, color=PURPLE, alpha=.08, zorder=.5)
                seg = f.iloc[a:b]
                mark(ax, f, seg.High.idxmax() if sg > 0 else seg.Low.idxmin(), "抜", sg > 0)
            same = q.touch_utc == ret
            mark(ax, f, q.touch_utc, "触・返" if same else "触", sg < 0, 20)
            if not same:
                mark(ax, f, ret, "返", sg > 0, 20)
        step = max(len(f) // 10, 1)
        fmt = "%m/%d" if i == 0 else "%m/%d %H:%M"
        ax.set_xticks(range(0, len(f), step), [f"{t:{fmt}}" for t in f.index[::step]], fontsize=8)
    far = round(100 * sg * (q.target - q.in_price), 1)
    risk = picture_gate.check(sg, q.in_price, q.stop, q.t2)[1]
    fig.text(.06, .968, f"{q['name']}  {'買い' if sg > 0 else '売り'}   入る {q.in_price:.3f}   (線から {q.line_to_entry_pips:+.1f} pips。"
             f"抜けて {int(q.break_to_touch_min)} 分で触れ、{int(q.touch_to_return_min)} 分で返した)", fontsize=14)
    fig.text(.06, .94, picture_gate.headline(sg, q.in_price, q.stop, q.t2)
             + (f"   遠い利確 {far} pips = {far / risk:.1f}倍" if far > 0 else "   遠い利確は入る値段の手前"), fontsize=13)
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
    p = select().iloc[:48]
    first, last = (int(v) for v in sys.argv[1:3]) if len(sys.argv) > 2 else (1, len(p))
    m1, old = sc.load()
    for i in range(first - 1, min(last, len(p))):
        draw(p.iloc[i], m1, old)
    with open(sc.TAB / "dride73_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. Pictured entries of dride73_scenes.csv. No outcomes.\n")
        p[["name", "side", "in_utc"]].to_csv(fh, index=False)
    R = p.R_pips.astype(float)
    print("entered", len(select()), "| key", len(p), p.side.value_counts().to_dict(), "| pictures", len(list(DOC.glob("Q*.png"))))
    print("line_to_entry>10", [(n, v) for n, v in zip(p.name, p.line_to_entry_pips) if v > 10])
    print("stop<5", p.name[R < 5].tolist(), "| stop>30", p.name[R > 30].tolist())
    print("tfar behind", p.name[np.where(p.side == "BUY", 1, -1) * (p.far_target - p.in_price) <= 0].tolist(), "| tfar>=2R", p.name[p.rr >= 2].tolist())


if __name__ == "__main__":
    main()
