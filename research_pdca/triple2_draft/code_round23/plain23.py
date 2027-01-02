"""round23 の絵と所有者のページ(round22 の絵の作り方のまま)。どの絵も判断の足まで(plain17 の save が1分足と突き合わせる)。
python plain23.py draw     絵とページ
python plain23.py verify   描き直して同じ絵か・判断の足より後の足が無いか
"""
import sys
from types import SimpleNamespace
from pathlib import Path

sys.dont_write_bytecode = True
import entry23 as G          # 先に読む(キャッシュの場所)
import plain22 as R22
D, R21 = R22.D, R22.R21

import pandas as pd

PNG = G.OUT / "pictures"
PAGE = D.REPO / "docs/research/round23/index.html"
N_MAX = 30
VAR = {"C3": "C3", "C2": "C2_6"}


def plan():
    s = pd.read_csv(G.OUT / "scenes_BASE23.csv", encoding="utf-8-sig")
    for idx in R21.every_kth(len(s), N_MAX):
        r = next(s.iloc[[idx]].itertuples())
        yield int(r.number), r


def files_of(folder, number):
    return [folder / f"{number:03d}_{x}.webp" for x in D.KINDS]


def one(number, r, files):
    return R22.draw_one(VAR[r.form], r.ladder, number, r, files)


def draw():
    PNG.mkdir(parents=True, exist_ok=True)
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    for old in PNG.glob("*.webp"):
        old.unlink()
    rows, body = [], ("<p>絵は3枚です。1枚目は大きい流れ(黄色が戻りの帯)。</p>"
                      "<p>2枚目は少し細かい足、3枚目は入る所(赤が損切り、緑が利確)。</p>"
                      "<p>番号ごとに ○ か × をください。</p>")
    for number, r in plan():
        files = files_of(PNG, number)
        c = one(number, r, files)
        for k in D.KINDS:
            assert pd.Timestamp(c[k + "_last_minute_utc"]) < pd.Timestamp(r.time)
        side = D.side_words(r)[0]
        rows.append(dict(**c, ladder_name=r.ladder, form=r.form, time_japan=D.jst(r.time).strftime("%Y-%m-%d %H:%M"), side=side,
                         entry=r.entry, stop=r.stop, target=r.target, stop_pips=r.stop_pips, target_pips=r.target_pips,
                         zone_edge=r.zone_edge, **{x + "_picture": "pictures/" + f.name for x, f in zip(D.KINDS, files)}))
        body += (f'<section><h3><b>{number}番</b> {D.day(SimpleNamespace(time=r.time))} <span>{side}</span></h3>'
                 + "".join(D.img(p, f"{number}番 {a}") for a, p in zip(D.ALTS, files)) + "</section>")
    pd.DataFrame(rows).to_csv(G.OUT / "pictures.csv", index=False, encoding="utf-8-sig")
    PAGE.write_text(D.html_page("入る所 23回目", body), encoding="utf-8")
    print("scenes", len(rows), "pictures", len(rows) * 3, "page MB", round(PAGE.stat().st_size / 1e6, 2))


def verify():
    tmp = Path(G.SCRATCH) / "verify23"
    tmp.mkdir(parents=True, exist_ok=True)
    page = PAGE.read_text(encoding="utf-8")
    out = []
    for number, r in plan():
        files = files_of(tmp, number)
        c = one(number, r, files)
        for k, f in zip(D.KINDS, files):
            out.append(dict(picture=f.name, decision_utc=r.time, last_minute_utc=c[k + "_last_minute_utc"], candles=c[k + "_candles"],
                            bar_after_decision=pd.Timestamp(c[k + "_last_minute_utc"]) >= pd.Timestamp(r.time),
                            redraw_same=f.read_bytes() == (PNG / f.name).read_bytes(),
                            in_page=D.img(PNG / f.name, "x").split("src=")[1] in page))
    o = pd.DataFrame(out)
    o.to_csv(G.OUT / "check_pictures.csv", index=False, encoding="utf-8-sig")
    print(len(o), "after", int(o.bar_after_decision.sum()), "same", int(o.redraw_same.sum()), "in_page", int(o.in_page.sum()))


if __name__ == "__main__":
    {"draw": draw, "verify": verify}[sys.argv[1]]()
