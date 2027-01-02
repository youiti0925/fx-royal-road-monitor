"""round22 の絵とページ。大きい図・中くらいの図は round21 と同じ。入る所だけ、小さい山と谷の印を足した。
どの絵も判断の足まで(plain17 の save が1分足と突き合わせる)。成績は計算しない。
python plain22.py draw <C1|C2_6|C3>   絵      python plain22.py page   ページ
python plain22.py verify <版>         描き直して同じ絵か・判断の足より後の足が無いか
"""
import sys
from types import SimpleNamespace
from pathlib import Path

sys.dont_write_bytecode = True
import entry22 as E          # 先に読む
import plain21 as R21        # round21 の大きい図・中くらいの図
import plain17 as D

import numpy as np
import pandas as pd
from matplotlib.patches import Ellipse

BARS = D.BARS
PNG = E.OUT / "pictures"
PAGE = D.REPO / "docs/research/round22/index.html"
N_DRAW = 12
DRAW_V = {"C1": "C1", "C2_6": "C2", "C3": "C3"}
DRAW_L = ("S1", "S7")
ORANGE, PURPLE = "#e66a00", "#7b1fa2"


def dot(ax, x, y, text, up, dx=0, dist=34, color=PURPLE):
    ax.plot([x], [y], "o", color=color, ms=11, mec="white", mew=1.5, zorder=10)
    ax.annotate(text, (x, y), xytext=(dx, dist if up else -dist), textcoords="offset points", fontsize=15, color=color,
                ha="center", va="bottom" if up else "top", zorder=11, bbox=dict(fc="white", ec=color, lw=1.8, pad=2.5),
                arrowprops=dict(arrowstyle="-", color=color, lw=1.4, shrinkA=0, shrinkB=3))


def entry_picture(head, ladder, variant, r, path):
    entry = E.LADDERS[ladder][1]
    base = BARS[entry]
    t, lo_i, e5, si = int(r.i), int(r.low_i), int(r.end_i), int(r.stop_i)
    a1, a2, a3 = int(r.a1), int(r.a2), int(r.a3)
    assert str(pd.Timestamp(base.end.iloc[t])) == r.time and abs(base.c.iloc[t] - r.entry) < E.B.PR.EPS
    assert max(a1, a2, a3, lo_i, si) <= t and e5 < lo_i                          # 印は判断の足まで
    long = r.side == "long"
    sg = 1 if long else -1
    ext, opp = (base.l, base.h) if long else (base.h, base.l)
    low = ext.iloc[lo_i]
    assert abs(low - r.low) < E.B.PR.EPS and (r.stop - ext.iloc[si]) * sg < 0, head
    after = ext.iloc[e5 + 1:t + 1]
    assert abs((after.min() if long else after.max()) - low) < E.B.PR.EPS, head       # 押しの一番先
    if variant != "C1":
        assert abs(opp.iloc[a1] - r.level) < E.B.PR.EPS and (base.c.iloc[t] - r.level) * sg > 0, head
    first = max(0, t - 320, min(t - 45, e5 - 8, lo_i - 8))
    first = min(first, max(0, min(a1, lo_i) - 3))
    d = base.iloc[first:t + 1].reset_index(drop=True)                            # 判断の足まで
    last = len(d) - 1
    fig, ax = D.frame(f"{head}　③ 入る所({D.NAME[entry]})")
    D.candles(ax, d)
    blo, bhi = R21.zone(ax, r)
    ylo, yhi = min(d.l.min(), r.stop), max(d.h.max(), r.stop)
    span = yhi - ylo
    near = ylo - span * 0.8 <= r.target <= yhi + span * 0.8
    if near:
        ylo, yhi = min(ylo, r.target), max(yhi, r.target)
    span = yhi - ylo
    ylim = (ylo - span * (0.30 if long else 0.20), yhi + span * (0.20 if long else 0.30))
    ax.set_ylim(*ylim)
    step = ylim[1] - ylim[0]
    ppp = D.AXH / step
    right = last + len(d) * 0.55
    ax.set_xlim(-2, right)
    y0, y1 = max(blo, ylim[0]), min(bhi, ylim[1])
    assert y1 > y0, ("帯が絵の外", head)
    D.box(ax, len(d) * 0.01, (y0 + y1) / 2, "帯", "#8a6500", 17)
    k1, kl = a1 - first, lo_i - first
    if variant == "C1":
        k0 = k1 - 2 if r.types == "H" else (k1 - 1 if "H" in r.types or "E" in r.types else k1)
        part = d.iloc[k0:k1 + 1]
        h, l = part.h.max(), part.l.min()
        ax.add_patch(Ellipse(((k0 + k1) / 2, (h + l) / 2), (k1 - k0 + 1) + len(d) * 0.045, (h - l) * 1.25 + 22 / ppp,
                             fill=False, ec=ORANGE, lw=2.5, zorder=9))
        ax.annotate("大きい向き直りの足", ((k0 + k1) / 2, l - 10 / ppp if long else h + 10 / ppp),
                    xytext=(min(k1, last * 0.62), l - 38 / ppp if long else h + 38 / ppp), fontsize=15, color="#b45000",
                    ha="center", va="top" if long else "bottom", zorder=11, bbox=dict(fc="white", ec=ORANGE, lw=2, pad=3),
                    arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1.5))
        ax.hlines(r.level, k1 - 0.5, last + 0.5, color=ORANGE, lw=2, linestyles=(0, (4, 2)), zorder=6)
        word = "この高値を越えて閉じた" if long else "この安値を割って閉じた"
        ax.annotate(word, (k1, r.level), xytext=(-70, 40 * sg), textcoords="offset points", fontsize=14, color="#b45000",
                    ha="center", va="center", zorder=11, bbox=dict(fc="white", ec=ORANGE, lw=1.5, pad=2),
                    arrowprops=dict(arrowstyle="-", color=ORANGE, lw=1.4, shrinkA=0, shrinkB=2))
    else:
        ax.hlines(r.level, k1, last + 1.5, color=PURPLE, lw=2.2, linestyles=(0, (4, 2)), zorder=6)
        if variant == "C2":
            dot(ax, k1, opp.iloc[a1], "小さい山" if long else "小さい谷", long, dx=-18, dist=40)
            dot(ax, kl, low, "一番下" if long else "一番上", not long, dx=-10)
        else:
            k2 = a2 - first
            dot(ax, kl, low, "①一番下" if long else "①一番上", not long, dx=-42, dist=30)
            dot(ax, k1, opp.iloc[a1], "②戻りの山" if long else "②戻りの谷", long, dx=-18, dist=40)
            dot(ax, k2, ext.iloc[a2], "③上がった安値" if long else "③下がった高値", not long, dx=38, dist=58)
    x_from = last - len(d) * 0.10
    ax.hlines(r.stop, x_from, right, color=D.RED, lw=3, zorder=6)
    if near:
        ax.hlines(r.target, x_from, right, color=D.GREEN, lw=3.5, zorder=6)
    tshow = r.target if near else (ylim[1] if long else ylim[0])
    edge = step * 0.045
    ys = D.spread(np.clip([r.stop, tshow], ylim[0] + edge, ylim[1] - edge), step * 0.09, ylim[0] + edge, ylim[1] - edge)
    xr = right - len(d) * 0.015
    D.box(ax, xr, ys[0], f"損切り {r.stop:.{E.B.PR.DEC}f}", D.RED, ha="right", fs=18)
    arrow = "" if near else (" ↑上" if long else " ↓下")
    D.box(ax, xr, ys[1], f"利確 {r.target:.{E.B.PR.DEC}f}{arrow}", D.GREEN, ha="right", fill=not near, fs=18)
    free = lambda v: all(abs((y - r.entry) * ppp - v) >= 62 for y in ys)     # 損切り・利確の字に重ならない高さ
    dx, dy = next(((75, v) for v in (sg * 45, -sg * 10, sg * 75, -sg * 45) if free(v)), (-105, sg * 100))
    ax.plot([last], [r.entry], "o", color=D.BLACK, ms=8, zorder=10)
    ax.annotate(f"ここで{D.side_words(r)[0]}\n{r.entry:.{E.B.PR.DEC}f}", (last, r.entry), xytext=(dx, dy), textcoords="offset points",
                fontsize=17, color="white", ha="center", va="center", zorder=11, bbox=dict(fc=D.BLACK, ec=D.BLACK, pad=4),
                arrowprops=dict(arrowstyle="->", color=D.BLACK, lw=2.2, shrinkA=0, shrinkB=5))
    D.dates(ax, d, D.FMT[entry])
    D.save(fig, path)


def plan(variant):
    base = {"C1": 100, "C2_6": 200, "C3": 300}[variant]
    number = 0
    for n in DRAW_L:
        s = E.load(n)["z38", variant]
        for idx in R21.every_kth(len(s), N_DRAW):
            number += 1
            yield n, base + number, idx, len(s), next(s.iloc[[idx]].itertuples())


def files_of(folder, variant, ladder, idx):
    return [folder / f"{variant}_{ladder}_{idx + 1:03d}_{x}.webp" for x in D.KINDS]


def draw_one(variant, ladder, number, r, files):
    D.CHECKS.append(dict(variant=variant, ladder=ladder, number=number, decision_utc=r.time))
    head = f"{number}番 {D.side_words(r)[0]}"
    R21.big_picture(head, ladder, r, files[0])
    R21.middle_picture(head, ladder, r, files[1])
    entry_picture(head, ladder, DRAW_V[variant], r, files[2])
    return D.CHECKS[-1]


def draw(variant):
    PNG.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob(f"{variant}_*.webp"):
        old.unlink()
    rows = []
    for ladder, number, idx, total, r in plan(variant):
        files = files_of(PNG, variant, ladder, idx)
        c = draw_one(variant, ladder, number, r, files)
        rows.append(dict(**c, scene=idx + 1, scenes_in_ladder=total, time_japan=D.jst(r.time).strftime("%Y-%m-%d %H:%M"),
                         side=D.side_words(r)[0], entry=r.entry, stop=r.stop, target=r.target, stop_pips=r.stop_pips,
                         target_pips=r.target_pips, rr=r.rr, minutes_from_low=r.minutes, bars_from_low=r.bars_from_low,
                         mid_slope_against=r.mid_slope_against,
                         **{x + "_picture": "pictures/" + f.name for x, f in zip(D.KINDS, files)}))
    for row in rows:
        for k in D.KINDS:
            assert pd.Timestamp(row[k + "_last_minute_utc"]) < pd.Timestamp(row["decision_utc"])
    pd.DataFrame(rows).to_csv(Path(E.B.SCRATCH) / f"pictures22_{variant}.csv", index=False, encoding="utf-8-sig")
    print(variant, "pictures", len(rows) * 3)


def page():
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    pics = pd.concat([pd.read_csv(Path(E.B.SCRATCH) / f"pictures22_{v}.csv", encoding="utf-8-sig") for v in DRAW_V])
    pics.to_csv(E.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    t = pd.read_csv(E.OUT / "variants.csv", encoding="utf-8-sig")
    get = lambda n, v: t[(t.ladder == n) & (t.zone == E.ZLABEL["z38"]) & (t.variant == v)].iloc[0]
    sections = (("ア 足の形で入る", "C1", "大きめの向き直りの足が出て、次の足がその高値を越えて閉じたら入る(売りは逆)。"),
                ("イ 小さい山を越えたら入る", "C2_6", "下げの途中にできた小さい山を、一番下から6本以上たって越えたら入る(売りは逆)。"),
                ("ウ 安値が上がってから入る", "C3", "一番下 → 戻り → 前より高い安値、のあと戻りの山を越えたら入る(売りは逆)。"))
    rows = ""
    for label, v in (("前回(足1本)", "C0"), ("ア", "C1"), ("イ", "C2_6"), ("ウ", "C3")):
        a, b = get("S1", v), get("S7", v)
        rows += (f"<tr><td>{label}</td><td>{a.per_month:.1f}</td><td>{b.per_month:.1f}</td><td>{a.stop_pips_median:.0f}</td>"
                 f"<td>{a.target_pips_median:.0f}</td><td>{a.mid_against_pct:.0f}%</td></tr>")
    body = ("<p>ドル円、2022年1月〜2025年6月。勝ち負けではありません。</p>"
            "<table><tr><th>入り方</th><th>月に何回<br>(1時間の波)</th><th>月に何回<br>(15分の波)</th><th>損切り<br>pips</th>"
            "<th>利確<br>pips</th><th>まだ逆向き<br>(1時間の波)</th></tr>" + rows + "</table>"
            "<p>まだ逆向き = 入る前の15分足6本が、入る向きと逆に傾いていた割合。</p>"
            "<p>損切りは戻りの一番先の少し外。利確は波の先。利確が損切りの2倍より小さい時は入らない。</p>"
            "<p>絵は3枚ずつ: 大きい流れ → 一段細かい足 → 入る所。黄色が帯。</p>")
    for title, v, how in sections:
        sub = pics[(pics.variant == v) & (pics.ladder == "S1")]
        body += f"<h2>{title}({int(get('S1', v).scenes)}のうち{len(sub)})</h2><p>{how}</p>"
        for r in sub.itertuples():
            files = [E.OUT / getattr(r, x + "_picture") for x in D.KINDS]
            body += (f'<section><h3><b>{r.number}番</b> {D.day(SimpleNamespace(time=r.decision_utc))} '
                     f'<span>{r.side}</span></h3><p>損切り {r.stop_pips:.0f}pips、利確 {r.target_pips:.0f}pips</p>'
                     + "".join(D.img(p, f"{r.number}番 {a}") for a, p in zip(D.ALTS, files)) + "</section>")
    PAGE.write_text(D.html_page("入り方 22回目", body,
                    "table{border-collapse:collapse;background:#fff;width:100%}td,th{border:1px solid #bbb;padding:3px;text-align:center;font-size:13px}"),
                    encoding="utf-8")
    print("page MB", round(PAGE.stat().st_size / 1e6, 2))


def verify(variant):
    tmp = Path(E.B.SCRATCH) / "verify22"
    tmp.mkdir(parents=True, exist_ok=True)
    page_text = PAGE.read_text(encoding="utf-8")
    out = []
    for ladder, number, idx, total, r in plan(variant):
        files = files_of(tmp, variant, ladder, idx)
        c = draw_one(variant, ladder, number, r, files)
        for k, f in zip(D.KINDS, files):
            out.append(dict(picture=f.name, decision_utc=r.time, last_minute_utc=c[k + "_last_minute_utc"],
                            candles=c[k + "_candles"],
                            bar_after_decision=pd.Timestamp(c[k + "_last_minute_utc"]) >= pd.Timestamp(r.time),
                            redraw_same=f.read_bytes() == (PNG / f.name).read_bytes(),
                            in_page=D.img(PNG / f.name, "x").split("src=")[1] in page_text))
    o = pd.DataFrame(out)
    o.to_csv(Path(E.B.SCRATCH) / f"check22_pictures_{variant}.csv", index=False, encoding="utf-8-sig")
    print(variant, len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()))


if __name__ == "__main__":
    if sys.argv[1] == "page":
        page()
    else:
        {"draw": draw, "verify": verify}[sys.argv[1]](sys.argv[2])
