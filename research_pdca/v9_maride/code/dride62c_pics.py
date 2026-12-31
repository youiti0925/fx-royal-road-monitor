"""別ルートの実験。王道の検証ではない。観測専用 / READY通知不可 / 売買未使用。決まりは全部 AI の仮の決め方。
dride62b_scenes.csv の state=入る かつ left_first=1 を時刻順に全部描く。右端 = 新しい入る足(その先は描かない)。結果は読まない。
損切りを描くので scripts/picture_gate を使う(dride60_pics.panel の中でも使う)。
  python -B research_pdca/v9_maride/code/dride62c_pics.py"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import dride60_pics as p60  # noqa: E402  (scripts/ も sys.path に入る)
import picture_gate  # noqa: E402
import dride62b_table as tb  # noqa: E402

sc, plt, Image = p60.sc, p60.plt, p60.Image
DOC = p60.ROOT / "docs/research/v9_maride/dride62c"


def select():
    d = pd.read_csv(sc.TAB / "dride62b_scenes.csv", comment="#", parse_dates=["signal_utc", "in_utc", "in_utc_new"])
    d = d[d.state == "入る"].sort_values(["in_utc_new", "side"]).reset_index(drop=True)
    p = d[d.left_first == 1].reset_index(drop=True)
    assert len(p) == 24
    s = tb.scenes()[["side", "signal_utc", "target", "box_top", "box_bot"]]
    p = p.merge(s, on=["side", "signal_utc"], how="left", validate="one_to_one")
    p.insert(0, "name", [f"F{i + 1:02d}" for i in range(len(p))])
    return p


def old_line(ax, q):
    lo, hi = ax.get_ylim()
    assert lo <= q.old_price <= hi, q.name_
    ax.axhline(q.old_price, color="#808080", lw=1.1, ls=":", zorder=2)
    ax.text(.004, q.old_price, f"元の入る値段 {q.old_price:.3f}", color="#505050", fontsize=9, va="bottom",
            transform=ax.get_yaxis_transform(), zorder=7)


def draw(q, main, old):
    sg = 1 if q.side == "BUY" else -1
    s = "Bid" if sg > 0 else "Ask"
    past = main.iloc[:main.index.searchsorted(q.in_utc)]
    assert past.index.max() < q.in_utc
    one = sc.side_px(past, q.side)
    h4 = pd.concat([sc.side_px(old, q.side), one]).resample("4h").agg(sc.AGG).dropna()
    sma4 = h4.Close.rolling(20).mean()
    h4 = h4.iloc[-120:]
    h1 = one.resample("60min").agg(sc.AGG).dropna()
    sma1 = h1.Close.rolling(20, min_periods=1).mean()
    h1 = h1.iloc[-72:]
    m5 = one.resample("5min").agg(sc.AGG).dropna()
    m5 = m5[m5.index >= q.signal_utc - 3 * sc.H]  # 合図の足(signal_utc の前 1 時間)の 2 時間前から

    fig = plt.figure(figsize=(15, 14), dpi=90)
    ax = fig.add_axes([.06, .655, .82, .24])
    p60.panel(ax, h4, q, f"4時間足 {s} 入るまでの20日分(120本)。青緑の線 = 20本平均")
    ax.plot(np.arange(len(h4)), sma4.loc[h4.index], color="#008b8b", lw=1.5, zorder=2.5)
    old_line(ax, q)
    ax.set_xticks(range(0, len(h4), 12), [f"{t:%m/%d}" for t in h4.index[::12]], fontsize=8)

    ax = fig.add_axes([.06, .35, .82, .255])
    p60.panel(ax, h1, q, f"60分足 {s} 入るまでの3日分(72本)。黄色の帯 = 横ばいの6本、青緑の線 = 60分足の20本平均")
    v = sma1.loc[h1.index]
    lo, hi = ax.get_ylim()
    ax.plot(np.arange(len(h1)), v, color="#008b8b", lw=1.5, zorder=2.5)
    ax.set_ylim(lo, hi)
    if v.min() < lo or v.max() > hi:
        ax.set_title(ax.get_title(loc="left") + "(平均線の一部は枠の外)", fontsize=11, loc="left")
    idx = np.flatnonzero(h1.index < q.signal_utc - sc.H)[-6:]
    assert abs(h1.High.iloc[idx].max() - q.box_top) < 1e-4 and abs(h1.Low.iloc[idx].min() - q.box_bot) < 1e-4, q.name_
    ax.fill_between([idx[0] - .5, idx[-1] + .5], q.box_bot, q.box_top, color="#ffd000", alpha=.3, zorder=1)
    old_line(ax, q)
    ax.set_xticks(range(0, len(h1), 8), [f"{t:%m/%d %H}時" for t in h1.index[::8]], fontsize=8)

    ax = fig.add_axes([.06, .045, .82, .255])
    p60.panel(ax, m5, q, f"5分足 {s} 合図の足の2時間前から新しい入る足まで(時刻 UTC)。黄色 = 横ばいの値幅、紫の点線 = 合図の足の始まり")
    ax.axhspan(q.box_bot, q.box_top, color="#ffd000", alpha=.22, zorder=1)
    ax.axvline(m5.index.searchsorted(q.signal_utc - sc.H) - .5, color="#8030a0", lw=1.3, ls=":", zorder=2)
    old_line(ax, q)
    step = max(len(m5) // 12, 1)
    ax.set_xticks(range(0, len(m5), step), [f"{t:%H:%M}" for t in m5.index[::step]], fontsize=9)

    ok = picture_gate.check(sg, q.in_price, q.stop, q.target)[0]
    fig.text(.06, .975, f"{q.name_}  {'買い' if sg > 0 else '売り'}(戻りを確かめて入る形)   R {q.R_pips_new:.1f} pips   "
                        f"rr {q.rr_new:.2f}   {q.in_utc:%Y-%m-%d %H:%M} UTC   left_first {int(q.left_first)}   "
                        f"price_diff {q.price_diff_pips:+.1f} pips", fontsize=15)
    fig.text(.06, .948, picture_gate.headline(sg, q.in_price, q.stop, q.target)
             + "  [実験・AIの仮の決め方・売買未使用]  右端 = 新しい入る足(その先は描いていない)",
             fontsize=12, color="black" if ok else "#d00000")
    path = DOC / f"{q.name_}.png"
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
    m1, old = sc.load()
    for q in p.rename(columns={"name": "name_"}).itertuples(index=False):
        # panel は in_price / stop / target を入る値段・損切り・利確として描く
        v = q._asdict()
        v.update(old_price=q.in_price, in_price=q.in_price_new, stop=q.stop_new, in_utc=q.in_utc_new)
        draw(pd.Series(v), m1, old)
    with open(sc.TAB / "dride62c_key.csv", "w", encoding="utf-8") as fh:
        fh.write("# experiment only / not traded / AI-assumed. all state=入る and left_first=1 rows of dride62b_scenes.csv in in_utc_new order. No outcomes.\n")
        p[["name", "side", "in_utc_new"]].to_csv(fh, index=False)
    print("pictures", len(list(DOC.glob("F*.png"))), "max bytes", max(f.stat().st_size for f in DOC.glob("F*.png")))


if __name__ == "__main__":
    main()
