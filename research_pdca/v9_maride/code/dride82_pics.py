"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride82 の場面を入り直す所まで描く(その後は描かない・結果の表は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride82_pics.py 最初 最後"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride74_pics as p74  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402

sc, plt, Image, PURPLE = p74.sc, p74.plt, p74.Image, p74.PURPLE
M, H = sc.M, sc.H
DOC = sc.ROOT / "docs/research/v9_maride/dride82"


def relabel(ax, levels):
    """右の名前を重ねず、軸の上に出ないように置き直す。"""
    lo, hi = ax.get_ylim()
    y = [(v[0] - lo) / (hi - lo) for v in sorted(levels, key=lambda v: v[0])]
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + .075)
    top = .96
    for i in range(len(y) - 1, -1, -1):
        y[i] = min(y[i], top)
        top = y[i] - .075
    for txt, v in zip(sorted(ax.texts[:len(levels)], key=lambda a: a.get_position()[1]), y):
        txt.set_position((1.004, v))


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, a_in, a_out = q.r_in_utc, q.a_in_utc, q.a_stop_utc
    past = main.iloc[:main.index.searchsorted(t)]  # 入り直す時より後の足は渡さない
    assert past.index.max() < t
    one = sc.side_px(past, q.side)
    h_all = one.resample("60min").agg(sc.AGG).dropna()
    h1 = h_all.iloc[max(h_all.index.searchsorted(a_in - M, side="right") - 72, 0):]
    f_all = one.resample("5min").agg(sc.AGG).dropna()
    from_a = f_all.index.searchsorted(a_in - M, side="right") - 36
    long_wait = len(f_all) - f_all.index.searchsorted(a_in) + 36 > 180 or t - (a_in - 3 * H) > 15 * H
    f5 = f_all.iloc[-144:] if long_wait else f_all.iloc[max(from_a, 0):]
    f1 = one.iloc[one.index.searchsorted(t - 90 * M):]
    long = pd.concat([sc.side_px(old, q.side), one])
    day = long.Close.groupby(sc.ny_day(long.index)).last()
    day = day[day.index.dayofweek < 5]
    dsma = day.rolling(20).mean()
    sma = dsma.to_numpy()[dsma.index.searchsorted(sc.ny_day(h1.index)) - 1]
    ok = q.r_R_pips >= 3
    e = q.r_in_price
    levels = [(e, "black", "-", 1.2, f"{picture_gate.entry_label(sg, e, q.r_stop, q.r_t2) if ok else '見送り(幅3pips未満)'}(入り直し) {e:.3f}"),
              (q.r_stop, "#d00000", ":", 1.8, f"入り直しの損切り {q.r_stop:.3f}"),
              (q.r_t2, "#008a2e", "-", 1.3, f"利確2倍 {q.r_t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}"),
              (q.a_in_price, "#666666", "--", 1.0, f"aの入った値段 {q.a_in_price:.3f}"),
              (q.a_stop, "#b07070", "--", 1.0, f"aの損切り {q.a_stop:.3f}")]
    spec = ((h1, f"60分足 {s} aの入る72本前から入り直す足まで(最後は途中)。黄色 = 箱、青緑 = 日足の20本平均"),
            (f5, f"5分足 {s} " + ("長いので入り直す足の前12時間" if long_wait else "aの入る3時間前から入り直す足まで")),
            (f1, f"1分足 {s} 入り直す足の90分前から"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
    mk = "^" if sg > 0 else "v"
    for i, ((f, title), pos) in enumerate(zip(spec, ([.06, .655, .78, .235], [.06, .355, .78, .25], [.06, .045, .78, .26]))):
        ax = fig.add_axes(pos)
        p74.panel(ax, f, levels)
        at = lambda when: f.index.searchsorted(when, side="right") - 1
        notes = []
        if i == 0:
            lo, hi = ax.get_ylim()
            span = hi - lo
            if sma.min() > lo - span * .6 and sma.max() < hi + span * .6:
                ax.set_ylim(min(lo, sma.min() - span * .05), max(hi, sma.max() + span * .05))
            else:
                notes.append(f"日足の平均は図の外(入り直す時 {sma[-1]:.3f})")
            relabel(ax, levels)
            keep = ax.get_ylim()
            ax.plot(np.arange(len(f)), sma, color="#008b8b", lw=1.6, zorder=2.5)
            ax.set_ylim(keep)
            box = h_all[h_all.index < q.signal_utc - H]
            n = next(n for n in (4, 6, 8, 12) if abs(box.High.iloc[-n:].max() - q.box_top) < 1e-4 and abs(box.Low.iloc[-n:].min() - q.box_bot) < 1e-4)
            z = int((f.index < q.signal_utc - H).sum())
            ax.fill_between([z - n - .5, z - .5], q.box_bot, q.box_top, color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.2, zorder=1)
            relabel(ax, levels)
        for when, price, marker, size, color in ((a_in, q.a_in_price, mk, 11, "black"), (a_out, q.a_stop, "x", 12, "#0050ff"), (t, e, "o", 10, "#e07800")):
            if when - M >= f.index[0]:
                ax.plot(at(when - M) + ({a_in: -.7, a_out: .7}.get(when, 0) if i == 0 else 0), price, marker=marker, ms=size, mew=3 if marker == "x" else 1, color=color, ls="", zorder=10)
            else:
                notes.append(("aの入った所" if when == a_in else "aの損切り") + "は左の図の外")
        ax.set_title(title + ("  ※" + "・".join(notes) if notes else ""), fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{q.no}({q['name']})  {'買い' if sg > 0 else '売り'}   aの入った値段 {q.a_in_price:.3f}({a_in:%Y-%m-%d %H:%M} UTC)   aの損切り幅 {q.a_R_pips} pips", fontsize=15)
    fig.text(.06, .947, f"損切りから入り直しまで {int(q.wait_minutes)} 分   入り直す値段 {e:.3f}({t:%m/%d %H:%M} UTC)", fontsize=13)
    if ok:
        _, risk, gain, _ = picture_gate.check(sg, e, q.r_stop, q.r_t2)
        text, color = f"入り直しの損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, e, q.r_stop, q.r_t2)}", "black"
    else:
        text, color = f"見送り: 入り直しの損切り幅 {q.r_R_pips} pips は 3 pips 未満(記録)", "#d00000"
    fig.text(.06, .922, text + "   ▲▼ = aの入った所、×= aの損切り、● = 入り直す所", fontsize=12, color=color)
    path = DOC / f"{q.no}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride82_scenes.csv", comment="#", parse_dates=["a_in_utc", "a_stop_utc", "r_in_utc", "signal_utc"])
    k = pd.read_csv(sc.TAB / "dride82_key.csv", comment="#", parse_dates=["a_in_utc"])
    p = k.merge(d, on=["name", "src", "side", "a_in_utc"], validate="one_to_one").sort_values("no").reset_index(drop=True)
    a, z = int(sys.argv[1]), int(sys.argv[2])
    m1, old = sc.load()
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a, min(z, len(p))):
        draw(p.iloc[i], m1, old)
    print("planned", len(p), "| drawn now", p.no[a:z].tolist(), p["name"][a:z].tolist(), "| max KB", max(f.stat().st_size for f in DOC.glob("X*.png")) // 1000)


if __name__ == "__main__":
    main()
