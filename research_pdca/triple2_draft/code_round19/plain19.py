"""round19 の絵とページ(plain18 の写し。部品は code_round17/plain17.py)。判断の足まで。成績は計算しない。
python plain19.py         絵とページを作る
python plain19.py verify  描き直して同じ絵か・判断の足より後の足が無いか
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import legwave as W           # 先に読む(キャッシュの場所を決める)
import run19 as R
import plain17 as D

import numpy as np
import pandas as pd

F = W.F
S = 5
BARS = D.BARS
PNG = W.OUT / "pictures"
PAGE = D.REPO / "docs/research/round19/index.html"
N_DRAW = 15
ZIG = "#5b7089"
TITLE = {"S1": "① 1時間足の波 → 5分足で入る", "S6": "② 1時間足の波 → 15分足で入る", "S4": "③ 1時間足の波 → 1分足で入る"}
D.FMT.update({"M30": "%-m/%-d %H時", "H4": "%-m/%-d"})
ZZ = {}


def full_zigzag(tf, upto_j):
    if tf not in ZZ:
        ZZ[tf] = F.low_first(BARS[tf], BARS["M1"], S)[0], F.pivot_flags(BARS[tf].h.values, BARS[tf].l.values, S)
    lf, (hi, lo) = ZZ[tf]
    h, l = BARS[tf].h.values, BARS[tf].l.values
    seq = []
    for j in range(max(upto_j - 1500, 0), upto_j - S + 1):
        todo = [("H", hi, h), ("L", lo, l)]
        if j in lf:
            todo.reverse()
        for kind, flag, price in todo:
            if flag[j]:
                F.push_pivot(seq, kind, j, price[j])
    return seq


def zone(ax, r):
    end, start = r.wave_end, r.wave_start
    a, b = sorted([end - .382 * (end - start), end - .618 * (end - start)])
    ax.axhspan(a, b, color=D.BAND, alpha=.38, lw=0, zorder=1)
    return a, b


def day_lines(ax, r, ylim, x0, x1):
    close = np.datetime64(r.time)
    n = int(np.searchsorted(BARS["D"].end.values, close, side="right"))
    d = BARS["D"].iloc[n - 1]
    for v, text in ((d.h, "前の日の高値"), (d.l, "前の日の安値")):
        if ylim[0] < v < ylim[1]:
            ax.hlines(v, x0, x1, color="#7b3fb5", lw=0.9, linestyles=(0, (6, 4)), zorder=1.5)
            ax.text(x0 + (x1 - x0) * 0.04, v, text, fontsize=10, color="#7b3fb5", va="bottom", zorder=3)


def big_picture(head, ladder, r, path):
    wave, entry = W.LADDERS[ladder][0], W.LADDERS[ladder][1]
    d, closed = D.upto(r, entry, wave)
    cut = closed - min(closed, 2400)
    assert closed - 1 == int(r.j)
    zz = full_zigzag(wave, int(r.j))
    x_end = int(np.searchsorted(BARS[wave].t.values, BARS[entry].t.values[int(r.end_i)], side="right")) - 1
    i0 = int(r.start_p)
    first = max(cut, min(i0 - 60, closed - 100))
    d = d.iloc[first - cut:].reset_index(drop=True)
    x0, x1, last = i0 - first, x_end - first, len(d) - 1
    long = r.side == "long"
    assert 0 <= x0 < x1 <= last
    assert abs((d.l if long else d.h).iloc[x0] - r.wave_start) < 0.002, ("start", head)
    assert abs((d.h if long else d.l).iloc[x1] - r.wave_end) < 0.002, ("end", head)
    fig, ax = D.frame(f"{head}　① 大きく見た図({D.NAME[wave]})")
    D.candles(ax, d)
    blo, bhi = zone(ax, r)
    pts = [(j - first, p) for _, j, p in zz if j >= first]
    assert all(x <= last - S + 1 for x, _ in pts)
    if pts:
        ax.plot(*zip(*pts), color=ZIG, lw=1.4, zorder=3)
    ax.plot([x0, x1], [r.wave_start, r.wave_end], color=D.BLUE, lw=5, zorder=4, solid_capstyle="round")
    ax.plot([x0, x1], [r.wave_start, r.wave_end], "o", color=D.BLUE, ms=9, zorder=5)
    ylo, yhi = min(d.l.min(), blo), max(d.h.max(), bhi)
    pad = (yhi - ylo) * 0.12
    ylim = (ylo - pad, yhi + pad)
    right = last + len(d) * 0.30
    ax.set_ylim(*ylim)
    ax.set_xlim(-2, right)
    day_lines(ax, r, ylim, -2, right)
    D.marks(ax, r, last, ylim, blo, bhi)
    D.dates(ax, d, D.FMT[wave])
    D.save(fig, path)


def middle_picture(head, ladder, r, path):
    entry, mid = W.LADDERS[ladder][1], W.LADDERS[ladder][3]
    d = D.upto(r, entry, mid)[0]
    d = d.iloc[max(0, len(d) - 120):].reset_index(drop=True)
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
    day_lines(ax, r, ylim, -2, right)
    D.marks(ax, r, last, ylim, blo, bhi)
    D.dates(ax, d, D.FMT[mid])
    D.save(fig, path)


def entry_picture(head, ladder, r, path):
    entry = W.LADDERS[ladder][1]
    base = BARS[entry]
    t = int(r.i)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < 0.002
    lo_i, nk, q, p1 = int(r.low_i), int(r.neck_i), int(r.low2_i), int(r.test1_i)
    first = max(0, min(t - 90, lo_i - 30, nk - 12, p1 - 15))
    d = base.iloc[first:t + 1].reset_index(drop=True)                    # 判断の足まで
    last = len(d) - 1
    long = r.side == "long"
    sg = 1 if long else -1
    word, _, bottom = D.side_words(r)
    ext = base.l if long else base.h
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < 0.002 and abs((base.h if long else base.l).iloc[nk] - r.neck) < 0.002, head
    after2 = ext.iloc[q + 1:t + 1]                                       # 2回目の後、損切りを越えた足が無い
    assert (after2.min() > r.stop - 0.0006) if long else (after2.max() < r.stop + 0.0006), head
    fig, ax = D.frame(f"{head}　③ 入る所({D.NAME[entry]})")
    D.candles(ax, d)
    blo, bhi = zone(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.6 <= r.g1 <= yhi + span * 0.6
    if near:
        ylo, yhi = min(ylo, r.g1), max(yhi, r.g1)
    span = yhi - ylo
    ylim = (ylo - span * (0.24 if long else 0.30), yhi + span * (0.30 if long else 0.24))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = D.AXH / step
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    day_lines(ax, r, ylim, -2, right)
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    assert y1 > y0, ("帯が絵の外", head)
    D.box(ax, len(d) * 0.01, y1 - 13 / ppp if y1 - y0 > 30 / ppp else (y0 + y1) / 2, "帯", "#8a6500", 17)
    xa = max(min(p1, lo_i) - first - 3, 0)
    ax.hlines(r.neck, xa, last + 2, color=D.BLACK, lw=3.5, zorder=5)
    ax.plot([nk - first], [r.neck], "o", color=D.BLACK, ms=10, mec="white", mew=1.5, zorder=8)
    ax.text(last + len(d) * 0.03, r.neck, "ネック", fontsize=18, zorder=8, ha="left", va="center",
            bbox=dict(fc="white", ec="none", pad=1, alpha=0.85))
    x = lo_i - first
    ax.plot([x], [low], "o", ms=13, color=D.BLUE, mec="white", mew=2, zorder=9)
    ax.text(min(max(x, len(d) * 0.14), last * 0.88), low - 16 / ppp * sg, bottom, color=D.BLUE, fontsize=17, ha="center",
            va="top" if long else "bottom", zorder=9, bbox=dict(fc="white", ec=D.BLUE, lw=1.5, pad=2))
    assert first <= p1 < nk < q <= t - 3 and q - p1 >= 6 and 12 <= int(r.span) <= 136, head
    for mark, i in (("1", p1), ("2", q)):
        ax.plot([i - first], [ext.iloc[i]], "o", ms=12, color="#ff8c00", mec="black", mew=1.5, zorder=10)
        ax.annotate(mark, (i - first, ext.iloc[i]), xytext=((-1 if mark == "1" else 1) * 15, 0), textcoords="offset points",
                    color="black", fontsize=17, ha="center", va="center", zorder=10)
    x_from = last - len(d) * 0.07
    ax.hlines(r.stop, x_from, right, color=D.RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.g1, x_from, right, color=D.GREEN, lw=3.5, zorder=6)
    if ylim[0] < r.ext127 < ylim[1]:                                     # 参考の線(範囲は広げない)
        ax.hlines(r.ext127, x_from, right, color=D.GREEN, lw=1.2, linestyles=(0, (3, 3)), zorder=5)
        ax.text(x_from, r.ext127, "参考", fontsize=11, color=D.GREEN, va="bottom", ha="left", zorder=6)
    tshow = r.g1 if near else (ylim[1] if r.g1 > r.entry else ylim[0])
    edge = step * 0.045
    ys = D.spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    D.box(ax, xr, ys[0], f"損切り {r.stop:.3f}", D.RED, ha="right", fs=18)
    arrow = "" if near else (" ↑上" if r.g1 > r.entry else " ↓下")
    D.box(ax, xr, ys[1], f"利確 {r.g1:.3f}{arrow}", D.GREEN, ha="right", fill=not near, fs=18)
    dx, dy = 52, sg * 50
    if abs((ys[1] - r.entry) * ppp - dy) < 60:
        dx = -150
    ax.plot([last], [r.entry], "o", color=D.BLACK, ms=9, zorder=10)
    ax.annotate(f"{'抜けてすぐ' if r.kind == 'A' else '戻ってから'}で{word}\n{r.entry:.3f}", (last, r.entry), xytext=(dx, dy),
                textcoords="offset points", fontsize=17, color="white", ha="center", va="center", zorder=11,
                bbox=dict(fc=D.BLACK, ec=D.BLACK, pad=4), arrowprops=dict(arrowstyle="->", color=D.BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    D.dates(ax, d, D.FMT[entry])
    D.save(fig, path)


DRAW = (big_picture, middle_picture, entry_picture)


def plan():
    number = 0
    for ladder in TITLE:
        s = W.firsts(R.load(ladder)["res"]["PIC"])
        total = len(s)
        for idx in (range(total) if total <= N_DRAW else [int((k + .5) * total / N_DRAW) for k in range(N_DRAW)]):
            number += 1
            yield ladder, number, idx, total, next(s.iloc[[idx]].itertuples())


def draw(ladder, number, idx, r, files):
    D.CHECKS.append(dict(ladder=ladder, number=number, entry_type=r.kind, decision_utc=r.time))
    head = f"{number}番 {D.side_words(r)[0]}"
    for f, file in zip(DRAW, files):
        f(head, ladder, r, file)
    return D.CHECKS[-1]


def files_of(folder, ladder, idx):
    return [folder / f"{ladder}_{idx + 1:03d}_{x}.webp" for x in D.KINDS]


def main():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    rows, cards = [], {k: [] for k in TITLE}
    for ladder, number, idx, total, r in plan():
        files = files_of(PNG, ladder, idx)
        c = draw(ladder, number, idx, r, files)
        rows.append(dict(**c, scene_in_ladder=idx + 1, scenes_in_ladder=total, time_japan=D.jst(r.time).strftime("%Y-%m-%d %H:%M"),
                         side=D.side_words(r)[0], form=r.form, retrace=r.retrace, leg_pips=r.leg_pips, entry=r.entry, stop=r.stop,
                         target=r.g1, ref127=r.ext127, stop_pips=r.stop_pips, target_pips=r.target_pips, target_over_stop=r.rr1,
                         hours_from_extreme=r.hours, **{x + "_picture": "pictures/" + f.name for x, f in zip(D.KINDS, files)}))
        cards[ladder].append(f'<section><h3><b>{number}番</b> {D.day(r)} <span>{D.side_words(r)[0]}</span></h3>'
                             + "".join(D.img(p, f"{number}番 {a}") for a, p in zip(D.ALTS, files)) + "</section>")
    for row in rows:
        for k in D.KINDS:
            assert pd.Timestamp(row[k + "_last_minute_utc"]) < pd.Timestamp(row["decision_utc"])
    pd.DataFrame(rows).to_csv(W.OUT / "pictures.csv", index=False, encoding="utf-8-sig")

    t = pd.read_csv(W.OUT / "variants.csv", encoding="utf-8-sig").set_index(["ladder", "variant"])
    nums = "".join(f"<tr><td>{v[:1]}</td><td>{t.scenes[k, 'BASE']}</td><td><b>{t.scenes[k, 'PIC']}</b></td><td>{t.per_month[k, 'PIC']}</td>"
                   f"<td>{t.stop_pips[k, 'PIC']:.0f}</td><td>{t.target_pips[k, 'PIC']:.0f}</td><td>{t.stop_under10[k, 'PIC']}</td></tr>"
                   for k, v in TITLE.items())
    top = ("<p>小さい波で何度も入る形に近づけました。3年半の場面の数です(勝ち負けではありません)。</p>"
           "<table><tr><th>組</th><th>前の決まり</th><th>今回</th><th>月に</th><th>損切り幅<br>(真ん中,pips)</th><th>利確幅<br>(真ん中,pips)</th>"
           "<th>損切り10pips<br>より近い</th></tr>" + nums + "</table>"
           "<p>変えた所: 待つ足を27本から12本に。抜けた足が大きくてもすぐ入る。"
           "利確は損切りの1.5倍以上(資料は2倍以上。ここは仮)。流れがわずかな物は外す。</p>"
           "<p>1枚目: 大きな流れ(青い線が今の1本、黄色が戻りの帯)。<br>\n"
           "2枚目: 一段細かい足。<br>\n"
           "3枚目: 入る所(黒い点)、損切り(赤)、利確(緑)、2回試した所(橙の1と2)。緑の点線がある絵では、それは参考の線です。</p>"
           "<p>番号ごとに、入るなら○、入らないなら×を教えてください。</p>")
    secs = "".join(f"<h2>{v}({'全部' if t.scenes[k, 'PIC'] <= N_DRAW else str(t.scenes[k, 'PIC']) + 'のうち' + str(N_DRAW)})</h2>"
                   + "".join(cards[k]) for k, v in TITLE.items())
    PAGE.write_text(D.html_page("入る所 19回目", top + secs, "table{border-collapse:collapse;background:#fff;width:100%}td,th{border:1px solid #bbb;padding:3px;text-align:center;font-size:13px}"), encoding="utf-8")
    print("scenes", len(rows), "pictures", len(rows) * 3, "page MB", PAGE.stat().st_size / 1e6)


def verify():
    tmp = Path(W.SCRATCH) / "verify19"
    tmp.mkdir(parents=True, exist_ok=True)
    page = PAGE.read_text(encoding="utf-8")
    saved = pd.read_csv(W.OUT / "pictures.csv", encoding="utf-8-sig")
    out = []
    for ladder, number, idx, total, r in plan():
        files = files_of(tmp, ladder, idx)
        c = draw(ladder, number, idx, r, files)
        for k, f in zip(D.KINDS, files):
            same = f.read_bytes() == (PNG / f.name).read_bytes()
            inpage = D.img(PNG / f.name, "x").split("src=")[1] in page
            late = pd.Timestamp(c[k + "_last_minute_utc"]) >= pd.Timestamp(r.time)
            out.append(dict(picture=f.name, number=number, decision_utc=r.time, last_minute_utc=c[k + "_last_minute_utc"],
                            candles=c[k + "_candles"], bar_after_decision=late, redraw_same=same, in_page=inpage))
    o = pd.DataFrame(out)
    o.to_csv(W.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()), "csv rows", len(saved))


if __name__ == "__main__":
    verify() if "verify" in sys.argv else main()
