"""別ルートの実験。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride83 の場面を入る所まで描く(その後は描かない・結果の表は読まない)。損切りを描くので scripts/picture_gate を使う。
  python -B research_pdca/v9_maride/code/dride83_pics.py 最初 最後"""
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
DOC = sc.ROOT / "docs/research/v9_maride/dride83"


def draw(q, prevs, main, old):
    """prevs: 同じ回の前の入り直し(k が小さい順)。"""
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    t, a_in, a_out = q.r_in_utc, q.a_in_utc, q.a_stop_utc
    past = main.iloc[:main.index.searchsorted(t)]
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
    levels = [(e, "black", "-", 1.2, f"{picture_gate.entry_label(sg, e, q.r_stop, q.r_t2) if ok else '見送り(幅3pips未満)'}(入り直し{q.k}) {e:.3f}"),
              (q.r_stop, "#d00000", ":", 1.8, f"今回の損切り {q.r_stop:.3f}"),
              (q.r_t2, "#008a2e", "-", 1.3, f"利確2倍 {q.r_t2:.3f}"),
              (q.line, PURPLE, "-", 1.5, f"線 {q.line:.3f}"),
              (q.a_in_price, "#666666", "--", 1.0, f"aの入った値段 {q.a_in_price:.3f}"),
              (q.a_stop, "#b07070", "--", 1.0, f"aの損切り {q.a_stop:.3f}")]
    if q.k == 1:
        levels.append((q.old_r_stop, "#aaaaaa", ":", 1.6, f"dride82の損切り {q.old_r_stop:.3f}"))
    marks = [("aの入った所", a_in, q.a_in_price, "^" if sg > 0 else "v", 11, "black", -.7), ("aの損切り", a_out, q.a_stop, "x", 12, "#0050ff", .7)]
    for p in prevs:
        marks.append((f"{p.k}回目の入り直し", p.r_in_utc, p.r_in_price, "o", 8, "#c9a06a", -.4))
        marks.append((f"{p.k}回目の損切り", p.stop_utc, p.r_stop, "x", 10, "#7a3db8", .4))
    marks.append(("入り直す所", t, e, "o", 10, "#e07800", 0))
    spec = ((h1, f"60分足 {s} aの入る72本前から入り直す足まで(最後は途中)。黄色 = 箱、青緑 = 日足の20本平均"),
            (f5, f"5分足 {s} " + ("長いので入り直す足の前12時間" if long_wait else "aの入る3時間前から入り直す足まで")),
            (f1, f"1分足 {s} 入り直す足の90分前から"))
    fig = plt.figure(figsize=(15, 14), dpi=90)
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
            p82.relabel(ax, levels)
            keep = ax.get_ylim()
            ax.plot(np.arange(len(f)), sma, color="#008b8b", lw=1.6, zorder=2.5)
            ax.set_ylim(keep)
            box = h_all[h_all.index < q.signal_utc - H]
            n = next(n for n in (4, 6, 8, 12) if abs(box.High.iloc[-n:].max() - q.box_top) < 1e-4 and abs(box.Low.iloc[-n:].min() - q.box_bot) < 1e-4)
            z = int((f.index < q.signal_utc - H).sum())
            ax.fill_between([z - n - .5, z - .5], q.box_bot, q.box_top, color="#ffd000", alpha=.35, zorder=1)
        else:
            ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.2, zorder=1)
            p82.relabel(ax, levels)
        missing = []
        for label, when, price, marker, size, color, dx in marks:
            if when - M >= f.index[0]:
                ax.plot(at(when - M) + (dx if i == 0 else 0), price, marker=marker, ms=size, mew=3 if marker == "x" else 1, color=color, ls="", zorder=10)
            else:
                missing.append(label)
        if missing:
            notes.append("・".join(missing) + "は左の図の外")
        ax.set_title(title + ("  ※" + "・".join(notes) if notes else ""), fontsize=11, loc="left")
        step = max(len(f) // 10, 1)
        ax.set_xticks(range(0, len(f), step), [f"{x:%m/%d %H:%M}" for x in f.index[::step]], fontsize=8)
    fig.text(.06, .972, f"{q.no}({q['name']})  {'買い' if sg > 0 else '売り'}   入り直し {q.k}回目   aの入った値段 {q.a_in_price:.3f}({a_in:%Y-%m-%d %H:%M} UTC)   aの損切り幅 {q.a_R_pips} pips", fontsize=15)
    fig.text(.06, .947, f"直前の損切りから {int(q.wait_minutes)} 分   入り直す値段 {e:.3f}({t:%m/%d %H:%M} UTC)", fontsize=13)
    if ok:
        _, risk, gain, _ = picture_gate.check(sg, e, q.r_stop, q.r_t2)
        text, color = f"損切り幅 {risk} pips / 利確幅 {gain} pips   {picture_gate.headline(sg, e, q.r_stop, q.r_t2)}", "black"
    else:
        text, color = f"見送り: 損切り幅 {q.r_R_pips} pips は 3 pips 未満(記録)", "#d00000"
    fig.text(.06, .922, text + "   ▲▼ = aの入った所、青× = aの損切り、橙● = 今回入る所" + ("、茶● 紫× = 前の入り直しと損切り" if prevs else ""), fontsize=11, color=color)
    path = DOC / f"{q.no}.png"
    fig.savefig(path)
    plt.close(fig)
    for colors in (256, 128, 64, 32):
        Image.open(path).convert("RGB").quantize(colors, dither=Image.Dither.NONE).save(path, optimize=True)
        if path.stat().st_size <= 300_000:
            break
    assert path.stat().st_size <= 300_000


def main():
    d = pd.read_csv(sc.TAB / "dride83_scenes.csv", comment="#", parse_dates=["a_in_utc", "r_in_utc", "prev_stop_utc"])
    a = pd.read_csv(sc.TAB / "dride82_scenes.csv", comment="#", parse_dates=["a_stop_utc", "signal_utc"])
    key = pd.read_csv(sc.TAB / "dride83_key.csv", comment="#")
    d = d.merge(a[["name", "src", "a_in_price", "a_stop", "a_R_pips", "a_stop_utc", "line", "box_top", "box_bot", "signal_utc"]], on=["name", "src"], validate="many_to_one")
    # 前の回の損切りに掛かった足の終わり = 次の行の prev_stop_utc
    nxt = {(r.name_, r.src, r.k - 1): r.prev_stop_utc for r in d.rename(columns={"name": "name_"}).itertuples() if r.k > 1}
    p = key.merge(d, on=["name", "src", "k"], validate="one_to_one").sort_values("no").reset_index(drop=True)
    a0, z = int(sys.argv[1]), int(sys.argv[2])
    m1, old = sc.load()
    DOC.mkdir(parents=True, exist_ok=True)
    for i in range(a0, min(z, len(p))):
        q = p.iloc[i]
        prevs = []
        for r in d[(d["name"] == q["name"]) & (d.src == q.src) & (d.k < q.k)].sort_values("k").to_dict("records"):
            prevs.append(pd.Series(dict(r, stop_utc=nxt[(q["name"], q.src, r["k"])])))
        draw(q, prevs, m1, old)
    files = list(DOC.glob("*.png"))
    print("planned", len(p), "| drawn now", len(p.no[a0:z]), "| files", len(files), "max KB", max(f.stat().st_size for f in files) // 1000)


if __name__ == "__main__":
    main()
