"""round21 の絵とページ。どの絵も判断の足まで(plain17 の save が1分足と突き合わせる)。成績は計算しない。
python plain21.py          絵とページ
python plain21.py verify   描き直して同じ絵か・判断の足より後の足が無いか
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import entry21 as E          # 先に読む(キャッシュの場所を決める)
import plain17 as D

import numpy as np
import pandas as pd
from matplotlib.patches import Ellipse

BARS = D.BARS
PNG = E.OUT / "pictures"
PAGE = D.REPO / "docs/research/round21/index.html"
N_DRAW = 15
D.FMT.update({"M30": "%-m/%-d %H時", "H4": "%-m/%-d"})
PAGE_LADDERS = {"S1": "1時間足の波 → 5分足で入る", "S7": "15分足の波 → 5分足で入る", "S6": "1時間足の波 → 15分足で入る"}
ZONE = E.ZONES["z38"]
KINDWORD = {"long": {"P": "下ひげの長い足", "E": "包み足", "H": "はらみ足のあと上抜け", "L": "大きい陽線"},
            "short": {"P": "上ひげの長い足", "E": "包み足", "H": "はらみ足のあと下抜け", "L": "大きい陰線"}}


def words(r):
    return "・".join(KINDWORD[r.side][k] for k in r.types.split("+"))


def zone(ax, r):
    a, b = sorted(r.wave_end - f * (r.wave_end - r.wave_start) for f in ZONE)
    ax.axhspan(a, b, color=D.BAND, alpha=.38, lw=0, zorder=1)
    return a, b


def big_picture(head, ladder, r, path):
    wave, entry = E.LADDERS[ladder][0], E.LADDERS[ladder][1]
    d, closed = D.upto(r, entry, wave)
    cut = closed - min(closed, 2400)
    assert closed - 1 == int(r.j)
    i0 = int(r.start_p)
    x_end = int(np.searchsorted(BARS[wave].t.values, BARS[entry].t.values[int(r.end_i)], side="right")) - 1
    first = max(cut, min(i0 - 50, closed - 90))
    d = d.iloc[first - cut:].reset_index(drop=True)
    x0, x1, last = i0 - first, x_end - first, len(d) - 1
    long = r.side == "long"
    assert 0 <= x0 < x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < E.PR.EPS, ("start", head)
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < E.PR.EPS, ("end", head)
    fig, ax = D.frame(f"{head}　① 大きく見た図({D.NAME[wave]})")
    D.candles(ax, d)
    blo, bhi = zone(ax, r)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=D.BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=D.BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.12
    ylim = (ylo - pad, yhi + pad)
    right = last + len(d) * 0.30
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, right)
    ax.hlines(r.target, x1, right, color=D.GREEN, lw=2.5, zorder=4.5)
    ax.text(right, r.target, "利確", fontsize=13, color=D.GREEN, ha="right", va="bottom" if long else "top", zorder=6)
    D.marks(ax, r, last, ylim, blo, bhi)
    D.dates(ax, d, D.FMT[wave])
    D.save(fig, path)


def middle_picture(head, ladder, r, path):
    entry, mid = E.LADDERS[ladder][1], E.LADDERS[ladder][3]
    d = D.upto(r, entry, mid)[0]
    n = 300 if mid == entry else 120
    d = d.iloc[max(0, len(d) - n):].reset_index(drop=True)
    last = len(d) - 1
    fig, ax = D.frame(f"{head}　② 中くらいの図({D.NAME[mid]})")
    D.candles(ax, d)
    blo, bhi = zone(ax, r)
    ylo, yhi = min(d.l.min(), r.entry), max(d.h.max(), r.entry)
    pad = (yhi - ylo) * 0.14
    ylim = (ylo - pad, yhi + pad)
    right = last + max(34, len(d) * 0.28)
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, right)
    if ylim[0] < r.target < ylim[1]:
        ax.hlines(r.target, last - len(d) * 0.3, right, color=D.GREEN, lw=2.5, zorder=4.5)
    D.marks(ax, r, last, ylim, blo, bhi)
    D.dates(ax, d, D.FMT[mid])
    D.save(fig, path)


def entry_picture(head, ladder, r, path):
    entry = E.LADDERS[ladder][1]
    base = BARS[entry]
    t, lo_i, e5 = int(r.i), int(r.low_i), int(r.end_i)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < E.PR.EPS
    long = r.side == "long"
    sg = 1 if long else -1
    ext = base.l if long else base.h
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < E.PR.EPS and (r.stop - low) * sg < 0, head
    after = ext.iloc[e5 + 1:t + 1]
    assert abs((after.min() if long else after.max()) - low) < E.PR.EPS, head       # 押しの一番先
    first = max(0, t - 200, min(t - 60, e5 - 8))
    d = base.iloc[first:t + 1].reset_index(drop=True)                            # 判断の足まで
    last = len(d) - 1
    fig, ax = D.frame(f"{head}　③ 入る所({D.NAME[entry]})")
    D.candles(ax, d)
    blo, bhi = zone(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.8 <= r.target <= yhi + span * 0.8
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    span = yhi - ylo
    ylim = (ylo - span * (0.28 if long else 0.20), yhi + span * (0.20 if long else 0.28))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = D.AXH / step
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    assert y1 > y0, ("帯が絵の外", head)
    D.box(ax, len(d) * 0.01, (y0 + y1) / 2, "帯", "#8a6500", 17)
    # 反転の足を丸で囲む(はらみ足は親の足から)
    k = t - first
    k0 = k - 2 if r.types == "H" else (k - 1 if "H" in r.types.split("+") or "E" in r.types.split("+") else k)
    part = d.iloc[k0:k + 1]
    h, l = part.h.max(), part.l.min()
    ax.add_patch(Ellipse(((k0 + k) / 2, (h + l) / 2), (k - k0 + 1) + len(d) * 0.045, (h - l) * 1.25 + 26 / ppp,
                         fill=False, ec="#e66a00", lw=3, zorder=9))
    ty = l - 40 / ppp if long else h + 40 / ppp
    ax.annotate(words(r), ((k0 + k) / 2, l - 12 / ppp if long else h + 12 / ppp), xytext=(min(k, last * 0.62), ty),
                textcoords="data", fontsize=16, color="#b45000", ha="center", va="top" if long else "bottom", zorder=11,
                bbox=dict(fc="white", ec="#e66a00", lw=2, pad=3), arrowprops=dict(arrowstyle="-", color="#e66a00", lw=1.5))
    x_from = last - len(d) * 0.10
    ax.hlines(r.stop, x_from, right, color=D.RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.target, x_from, right, color=D.GREEN, lw=3.5, zorder=6)
    tshow = r.target if near else (ylim[1] if long else ylim[0])
    edge = step * 0.045
    ys = D.spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    D.box(ax, xr, ys[0], f"損切り {r.stop:.{E.PR.DEC}f}", D.RED, ha="right", fs=18)
    arrow = "" if near else (" ↑上" if long else " ↓下")
    D.box(ax, xr, ys[1], f"利確 {r.target:.{E.PR.DEC}f}{arrow}", D.GREEN, ha="right", fill=not near, fs=18)
    dy = sg * 45
    if abs((ys[1] - r.entry) * ppp - dy) < 50:
        dy = -sg * 10
    ax.plot([last], [r.entry], "o", color=D.BLACK, ms=8, zorder=10)
    ax.annotate(f"ここで{D.side_words(r)[0]}\n{r.entry:.{E.PR.DEC}f}", (last, r.entry), xytext=(75, dy), textcoords="offset points",
                fontsize=17, color="white", ha="center", va="center", zorder=11, bbox=dict(fc=D.BLACK, ec=D.BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=D.BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    D.dates(ax, d, D.FMT[entry])
    D.save(fig, path)


DRAW = (big_picture, middle_picture, entry_picture)


def every_kth(n, k):
    return list(range(n)) if n <= k else [int((i + .5) * n / k) for i in range(k)]


def plan():
    number = 0
    for n in PAGE_LADDERS:
        s = E.load(n)["res"]["z38", "ANY"]
        for idx in every_kth(len(s), N_DRAW):
            number += 1
            yield n, number, idx, len(s), next(s.iloc[[idx]].itertuples())


def files_of(folder, ladder, idx):
    return [folder / f"{ladder}_{idx + 1:03d}_{x}.webp" for x in D.KINDS]


def draw(ladder, number, r, files):
    D.CHECKS.append(dict(ladder=ladder, number=number, decision_utc=r.time))
    head = f"{number}番 {D.side_words(r)[0]}"
    for f, file in zip(DRAW, files):
        f(head, ladder, r, file)
    return D.CHECKS[-1]


def write_page(cards):
    t = pd.read_csv(E.OUT / "variants.csv", encoding="utf-8-sig")
    get = lambda n, z, rule: t[(t.ladder == n) & (t.zone == E.ZLABEL[z]) & (t.candle_rule == E.RULES[rule])].iloc[0]
    rows = ""
    for n, label in (("S1", "1時間足の波→5分足"), ("S7", "15分足の波→5分足"), ("S6", "1時間足の波→15分足"),
                     ("S2", "30分足の波→5分足"), ("S5", "4時間足の波→15分足"), ("S4", "1時間足の波→1分足")):
        a = get(n, "z38", "ANY")
        rows += (f"<tr><td>{label}</td><td><b>{a.per_month:.1f}</b></td><td>{get(n, 'z38', 'STRICT').per_month:.1f}</td>"
                 f"<td>{get(n, 'z50', 'ANY').per_month:.1f}</td><td>{a.stop_pips_median:.0f}</td><td>{a.target_pips_median:.0f}</td></tr>")
    top = ("<p>入れる場面の数です(ドル円、2022年1月〜2025年6月。勝ち負けではありません)。</p>"
           "<table><tr><th>組</th><th>月に何回</th><th>大きい足だけ<br>(月)</th><th>帯を50〜61.8%<br>にすると(月)</th>"
           "<th>損切り<br>pips</th><th>利確<br>pips</th></tr>" + rows + "</table>"
           "<p>組どうしは同じ波を見ているので、足し算はできません。pips は真ん中の値です。</p>"
           "<p>決まり: 波の戻りが黄色の帯(38.2〜61.8%。資料の50〜61.8%より広くしています)に来て、"
           "そこで反転の足(長いひげ・包み足・はらみ足のあと抜け・大きい足)が出たら、その足の終わりで入る。"
           "損切りは戻りの一番先の少し外。利確は波の先。利確が損切りの2倍より小さい時は入らない。</p>"
           "<p>1枚目: 大きい流れ(青い線が今の波、黄色が帯、緑が利確)。<br>2枚目: 一段細かい足。<br>"
           "3枚目: 入る所。反転の足を丸で囲み、損切り(赤)と利確(緑)を引いています。</p>")
    secs = ""
    for n, label in PAGE_LADDERS.items():
        total = int(get(n, "z38", "ANY").scenes)
        secs += f"<h2>{label}({total}のうち{min(total, N_DRAW)})</h2>" + "".join(cards.get(n, []))
    PAGE.write_text(D.html_page("入る所 21回目", top + secs,
                    "table{border-collapse:collapse;background:#fff;width:100%}td,th{border:1px solid #bbb;padding:3px;text-align:center;font-size:13px}"),
                    encoding="utf-8")


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    rows, cards = [], {}
    for ladder, number, idx, total, r in plan():
        files = files_of(PNG, ladder, idx)
        c = draw(ladder, number, r, files)
        rows.append(dict(**c, scene=idx + 1, scenes_in_ladder=total, time_japan=D.jst(r.time).strftime("%Y-%m-%d %H:%M"),
                         side=D.side_words(r)[0], types=words(r), entry=r.entry, stop=r.stop, target=r.target, stop_pips=r.stop_pips,
                         target_pips=r.target_pips, rr=r.rr, minutes_from_low=r.minutes,
                         **{x + "_picture": "pictures/" + f.name for x, f in zip(D.KINDS, files)}))
        cards.setdefault(ladder, []).append(
            f'<section><h3><b>{number}番</b> {D.day(r)} <span>{D.side_words(r)[0]}</span></h3>'
            f'<p>{words(r)}。損切り {r.stop_pips:.0f}pips、利確 {r.target_pips:.0f}pips</p>'
            + "".join(D.img(p, f"{number}番 {a}") for a, p in zip(D.ALTS, files)) + "</section>")
    for row in rows:
        for k in D.KINDS:
            assert pd.Timestamp(row[k + "_last_minute_utc"]) < pd.Timestamp(row["decision_utc"])
    pd.DataFrame(rows).to_csv(E.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    write_page(cards)
    print("pictures", len(rows) * 3, "page MB", round(PAGE.stat().st_size / 1e6, 2))


def verify():
    tmp = Path(E.SCRATCH) / "verify21"
    tmp.mkdir(parents=True, exist_ok=True)
    page = PAGE.read_text(encoding="utf-8")
    out = []
    for ladder, number, idx, total, r in plan():
        files = files_of(tmp, ladder, idx)
        c = draw(ladder, number, r, files)
        for k, f in zip(D.KINDS, files):
            out.append(dict(picture=f.name, decision_utc=r.time, last_minute_utc=c[k + "_last_minute_utc"], candles=c[k + "_candles"],
                            bar_after_decision=pd.Timestamp(c[k + "_last_minute_utc"]) >= pd.Timestamp(r.time),
                            redraw_same=f.read_bytes() == (PNG / f.name).read_bytes(),
                            in_page=D.img(PNG / f.name, "x").split("src=")[1] in page))
    o = pd.DataFrame(out)
    o.to_csv(E.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()))


if __name__ == "__main__":
    verify() if "verify" in sys.argv else main()
